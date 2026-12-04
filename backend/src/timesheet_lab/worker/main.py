"""Consumer lifecycle with a dedicated AMQP I/O thread and one processing thread.

Pika channel calls stay on the connection thread. CSV work cannot block heartbeat
servicing; thread-safe callbacks hand ACK decisions back to that thread. SIGTERM
stops the consume loop, drains current work, then closes the connection. Forced
termination relies on broker redelivery, not a best-effort shutdown callback.
"""

import hashlib
import json
import os
import signal
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from uuid import UUID

from prometheus_client import start_http_server
from sqlalchemy import select

from timesheet_lab.shared.broker import connect, topology
from timesheet_lab.shared.config import settings
from timesheet_lab.shared.db import Session
from timesheet_lab.shared.exports import render_csv
from timesheet_lab.shared.models import ExportRequest, ExportResult, ExportTask, now
from timesheet_lab.shared.observability import (
    configure_logging,
    csv_rendering,
    event,
    export_latency,
    modeled_wait,
    operations,
    processing,
    worker_busy,
)


@dataclass
class Outcome:
    action: str  # ack, retry, reject
    duplicate: bool = False
    crash: bool = False


def process_task(task_id: UUID) -> Outcome:
    """Persist at most one result; serialize the final decision with a task-row lock.

    Generation occurs outside a row lock to avoid holding a DB transaction during CPU
    work. Concurrent duplicates may compute twice, but their final commits serialize.
    Only the winner inserts the result. A completed result is never overwritten.
    """
    with Session() as session:
        task = session.scalar(select(ExportTask).where(ExportTask.id == task_id).with_for_update())
        if task is None or task.status == "failed":
            return Outcome("reject")
        if task.status == "completed":
            if session.get(ExportResult, task_id) is None:
                raise RuntimeError("Completed task has no committed result")
            return Outcome("ack", duplicate=True)
        task.attempts += 1
        task.status = "processing"
        task.started_at = task.started_at or now()
        request = session.get(ExportRequest, task.request_id)
        data, job_id = request.snapshot, task.job_id
        accepted_at = request.created_at
        session.commit()
    try:
        with processing.time():
            started = time.perf_counter()
            content, filename, rows, checksum = render_csv(data, job_id)
            render_seconds = time.perf_counter() - started
            csv_rendering.observe(render_seconds)
            # Optional disclosed synthetic work is controlled by operator environment,
            # not public API input. Cost uses this task's actual output row count;
            # consolidated exports include all selected jobs. No DB lock is held.
            digest = b"timesheet-lab"
            for _ in range(settings.work_iterations):
                digest = hashlib.sha256(digest).digest()
            delay = settings.modeled_delay(rows)
            started = time.perf_counter()
            if delay:
                time.sleep(delay)
            wait_seconds = time.perf_counter() - started if delay else 0
            modeled_wait.observe(wait_seconds)
            event(
                "task_work_finished",
                task_id=task_id,
                rows=rows,
                csv_render_seconds=render_seconds,
                work_model=settings.work_model,
                modeled_wait_seconds=delay,
                observed_wait_seconds=wait_seconds,
                legacy_iterations=settings.work_iterations,
            )
        with Session() as session:
            task = session.scalar(
                select(ExportTask).where(ExportTask.id == task_id).with_for_update()
            )
            if task.status == "completed":
                return Outcome("ack", duplicate=True)
            if task.status == "failed":
                return Outcome("reject")
            session.add(
                ExportResult(
                    task_id=task_id,
                    content=content,
                    filename=filename,
                    row_count=rows,
                    checksum=checksum,
                )
            )
            task.status, task.completed_at, task.last_error = "completed", now(), None
            crash = task.crash_after_commit
            task.crash_after_commit = False  # The failure is one-shot, including after restart.
            session.commit()
        export_latency.observe((task.completed_at - accepted_at).total_seconds())
        event("result_committed", task_id=task_id, checksum=checksum, rows=rows)
        return Outcome("ack", crash=crash)
    except Exception as exc:
        with Session() as session:
            task = session.scalar(
                select(ExportTask).where(ExportTask.id == task_id).with_for_update()
            )
            if task.status == "completed":
                return Outcome("ack", duplicate=True)
            task.last_error = type(exc).__name__
            exhausted = task.attempts >= settings.max_attempts
            task.status = "failed" if exhausted else "pending"
            session.commit()
        event("task_failed", task_id=task_id, error=type(exc).__name__, exhausted=exhausted)
        return Outcome("reject" if exhausted else "retry")


def run():
    configure_logging()
    start_http_server(9002)
    stopping = False
    connection = None

    def stop(*_):
        nonlocal stopping
        stopping = True
        # The connection loop wakes at most once per second. Do not issue a
        # cancellation from inside a signal handler while Pika is mid-dispatch.

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    with ThreadPoolExecutor(max_workers=1) as pool:
        while not stopping:
            try:
                connection = connect()
                channel = connection.channel()
                topology(channel)
                channel.basic_qos(prefetch_count=1)
                future = None
                delivery = None
                delivery_task = None

                def received(ch, method, properties, body):
                    nonlocal future, delivery, delivery_task
                    try:
                        message = json.loads(body)
                        if message.get("version") != 1:
                            raise ValueError("Unsupported message version")
                        task_id = UUID(message["task_id"])
                    except (ValueError, KeyError, TypeError, AttributeError):
                        ch.basic_nack(method.delivery_tag, requeue=False)
                        operations.labels("worker", "malformed").inc()
                        return
                    operations.labels(
                        "worker", "redelivery" if method.redelivered else "delivery"
                    ).inc()
                    event("task_received", task_id=task_id, redelivered=method.redelivered)
                    delivery = method.delivery_tag
                    delivery_task = str(task_id)
                    worker_busy.set(1)
                    future = pool.submit(process_task, task_id)

                consumer = channel.basic_consume(settings.queue, received, auto_ack=False)
                cancelled = False
                while not stopping or (future is not None):
                    if stopping and not cancelled:
                        channel.basic_cancel(consumer)
                        cancelled = True
                    connection.process_data_events(time_limit=0.2)
                    if future is not None and future.done():
                        try:
                            outcome = future.result()
                        except Exception as exc:
                            # DB outages cannot be acknowledged. Leave the message
                            # unacked while backing off, still servicing heartbeats.
                            event("worker_dependency_unavailable", error=type(exc).__name__)
                            outcome = Outcome("retry")
                        if outcome.crash:
                            event(
                                "injected_crash_after_commit",
                                task_id=delivery_task,
                                delivery_tag=delivery,
                            )
                            os._exit(86)
                        if outcome.action == "ack":
                            channel.basic_ack(delivery)
                            event(
                                "task_ack_sent", task_id=delivery_task, duplicate=outcome.duplicate
                            )
                        else:
                            deadline = time.monotonic() + settings.retry_seconds
                            while time.monotonic() < deadline and not stopping:
                                connection.process_data_events(time_limit=0.2)
                            channel.basic_nack(delivery, requeue=outcome.action == "retry")
                        operations.labels(
                            "worker", "duplicate" if outcome.duplicate else outcome.action
                        ).inc()
                        future = None
                        worker_busy.set(0)
                connection.close()
            except Exception as exc:
                event("worker_reconnecting", error=type(exc).__name__)
                if connection and connection.is_open:
                    try:
                        connection.close()
                    except Exception:
                        pass
                # Connection loss relinquishes delivery ownership; the broker
                # may redeliver while any already-submitted work finishes.
                worker_busy.set(0)
                for _ in range(10):
                    if stopping:
                        break
                    time.sleep(0.2)

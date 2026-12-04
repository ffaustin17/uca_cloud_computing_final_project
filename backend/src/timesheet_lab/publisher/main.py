"""Publish committed outbox intents with confirms, then record publication.

There is intentionally no distributed transaction across PostgreSQL and RabbitMQ.
A crash after broker acceptance but before DB commit can republish the same task ID.
Consumers must tolerate that duplicate. No broker connection is required by the API.
"""

import json
import os
import random
import signal
import threading
import time
from datetime import timedelta

import pika
from prometheus_client import Gauge, start_http_server
from sqlalchemy import func, select

from timesheet_lab.shared.broker import connect, topology
from timesheet_lab.shared.config import settings
from timesheet_lab.shared.db import Session
from timesheet_lab.shared.models import ExportTask, OutboxMessage, now
from timesheet_lab.shared.observability import (
    backlog,
    configure_logging,
    event,
    operations,
    outbox_age,
    task_states,
)

from .runtime import Runtime

runtime_values = Gauge("lab_publisher_runtime", "Applied publisher control values", ["setting"])
metrics_timestamp = Gauge(
    "lab_publisher_metrics_timestamp_seconds", "Last successful database observation"
)
control_available = Gauge("lab_publisher_control_available", "Last control request succeeded")


def publish_batch(channel, batch_size=100, should_stop=None) -> int:
    """Send bounded work, holding each outbox row lock through confirmation.

    SKIP LOCKED makes accidental additional publisher replicas cooperate. Retry delay
    is persisted so restarting the publisher cannot reset a hot retry loop. Broker
    errors retain the intent; rows are never deleted to hide an unsuccessful publish.
    """
    sent = 0
    for _ in range(batch_size):
        if should_stop and should_stop():
            break
        with Session() as session:
            row = session.scalar(
                select(OutboxMessage)
                .where(OutboxMessage.published_at.is_(None), OutboxMessage.next_attempt_at <= now())
                .order_by(OutboxMessage.created_at)
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            if row is None:
                break
            row.attempts += 1
            try:
                channel.basic_publish(
                    exchange="",
                    routing_key=settings.queue,
                    body=json.dumps({"version": 1, "task_id": str(row.task_id)}).encode(),
                    properties=pika.BasicProperties(
                        delivery_mode=2,
                        content_type="application/json",
                        message_id=str(row.task_id),
                    ),
                    mandatory=True,
                )
            except Exception as exc:
                row.last_error = type(exc).__name__
                delay = min(10, 2 ** min(row.attempts, 4)) + random.uniform(0, 0.5)
                row.next_attempt_at = now() + timedelta(seconds=delay)
                session.commit()
                operations.labels("publisher", "retry").inc()
                raise
            # confirm_delivery() makes basic_publish wait for broker ACK; mandatory
            # routing errors raise rather than being mistaken for successful delivery.
            row.published_at = now()
            row.last_error = None
            session.commit()
            sent += 1
            operations.labels("publisher", "published").inc()
            event("task_published", task_id=row.task_id)
    return sent


def refresh_metrics():
    with Session() as session:
        pending = session.scalar(
            select(func.count())
            .select_from(OutboxMessage)
            .where(OutboxMessage.published_at.is_(None))
        )
        oldest = session.scalar(
            select(func.min(OutboxMessage.created_at)).where(OutboxMessage.published_at.is_(None))
        )
        counts = dict(
            session.execute(
                select(ExportTask.status, func.count()).group_by(ExportTask.status)
            ).all()
        )
        backlog.set(pending)
        outbox_age.set((now() - oldest).total_seconds() if oldest else 0)
        for status in ("pending", "processing", "completed", "failed"):
            task_states.labels(status).set(counts.get(status, 0))
        return {
            "db_ready": True,
            "metrics_at": time.time(),
            "outbox_pending": pending,
            "unfinished_tasks": counts.get("pending", 0) + counts.get("processing", 0),
        }


def run():
    configure_logging()
    start_http_server(9001)
    stopping = threading.Event()
    runtime = Runtime(
        settings.publish_interval_seconds,
        settings.publish_batch_size,
        os.getenv("DEMO_CONTROL_URL", ""),
        os.getenv("DEMO_PUBLISHER_TOKEN_FILE", ""),
    )
    signal.signal(signal.SIGTERM, lambda *_: stopping.set())
    signal.signal(signal.SIGINT, lambda *_: stopping.set())

    def telemetry():
        while not stopping.is_set():
            try:
                metrics = refresh_metrics()
            except Exception as exc:
                metrics = {
                    "db_ready": False,
                    "metrics_at": 0,
                    "outbox_pending": None,
                    "unfinished_tasks": None,
                }
                event("publisher_metrics_unavailable", error=type(exc).__name__)
            runtime.fetch()
            runtime.report(metrics)
            with runtime.mutex:
                for key, value in runtime.applied.items():
                    runtime_values.labels(key).set(value)
                control_available.set(runtime.available)
            metrics_timestamp.set(metrics["metrics_at"])
            stopping.wait(0.5)

    observer = threading.Thread(target=telemetry, name="publisher-observer", daemon=True)
    observer.start()
    try:
        while not stopping.is_set():
            config = runtime.adopt()
            if config["paused"]:
                runtime.mark("paused")
                stopping.wait(0.1)
                continue
            connection = None
            try:
                runtime.mark("publishing")
                connection = connect()
                channel = connection.channel()
                topology(channel)
                channel.confirm_delivery()
                sent = publish_batch(
                    channel, config["batch_size"], lambda: stopping.is_set() or runtime.changed()
                )
                runtime.mark("waiting", sent=sent, broker="available")
            except Exception as exc:
                runtime.mark(
                    "error",
                    broker="unavailable" if isinstance(exc, pika.exceptions.AMQPError) else None,
                )
                event("publisher_unavailable", error=type(exc).__name__)
            finally:
                if connection and connection.is_open:
                    connection.close()
            deadline = time.monotonic() + config["interval_seconds"]
            while not stopping.is_set() and not runtime.changed() and time.monotonic() < deadline:
                stopping.wait(0.1)
    finally:
        stopping.set()
        observer.join(timeout=12)
        runtime.close()

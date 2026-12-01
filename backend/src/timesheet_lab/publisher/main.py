"""Publish committed outbox intents with confirms, then record publication.

There is intentionally no distributed transaction across PostgreSQL and RabbitMQ.
A crash after broker acceptance but before DB commit can republish the same task ID.
Consumers must tolerate that duplicate. No broker connection is required by the API.
"""

import json
import random
import signal
import time
from datetime import timedelta

import pika
from prometheus_client import start_http_server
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


def publish_batch(channel, batch_size=100) -> int:
    """Send bounded work, holding each outbox row lock through confirmation.

    SKIP LOCKED makes accidental additional publisher replicas cooperate. Retry delay
    is persisted so restarting the publisher cannot reset a hot retry loop. Broker
    errors retain the intent; rows are never deleted to hide an unsuccessful publish.
    """
    sent = 0
    for _ in range(batch_size):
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


def run():
    configure_logging()
    start_http_server(9001)
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while not stopping:
        connection = None
        try:
            with Session() as session:
                backlog.set(
                    session.scalar(
                        select(func.count())
                        .select_from(OutboxMessage)
                        .where(OutboxMessage.published_at.is_(None))
                    )
                )
                oldest = session.scalar(
                    select(func.min(OutboxMessage.created_at)).where(
                        OutboxMessage.published_at.is_(None)
                    )
                )
                outbox_age.set((now() - oldest).total_seconds() if oldest else 0)
                counts = dict(
                    session.execute(
                        select(ExportTask.status, func.count()).group_by(ExportTask.status)
                    ).all()
                )
                for status in ("pending", "processing", "completed", "failed"):
                    task_states.labels(status).set(counts.get(status, 0))
            connection = connect()
            channel = connection.channel()
            topology(channel)
            channel.confirm_delivery()
            publish_batch(channel)
        except Exception as exc:
            event("publisher_unavailable", error=type(exc).__name__)
        finally:
            if connection and connection.is_open:
                connection.close()
        # Small bounded sleeps permit prompt SIGTERM handling even during outages.
        for _ in range(10):
            if stopping:
                break
            time.sleep(0.1)

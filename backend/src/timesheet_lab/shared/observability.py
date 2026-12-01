"""Low-cardinality process metrics and task-correlated structured logging."""

import json
import logging
import sys

from prometheus_client import Counter, Gauge, Histogram

operations = Counter("lab_operations_total", "Role operation outcomes", ["role", "outcome"])
processing = Histogram("lab_processing_seconds", "CSV processing duration")
backlog = Gauge("lab_outbox_pending", "Unpublished outbox rows")
task_states = Gauge("lab_tasks", "Durable task count by status", ["status"])
outbox_age = Gauge("lab_outbox_oldest_seconds", "Age of oldest unpublished intent")
export_latency = Histogram(
    "lab_export_latency_seconds",
    "Accepted request to unique result commit",
    buckets=(0.1, 0.5, 1, 2, 5, 10, 30, 60, 120, 300, 600),
)


def configure_logging():
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(message)s")
    # Routine transport chatter obscures the transaction/recovery events in demos.
    logging.getLogger("pika").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)


def event(name: str, **fields):
    logging.getLogger("timesheet_lab").info(json.dumps({"event": name, **fields}, default=str))

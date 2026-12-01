"""Low-cardinality process metrics and task-correlated structured logging."""

import json
import logging
import sys

from prometheus_client import Counter, Gauge, Histogram

operations = Counter("lab_operations_total", "Role operation outcomes", ["role", "outcome"])
processing = Histogram("lab_processing_seconds", "CSV processing duration")
backlog = Gauge("lab_outbox_pending", "Unpublished outbox rows")


def configure_logging():
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(message)s")


def event(name: str, **fields):
    logging.getLogger("timesheet_lab").info(json.dumps({"event": name, **fields}, default=str))

"""Current-view telemetry uses a scoped read-only snapshot on real PostgreSQL."""

from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import select
from test_integration import account, job, request_export

from timesheet_lab.demo.operator_db import execute
from timesheet_lab.shared.db import Session
from timesheet_lab.shared.models import ExportRequest
from timesheet_lab.worker.main import process_task

pytestmark = pytest.mark.integration


def test_ui_window_excludes_history_and_other_owners_and_bot_scope_is_exact(client):
    owner, other = account(client, "scope_owner"), account(client, "scope_other")
    first_job, second_job = job(client, owner, "One"), job(client, other, "Two")
    historical = request_export(client, owner, [first_job])
    process_task(UUID(historical["tasks"][0]["id"]))
    start = datetime.now(UTC).isoformat()
    accepted = request_export(client, owner, [first_job])
    request_export(client, other, [second_job])
    with Session() as session:
        user_id = str(
            session.scalar(
                select(ExportRequest.user_id).where(ExportRequest.id == UUID(accepted["id"]))
            )
        )
    scope = dict(
        action="snapshot", user_ids=[user_id], since=start, until=datetime.now(UTC).isoformat()
    )
    frame = execute(scope)
    assert frame["request_ids"] == [accepted["id"]]
    assert frame["database"]["accepted_tasks"] == frame["database"]["outbox_pending"] == 1
    assert frame["database"]["completed_tasks"] == 0
    assert frame["database"]["p95_latency_seconds"] is None
    process_task(UUID(accepted["tasks"][0]["id"]))
    frame = execute(scope)
    assert frame["database"]["completed_tasks"] == 1
    assert frame["database"]["historical_results"] == 2
    assert frame["database"]["p95_latency_seconds"] > 0
    exact = execute({"action": "snapshot", "request_ids": [historical["id"]]})
    assert exact["request_ids"] == [historical["id"]]

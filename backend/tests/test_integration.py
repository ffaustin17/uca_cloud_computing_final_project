"""Real PostgreSQL/RabbitMQ evidence for ownership, immutable inputs and redelivery."""

import csv
import io
import json
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import pytest
from sqlalchemy import func, select

from timesheet_lab.shared.db import Session
from timesheet_lab.shared.models import ExportResult, ExportTask, OutboxMessage

pytestmark = pytest.mark.integration


def account(client, name):
    response = client.post(
        "/auth/signup",
        json={
            "username": name,
            "email": f"{name}@example.com",
            "password": "demo-password",
            "timezone": "UTC",
        },
    )
    assert response.status_code == 201, response.text
    token = client.post("/auth/login", json={"username": name, "password": "demo-password"}).json()
    return {"Authorization": f"Bearer {token['access_token']}"}


def job(client, headers, name):
    response = client.post("/jobs", headers=headers, json={"name": name})
    assert response.status_code == 201
    return response.json()["id"]


def request_export(client, headers, jobs, mode="separate"):
    response = client.post(
        "/exports",
        headers=headers,
        json={
            "job_ids": jobs,
            "start_date": "2026-11-02",
            "end_date": "2026-11-02",
            "output_mode": mode,
        },
    )
    assert response.status_code == 202, response.text
    return response.json()


def test_ownership_is_checked_for_jobs_entries_requests_and_downloads(client):
    alice, bob = account(client, "alice"), account(client, "bob")
    a, b = job(client, alice, "Acme"), job(client, bob, "Burger King")
    assert client.get(f"/jobs/{b}/time-entries", headers=alice).status_code == 404
    denied = client.post(
        "/exports",
        headers=alice,
        json={"job_ids": [a, b], "start_date": "2026-11-01", "end_date": "2026-11-30"},
    )
    assert denied.status_code == 404
    assert client.get("/exports", headers=alice).json() == []
    export = request_export(client, alice, [a])
    assert client.get(f"/exports/{export['id']}", headers=bob).status_code == 404
    task = export["tasks"][0]["id"]
    assert client.get(f"/exports/{export['id']}/files/{task}", headers=bob).status_code == 404
    assert client.post("/jobs", json={"name": "Anonymous"}).status_code == 401


def test_snapshot_clips_range_survives_edits_and_preserves_empty_job(client):
    from timesheet_lab.worker.main import process_task

    headers = account(client, "owner")
    a, b, c = [job(client, headers, name) for name in ["Acme", "Empty", "Not selected"]]
    entry = client.post(
        f"/jobs/{a}/time-entries",
        headers=headers,
        json={
            "started_at": "2026-11-01T23:00:00Z",
            "ended_at": "2026-11-02T02:00:00Z",
            "notes": "Original",
        },
    ).json()
    export = request_export(client, headers, [a, b])
    assert export["total"] == 2
    client.put(
        f"/jobs/{a}/time-entries/{entry['id']}",
        headers=headers,
        json={
            "started_at": "2026-11-02T10:00:00Z",
            "ended_at": "2026-11-02T11:00:00Z",
            "notes": "Edited",
        },
    )
    for task in export["tasks"]:
        assert process_task(UUID(task["id"])).action == "ack"
        response = client.get(f"/exports/{export['id']}/files/{task['id']}", headers=headers)
        rows = list(csv.DictReader(io.StringIO(response.text)))
        if task["job_id"] == a:
            assert len(rows) == 1 and rows[0]["notes"] == "Original"
            assert rows[0]["duration_seconds"] == "7200"
        else:
            assert rows == []
    assert client.get(f"/exports/{export['id']}", headers=headers).json()["status"] == "completed"


def test_consolidated_is_one_task_and_concurrent_duplicate_cannot_overwrite(client):
    from timesheet_lab.worker.main import process_task

    headers = account(client, "consolidated")
    jobs = [job(client, headers, name) for name in ["Acme", "Microsoft", "Burger King"]]
    export = request_export(client, headers, jobs, "consolidated")
    assert export["total"] == 1 and export["tasks"][0]["job_id"] is None
    task_id = UUID(export["tasks"][0]["id"])
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(process_task, [task_id, task_id]))
    assert all(outcome.action == "ack" for outcome in outcomes)
    assert sum(outcome.duplicate for outcome in outcomes) == 1
    with Session() as session:
        assert session.scalar(select(func.count()).select_from(ExportResult)) == 1


def test_real_publish_and_redelivery_after_commit_before_ack(client, broker):
    from timesheet_lab.publisher.main import publish_batch
    from timesheet_lab.shared.broker import connect
    from timesheet_lab.shared.config import settings
    from timesheet_lab.worker.main import process_task

    headers = account(client, "recovery")
    export = request_export(client, headers, [job(client, headers, "Acme")])
    assert publish_batch(broker) == 1
    task_id = UUID(export["tasks"][0]["id"])
    with Session() as session:
        task = session.get(ExportTask, task_id)
        task.crash_after_commit = True
        session.commit()
        assert session.scalar(select(OutboxMessage.published_at)) is not None
    method, _, body = broker.basic_get(settings.queue, auto_ack=False)
    assert json.loads(body)["task_id"] == str(task_id)
    outcome = process_task(task_id)
    assert outcome.crash and outcome.action == "ack"
    # Simulate lost consumer connection at precisely the unacknowledged boundary.
    broker.close()
    connection = connect()
    channel = connection.channel()
    method, _, body = channel.basic_get(settings.queue, auto_ack=False)
    assert method is not None and method.redelivered
    duplicate = process_task(task_id)
    assert duplicate.duplicate and not duplicate.crash
    channel.basic_ack(method.delivery_tag)
    connection.close()
    with Session() as session:
        assert session.scalar(select(func.count()).select_from(ExportResult)) == 1
        assert session.get(ExportTask, task_id).crash_after_commit is False


def test_broker_publish_failure_keeps_durable_intent(client):
    from timesheet_lab.publisher.main import publish_batch

    headers = account(client, "outbox")
    request_export(client, headers, [job(client, headers, "Acme")])

    class BrokenChannel:
        def basic_publish(self, **kwargs):
            raise ConnectionError("Injected publication failure")

    with pytest.raises(ConnectionError):
        publish_batch(BrokenChannel())
    with Session() as session:
        row = session.scalar(select(OutboxMessage))
        assert row.published_at is None and row.attempts == 1
        assert row.next_attempt_at > row.created_at


def test_publish_cap_and_pause_boundary_preserve_remaining_intents(client, broker):
    from timesheet_lab.publisher.main import publish_batch

    headers = account(client, "bounded_publisher")
    jobs = [job(client, headers, str(index)) for index in range(5)]
    request_export(client, headers, jobs)
    assert publish_batch(broker, batch_size=2) == 2
    with Session() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(OutboxMessage)
                .where(OutboxMessage.published_at.is_(None))
            )
            == 3
        )
    checks = []

    def pause_after_one_confirm():
        checks.append(1)
        return len(checks) > 1

    assert publish_batch(broker, batch_size=3, should_stop=pause_after_one_confirm) == 1
    with Session() as session:
        rows = list(session.scalars(select(OutboxMessage)))
        assert sum(row.published_at is None for row in rows) == 2
        assert sum(row.attempts for row in rows) == 3
    assert publish_batch(broker, batch_size=10) == 2


def test_rejects_duplicate_job_ids_and_invalid_time_ranges(client):
    headers = account(client, "validation")
    a = job(client, headers, "Acme")
    assert (
        client.post(
            "/exports",
            headers=headers,
            json={"job_ids": [a, a], "start_date": "2026-11-01", "end_date": "2026-11-30"},
        ).status_code
        == 422
    )

    assert (
        client.post(
            f"/jobs/{a}/time-entries",
            headers=headers,
            json={"started_at": "2026-11-02T12:00:00", "ended_at": "2026-11-02T13:00:00"},
        ).status_code
        == 422
    )


def test_operator_arm_enforces_request_owner_and_clears_after_commit(client):
    from timesheet_lab.demo.operator_db import execute
    from timesheet_lab.shared.models import ExportRequest
    from timesheet_lab.worker.main import process_task

    headers = account(client, "operator_target")
    export = request_export(client, headers, [job(client, headers, "Acme")])
    task_id = export["tasks"][0]["id"]
    with Session() as session:
        owner = str(session.get(ExportRequest, UUID(export["id"])).user_id)
    body = {"task_id": task_id, "request_id": export["id"], "user_id": str(UUID(int=0))}
    with pytest.raises(ValueError):
        execute({"action": "arm", **body})
    body["user_id"] = owner
    assert execute({"action": "arm", **body})["armed"]
    assert process_task(UUID(task_id)).crash
    assert not execute({"action": "clear", **body})["armed"]
    with pytest.raises(ValueError):
        execute({"action": "arm", **body})
    observed = execute({"action": "inspect", "request_ids": [export["id"]]})
    assert len(observed["results"]) == 1 and observed["results"][0]["checksum_valid"]


def test_failed_result_commit_cannot_produce_ack_or_partial_result(client, broker, monkeypatch):
    from sqlalchemy.orm import Session as DatabaseSession

    from timesheet_lab.publisher.main import publish_batch
    from timesheet_lab.shared.broker import connect
    from timesheet_lab.shared.config import settings
    from timesheet_lab.worker.main import process_task

    headers = account(client, "failed_result_commit")
    export = request_export(client, headers, [job(client, headers, "Acme")])
    task_id = UUID(export["tasks"][0]["id"])
    assert publish_batch(broker) == 1
    delivery, _, _ = broker.basic_get(settings.queue, auto_ack=False)
    assert delivery is not None
    original = DatabaseSession.commit

    def fail_result_commit(session):
        if any(isinstance(row, ExportResult) for row in session.new):
            raise RuntimeError("Injected failure before result transaction commit")
        return original(session)

    with monkeypatch.context() as patch:
        patch.setattr(DatabaseSession, "commit", fail_result_commit)
        assert process_task(task_id).action == "retry"
    with Session() as session:
        assert session.get(ExportResult, task_id) is None
        assert session.get(ExportTask, task_id).status == "pending"
    # The failed attempt remains unacknowledged and is recoverable on a real broker.
    broker.close()
    connection = connect()
    try:
        channel = connection.channel()
        redelivery, _, body = channel.basic_get(settings.queue, auto_ack=False)
        assert redelivery.redelivered and json.loads(body)["task_id"] == str(task_id)
        assert process_task(task_id).action == "ack"
        channel.basic_ack(redelivery.delivery_tag)
    finally:
        connection.close()

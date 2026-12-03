"""Seed reconciliation and fixture-oracle verification on real PostgreSQL."""

from dataclasses import replace
from datetime import date

import pytest

from timesheet_lab.demo.data_cli import request, seed_persona, validate_csv
from timesheet_lab.demo.fixtures import build_persona

pytestmark = pytest.mark.integration


def credentials(name):
    return {
        "username": name,
        "password": "integration-only-fixture-password",
        "user_id": None,
        "jobs": {},
    }


def test_seeding_resumes_ambiguous_entry_creation_without_duplicate_and_refuses_drift(
    client, monkeypatch
):
    person = build_persona("alice")
    person = replace(person, entries=person.entries[:20])
    owner = credentials("seed_resume")
    original = client.request
    interrupted = False

    def lose_response(method, path, **kwargs):
        nonlocal interrupted
        result = original(method, path, **kwargs)
        if method == "POST" and path.endswith("time-entries") and not interrupted:
            interrupted = True
            raise ConnectionError("Injected loss after server commit")
        return result

    monkeypatch.setattr(client, "request", lose_response)
    with pytest.raises(ConnectionError):
        seed_persona(client, person, owner, lambda: None)
    monkeypatch.setattr(client, "request", original)
    assert seed_persona(client, person, owner, lambda: None)["created_entries"] == 19
    assert seed_persona(client, person, owner, lambda: None)["created_entries"] == 0
    path = f"/jobs/{owner['jobs']['acme']}/time-entries"
    request(
        client,
        "POST",
        path,
        json={
            "started_at": "2026-11-30T10:00:00Z",
            "ended_at": "2026-11-30T11:00:00Z",
            "notes": "User edit outside fixture",
        },
    )
    before = request(client, "GET", path).json()
    with pytest.raises(RuntimeError, match="refusing to overwrite"):
        seed_persona(client, person, owner, lambda: None)
    assert request(client, "GET", path).json() == before


def test_fixture_oracle_checks_real_immutable_exports_across_dst(client):
    from uuid import UUID

    from timesheet_lab.worker.main import process_task

    person = build_persona("charlie")
    person = replace(
        person, entries=tuple(item for item in person.entries if "overnight" in item.notes.lower())
    )
    owner = credentials("fixture_clipping")
    seed_persona(client, person, owner, lambda: None)
    accepted = [
        request(
            client,
            "POST",
            "/exports",
            json={
                "job_ids": list(owner["jobs"].values()),
                "start_date": "2026-11-01",
                "end_date": "2026-11-30",
                "output_mode": mode,
            },
        ).json()
        for mode in ("separate", "consolidated")
    ]
    job_id = owner["jobs"]["events"]
    entry = request(client, "GET", f"/jobs/{job_id}/time-entries").json()[0]
    request(
        client,
        "PUT",
        f"/jobs/{job_id}/time-entries/{entry['id']}",
        json={
            "started_at": "2026-11-01T12:00:00Z",
            "ended_at": "2026-11-01T13:00:00Z",
            "notes": "Changed after acceptance",
        },
    )
    request(
        client,
        "PUT",
        f"/jobs/{job_id}",
        json={"name": "Renamed after acceptance", "position": "Changed"},
    )
    reverse = {value: key for key, value in owner["jobs"].items()}
    for export in accepted:
        total_seconds = 0
        for task in export["tasks"]:
            assert process_task(UUID(task["id"])).action == "ack"
            content = request(client, "GET", f"/exports/{export['id']}/files/{task['id']}").content
            keys = [reverse[task["job_id"]]] if task["job_id"] else list(owner["jobs"])
            result = validate_csv(content, person, keys, date(2026, 11, 1), date(2026, 11, 30))
            total_seconds += result["seconds"]
            assert process_task(UUID(task["id"])).duplicate
        assert total_seconds == 18000  # Three hours across DST plus two before month end.


def test_worker_model_uses_task_rows_and_completed_redelivery_skips_wait(client, monkeypatch):
    import time
    from types import SimpleNamespace
    from uuid import UUID

    from timesheet_lab.demo.fixtures import END, START, expected_rows
    from timesheet_lab.worker import main as worker

    person = build_persona("alice")
    person = replace(person, entries=person.entries[:20])
    owner = credentials("fixture_model")
    seed_persona(client, person, owner, lambda: None)
    delays = []
    monkeypatch.setattr(
        worker,
        "settings",
        replace(worker.settings, work_model="rows-v1", work_delay_seconds=0, work_iterations=0),
    )
    monkeypatch.setattr(
        worker, "time", SimpleNamespace(perf_counter=time.perf_counter, sleep=delays.append)
    )
    reverse = {value: key for key, value in owner["jobs"].items()}
    for mode in ("separate", "consolidated"):
        export = request(
            client,
            "POST",
            "/exports",
            json={
                "job_ids": list(owner["jobs"].values()),
                "start_date": START.isoformat(),
                "end_date": END.isoformat(),
                "output_mode": mode,
            },
        ).json()
        for task in export["tasks"]:
            keys = [reverse[task["job_id"]]] if task["job_id"] else list(owner["jobs"])
            count = len(expected_rows(person, keys, START, END))
            previous = len(delays)
            assert worker.process_task(UUID(task["id"])).action == "ack"
            assert delays[-1] == 1 + 0.02 * count
            assert worker.process_task(UUID(task["id"])).duplicate
            assert len(delays) == previous + 1
    assert delays[-1] > max(delays[:-1])

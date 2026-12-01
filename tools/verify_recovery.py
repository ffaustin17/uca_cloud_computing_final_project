"""Black-box Docker recovery verification, separate from performance evaluation.

Uses only this repository's named Compose project and its demo account. Temporarily
pauses consumers/stops the broker; restores both in finally. Run with no overlapping
experiments. DATABASE_URL must identify this local application's database.
"""

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select
from timesheet_lab.scenarios import call, login, timestamp
from timesheet_lab.shared.db import Session
from timesheet_lab.shared.exports import render_csv
from timesheet_lab.shared.models import ExportRequest, ExportResult, ExportTask, OutboxMessage

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = [
    "docker",
    "compose",
    "--env-file",
    str(ROOT / ".env"),
    "-f",
    str(ROOT / "infra/compose.yaml"),
]


def execute(*args):
    subprocess.run(COMPOSE + list(args), cwd=ROOT, check=True)


def await_condition(check, seconds=60):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        time.sleep(0.5)
    raise RuntimeError("Recovery condition timed out")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8080/api")
    parser.add_argument("--username", default="demo")
    args = parser.parse_args()
    folder = ROOT / "artifacts" / "recovery"
    folder.mkdir(parents=True, exist_ok=True)
    evidence = {
        "started_at": timestamp(),
        "environment": "Docker Compose; functional verification only",
    }
    try:
        with login(args) as client:
            jobs = call(client, "GET", "/jobs")
            if not jobs:
                raise RuntimeError("Run timesheet-scenarios seed first")
            body = {
                "job_ids": [jobs[0]["id"]],
                "start_date": "2026-11-01",
                "end_date": "2026-11-30",
            }
            execute("up", "-d", "--no-deps", "--scale", "worker=0", "worker")
            request = call(client, "POST", "/exports", json=body)
            task_id = UUID(request["tasks"][0]["id"])
            with Session() as session:
                task = session.get(ExportTask, task_id)
                task.crash_after_commit = True
                session.commit()
            evidence["crash_task_id"] = str(task_id)
            evidence["crash_armed_at"] = timestamp()
            execute("up", "-d", "--no-deps", "--scale", "worker=1", "worker")

            def completed():
                result = call(client, "GET", f"/exports/{request['id']}")
                return result if result["status"] == "completed" else None

            result = await_condition(completed)

            def restarted():
                response = subprocess.check_output(
                    [
                        "docker",
                        "inspect",
                        "timesheet-lab-worker-1",
                        "--format",
                        "{{.RestartCount}}",
                    ],
                    text=True,
                )
                return int(response) >= 1

            await_condition(restarted)

            def redelivered():
                log = subprocess.check_output(
                    COMPOSE + ["logs", "--no-color", "--tail", "150", "worker"], text=True
                )
                return (
                    log
                    if '"redelivered": true' in log and "injected_crash_after_commit" in log
                    else None
                )

            worker_log = await_condition(redelivered)
            (folder / "worker-crash.log").write_text(worker_log, encoding="utf-8")
            response = client.get(f"/exports/{request['id']}/files/{task_id}")
            response.raise_for_status()
            with Session() as session:
                record = session.get(ExportRequest, UUID(request["id"]))
                expected = render_csv(record.snapshot, str(jobs[0]["id"]))[0]
                assert (
                    session.scalar(
                        select(func.count())
                        .select_from(ExportResult)
                        .where(ExportResult.task_id == task_id)
                    )
                    == 1
                )
                assert not session.get(ExportTask, task_id).crash_after_commit
            assert response.content == expected
            evidence["worker_recovered_at"] = timestamp()
            evidence["worker_checksum"] = hashlib.sha256(response.content).hexdigest()
            evidence["worker_result_count"] = 1

            execute("stop", "rabbitmq")
            evidence["broker_stopped_at"] = timestamp()
            requests = [call(client, "POST", "/exports", json=body) for _ in range(3)]
            task_ids = [UUID(r["tasks"][0]["id"]) for r in requests]
            with Session() as session:
                pending = session.scalar(
                    select(func.count())
                    .select_from(OutboxMessage)
                    .where(
                        OutboxMessage.task_id.in_(task_ids), OutboxMessage.published_at.is_(None)
                    )
                )
            assert pending == 3
            assert client.get("/health/ready").status_code == 200
            evidence["accepted_during_outage"] = [r["id"] for r in requests]
            evidence["outbox_pending_during_outage"] = pending
            execute("start", "rabbitmq")
            evidence["broker_restore_requested_at"] = timestamp()

            def drained():
                return all(
                    call(client, "GET", f"/exports/{r['id']}")["status"] == "completed"
                    for r in requests
                )

            await_condition(drained, 90)
            for request in requests:
                result = call(client, "GET", f"/exports/{request['id']}")
                task = result["tasks"][0]
                response = client.get(f"/exports/{request['id']}/files/{task['id']}")
                response.raise_for_status()
                assert hashlib.sha256(response.content).hexdigest() == task["checksum"]
            evidence["broker_backlog_drained_at"] = timestamp()
            evidence["passed"] = True
    finally:
        execute("start", "rabbitmq")
        execute("up", "-d", "--no-deps", "--scale", "worker=1", "worker")
        evidence["finished_at"] = timestamp()
        (folder / "summary.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()

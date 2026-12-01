"""Operator CLI for deterministic API traffic and evidence collection.

Run from the repository root with backend installed. This tool uses real HTTP and
optional database/management access. It never exposes cluster authority to users.
Each run keeps its raw observations and verifies downloaded bytes against the
accepted snapshot; it does not manufacture performance conclusions.
"""

import argparse
import hashlib
import json
import os
import subprocess
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from sqlalchemy import func, select

from .shared.db import Session
from .shared.exports import render_csv
from .shared.models import ExportRequest, ExportTask, OutboxMessage


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def call(client, method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    response.raise_for_status()
    return response.json()


@contextmanager
def login(args):
    """Credentials are never written to the evidence folder."""
    with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=30) as client:
        password = os.getenv("LAB_PASSWORD", "lab-demo-password")
        token = call(
            client, "POST", "/auth/login", json={"username": args.username, "password": password}
        )
        client.headers["Authorization"] = f"Bearer {token['access_token']}"
        yield client


def seed(args):
    with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=30) as client:
        response = client.post(
            "/auth/signup",
            json={
                "username": args.username,
                "email": f"{args.username}@example.com",
                "password": os.getenv("LAB_PASSWORD", "lab-demo-password"),
                "timezone": "UTC",
            },
        )
        if response.status_code not in (201, 409):
            response.raise_for_status()
    with login(args) as client:
        existing = {j["name"]: j for j in call(client, "GET", "/jobs")}
        ids = []
        for name in ("Acme Corporation", "Burger King", "Microsoft", "Independent consulting"):
            job = existing.get(name) or call(
                client, "POST", "/jobs", json={"name": name, "position": "Team member"}
            )
            ids.append(job["id"])
            entries = call(client, "GET", f"/jobs/{job['id']}/time-entries")
            if not entries and name != "Independent consulting":
                for day in range(1, args.days + 1):
                    call(
                        client,
                        "POST",
                        f"/jobs/{job['id']}/time-entries",
                        json={
                            "started_at": f"2026-11-{day:02}T09:00:00Z",
                            "ended_at": f"2026-11-{day:02}T17:00:00Z",
                            "notes": f"Seeded work day {day}",
                        },
                    )
        print(json.dumps({"user": args.username, "jobs": ids, "empty_job": ids[-1]}))


def observe(request_ids, management):
    """Durable run-scoped task/outbox counts plus global queue depth (isolated lab)."""
    with Session() as session:
        scoped = select(ExportTask.id).where(ExportTask.request_id.in_(request_ids))
        states = dict(
            session.execute(
                select(ExportTask.status, func.count())
                .where(ExportTask.request_id.in_(request_ids))
                .group_by(ExportTask.status)
            ).all()
        )
        pending = session.scalar(
            select(func.count())
            .select_from(OutboxMessage)
            .where(OutboxMessage.task_id.in_(scoped), OutboxMessage.published_at.is_(None))
        )
    sample = {
        "at": timestamp(),
        "states": states,
        "outbox_pending": pending,
        "queue_ready": None,
        "queue_unacknowledged": None,
    }
    try:
        queue = management.get("/api/queues/%2F/exports")
        queue.raise_for_status()
        data = queue.json()
        sample.update(
            queue_ready=data["messages_ready"], queue_unacknowledged=data["messages_unacknowledged"]
        )
    except (httpx.HTTPError, KeyError):
        sample["queue_unavailable"] = True
    return sample


def burst(args):
    folder = Path(args.output) / f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:6]}"
    folder.mkdir(parents=True)
    config = {
        "started_at": timestamp(),
        "username": args.username,
        "base_url": args.base_url,
        "requests": args.requests,
        "mode": args.mode,
        "interval_seconds": args.interval,
        "observation_seconds": args.observe_seconds,
        "label": args.label,
        "start_date": args.start,
        "end_date": args.end,
    }
    try:
        config["commit"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        config["commit"] = "unavailable"
    rows, accepted = [], []
    management_url = os.getenv("RABBITMQ_MANAGEMENT_URL", "http://127.0.0.1:15672")
    with (
        login(args) as client,
        httpx.Client(
            base_url=management_url,
            timeout=2,
            auth=(os.getenv("RABBITMQ_USER", "lab"), os.getenv("RABBITMQ_PASSWORD", "lab")),
        ) as management,
    ):
        jobs = (
            args.job_ids or [j["id"] for j in call(client, "GET", "/jobs") if not j["archived"]][:1]
        )
        if not jobs:
            raise SystemExit("Seed or create at least one job first")
        config["job_ids"] = jobs
        started = time.monotonic()
        started_at = datetime.now(timezone.utc)
        config["started_at"] = started_at.isoformat()
        (folder / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
        first_terminal = None
        with (folder / "samples.jsonl").open("w", encoding="utf-8") as samples:
            for index in range(args.requests):
                before = time.monotonic()
                result = call(
                    client,
                    "POST",
                    "/exports",
                    json={
                        "job_ids": jobs,
                        "start_date": args.start,
                        "end_date": args.end,
                        "output_mode": args.mode,
                    },
                )
                accepted.append(result)
                rows.append(
                    {
                        "index": index,
                        "request_id": result["id"],
                        "accepted_at": timestamp(),
                        "admission_seconds": time.monotonic() - before,
                    }
                )
                # Persist immediately, so partial admission/failure evidence survives an interrupted run.
                (folder / "accepted.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
                sample = observe([UUID(r["id"]) for r in accepted], management)
                sample["elapsed_seconds"] = time.monotonic() - started
                samples.write(json.dumps(sample) + "\n")
                samples.flush()
                time.sleep(max(0, args.interval - (time.monotonic() - before)))
            task_count = sum(r["total"] for r in accepted)
            deadline = started + args.timeout
            while time.monotonic() < deadline:
                sample = observe([UUID(r["id"]) for r in accepted], management)
                elapsed = sample["elapsed_seconds"] = time.monotonic() - started
                samples.write(json.dumps(sample) + "\n")
                samples.flush()
                terminal = sample["states"].get("completed", 0) + sample["states"].get("failed", 0)
                if terminal == task_count:
                    first_terminal = first_terminal or elapsed
                    if elapsed >= args.observe_seconds:
                        break
                time.sleep(args.sample_seconds)
            else:
                raise RuntimeError(f"Timed out; partial evidence retained at {folder}")
        checks = []
        latencies = []
        completed_times = []
        for request in accepted:
            result = call(client, "GET", f"/exports/{request['id']}")
            for task in result["tasks"]:
                if task["status"] != "completed":
                    checks.append({"task_id": task["id"], "status": task["status"], "valid": False})
                    continue
                response = client.get(f"/exports/{request['id']}/files/{task['id']}")
                response.raise_for_status()
                with Session() as session:
                    persisted = session.get(ExportRequest, UUID(request["id"]))
                    expected = render_csv(persisted.snapshot, task["job_id"])[0]
                    accepted_at = persisted.created_at
                checksum = hashlib.sha256(response.content).hexdigest()
                valid = response.content == expected and checksum == task["checksum"]
                checks.append(
                    {
                        "task_id": task["id"],
                        "status": "completed",
                        "valid": valid,
                        "checksum": checksum,
                    }
                )
                latencies.append(
                    (datetime.fromisoformat(task["completed_at"]) - accepted_at).total_seconds()
                )
                completed_times.append(datetime.fromisoformat(task["completed_at"]))
        latencies.sort()
        completed = sum(c["status"] == "completed" for c in checks)
        completion_seconds = (
            (max(completed_times) - started_at).total_seconds() if completed == task_count else None
        )
        summary = {
            "finished_at": timestamp(),
            "requests": len(accepted),
            "tasks": task_count,
            "completed": completed,
            "verified": sum(c["valid"] for c in checks),
            "completion_seconds": completion_seconds,
            "terminal_observed_seconds": first_terminal,
            "observed_seconds": time.monotonic() - started,
            "throughput_tasks_per_second": completed / completion_seconds
            if completion_seconds and completion_seconds > 0
            else None,
            "p95_latency_seconds": latencies[max(0, int(len(latencies) * 0.95 + 0.999) - 1)]
            if latencies
            else None,
            "checks": checks,
        }
        (folder / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(
            json.dumps(
                {"folder": str(folder), **{k: v for k, v in summary.items() if k != "checks"}},
                indent=2,
            )
        )
        if completed != task_count or not all(c["valid"] for c in checks):
            raise SystemExit("Run failed correctness verification; inspect evidence")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8080/api")
    parser.add_argument("--username", default="demo")
    commands = parser.add_subparsers(dest="command", required=True)
    seed_parser = commands.add_parser(
        "seed", help="Create repeatable sample jobs/entries, retaining one empty job"
    )
    seed_parser.add_argument("--days", type=int, choices=range(1, 29), default=10)
    burst_parser = commands.add_parser(
        "burst", help="Submit actual exports and save raw correctness/timing evidence"
    )
    burst_parser.add_argument("--requests", type=int, default=20)
    burst_parser.add_argument("--job-ids", nargs="+")
    burst_parser.add_argument("--mode", choices=["separate", "consolidated"], default="separate")
    burst_parser.add_argument("--start", default="2026-11-01")
    burst_parser.add_argument("--end", default="2026-11-30")
    burst_parser.add_argument("--interval", type=float, default=0)
    burst_parser.add_argument("--sample-seconds", type=float, default=1)
    burst_parser.add_argument("--observe-seconds", type=float, default=0)
    burst_parser.add_argument("--timeout", type=float, default=600)
    burst_parser.add_argument("--output", default="artifacts/runs")
    burst_parser.add_argument("--label", default="manual")
    args = parser.parse_args()
    if args.command == "burst" and (
        args.requests < 1
        or args.interval < 0
        or args.sample_seconds <= 0
        or args.timeout <= 0
        or args.observe_seconds > args.timeout
    ):
        parser.error("Use positive requests/sample/timeout and observation <= timeout")
    seed(args) if args.command == "seed" else burst(args)

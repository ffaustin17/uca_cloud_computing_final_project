"""Prepare and verify owned demo histories through the ordinary application API.

Credentials are checkpointed before signup in an ignored private state file.
Interrupted seeding reconciles exact entry identities; it never deletes, updates,
or blindly retries a POST. Public evidence contains no passwords or tokens.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import secrets
import tempfile
import time
from collections import Counter
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from .fixtures import JOBS, PERIODS, VERSION, build_persona, expected_rows, fingerprint

COLUMNS = ["job", "position", "start", "end", "duration_seconds", "notes"]


def read_private(path):
    """Read an atomic JSON checkpoint, tolerating brief Windows sharing conflicts."""
    deadline = time.monotonic() + 1
    while True:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except PermissionError:
            if os.name != "nt" or time.monotonic() >= deadline:
                raise
            time.sleep(0.02)


def request(client, method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    if not 200 <= response.status_code < 300:
        # Validation errors can echo submitted values. Keep credentials out of errors.
        raise RuntimeError(f"{method} {path} returned HTTP {response.status_code}")
    return response


def save_private(path, state):
    # A unique temporary keeps an interrupted write from blocking the next resume.
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=path.name, suffix=".tmp", delete=False
    ) as handle:
        temporary = Path(handle.name)
        json.dump(state, handle, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    try:
        # Windows readers can briefly hold a destination without delete sharing.
        # Retry that transient sharing violation while retaining the fsynced temp;
        # persistent write failures still leave the previous journal intact.
        deadline = time.monotonic() + 1
        while True:
            try:
                os.replace(temporary, path)
                break
            except PermissionError:
                if os.name != "nt" or time.monotonic() >= deadline:
                    raise
                time.sleep(0.02)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def state_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(path.suffix + ".lock")
    descriptor = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(descriptor)
    try:
        yield
    finally:
        lock.unlink()


def load_state(path, namespace, seed, base_url):
    parts = urlsplit(base_url)
    if (
        parts.scheme not in ("http", "https")
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.query
        or parts.fragment
    ):
        raise ValueError("Use an HTTP(S) base URL without credentials, query or fragment")
    if not re.fullmatch(r"[a-z][a-z0-9_]{2,20}", namespace):
        raise ValueError("Namespace requires 3-21 lowercase letters/digits/underscores")
    expected = {
        "version": VERSION,
        "namespace": namespace,
        "seed": seed,
        "base_url": base_url.rstrip("/"),
    }
    people = {key: build_persona(key, seed) for key in JOBS}
    if path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
        if any(state.get(key) != value for key, value in expected.items()):
            raise ValueError(
                "State fixture/namespace/seed/endpoint differs; use a separate state file"
            )
        for key, person in people.items():
            if state["personas"][key]["fingerprint"] != fingerprint(person):
                raise ValueError("Fixture content changed; use a new version/namespace")
    else:
        state = {
            **expected,
            "personas": {
                key: {
                    "username": f"{key}_{namespace}",
                    "password": secrets.token_urlsafe(32),
                    "user_id": None,
                    "jobs": {},
                    "fingerprint": fingerprint(person),
                }
                for key, person in people.items()
            },
        }
        save_private(path, state)
    return state


def authenticate(client, credentials):
    client.headers.pop("Authorization", None)
    token = request(
        client,
        "POST",
        "/auth/login",
        json={
            "username": credentials["username"],
            "password": credentials["password"],
        },
    ).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    identity = request(client, "GET", "/auth/me").json()
    if credentials["user_id"] and identity["id"] != credentials["user_id"]:
        raise RuntimeError("Authenticated fixture account identity changed")
    if identity["timezone"] != "America/Chicago":
        raise RuntimeError("Fixture account timezone changed; refusing to overwrite")
    credentials["user_id"] = identity["id"]


def entry_identity(value):
    return (
        datetime.fromisoformat(value["started_at"]).astimezone(UTC),
        datetime.fromisoformat(value["ended_at"]).astimezone(UTC),
        value["notes"],
    )


def seed_persona(client, person, credentials, checkpoint):
    """Resume missing expected data; refuse edited, additional or duplicate records."""
    if not credentials["user_id"]:
        client.headers.pop("Authorization", None)
        response = client.post(
            "/auth/signup",
            json={
                "username": credentials["username"],
                "email": credentials["username"] + "@example.com",
                "password": credentials["password"],
                "timezone": person.timezone,
            },
        )
        if response.status_code not in (201, 409):
            raise RuntimeError(f"Fixture signup returned HTTP {response.status_code}")
    authenticate(client, credentials)
    checkpoint()
    existing = request(client, "GET", "/jobs").json()
    names = [item["name"] for item in existing]
    if len(set(names)) != len(names) or not set(names) <= {job.name for job in person.jobs}:
        raise RuntimeError("Unexpected/duplicate jobs in fixture account; refusing to modify")
    by_name = {item["name"]: item for item in existing}
    created = 0
    for job in person.jobs:
        current = by_name.get(job.name)
        if current is None:
            current = request(
                client, "POST", "/jobs", json={"name": job.name, "position": job.position}
            ).json()
        if current["position"] != job.position or current["archived"]:
            raise RuntimeError("Fixture job was edited or archived; refusing to overwrite")
        if credentials["jobs"].get(job.key, current["id"]) != current["id"]:
            raise RuntimeError("Fixture job identity changed")
        credentials["jobs"][job.key] = current["id"]
        checkpoint()
        path = f"/jobs/{current['id']}/time-entries"
        actual = Counter(entry_identity(item) for item in request(client, "GET", path).json())
        wanted = [entry for entry in person.entries if entry.job_key == job.key]
        expected = Counter((entry.start, entry.end, entry.notes) for entry in wanted)
        if actual - expected:
            raise RuntimeError("Unexpected/edited/duplicate fixture entries; refusing to overwrite")
        for entry in wanted:
            identity = (entry.start, entry.end, entry.notes)
            if actual[identity]:
                actual[identity] -= 1
                continue
            request(
                client,
                "POST",
                path,
                json={
                    "started_at": entry.start.isoformat(),
                    "ended_at": entry.end.isoformat(),
                    "notes": entry.notes,
                },
            )
            created += 1
        verified = Counter(entry_identity(item) for item in request(client, "GET", path).json())
        if verified != expected:
            raise RuntimeError("Seeded history differs from fixture")
    return {
        "persona": person.key,
        "jobs": len(person.jobs),
        "entries": len(person.entries),
        "created_entries": created,
        "fingerprint": fingerprint(person),
    }


def validate_csv(content, person, keys, start, end):
    """Compare all CSV field values with fixture-derived expectations, not rendering."""
    reader = csv.DictReader(io.StringIO(content.decode("utf-8")))
    if reader.fieldnames != COLUMNS:
        raise AssertionError("CSV header differs from contract")
    actual = Counter(tuple(row[column] for column in COLUMNS) for row in reader)
    expected = Counter(
        tuple(row[column] for column in COLUMNS) for row in expected_rows(person, keys, start, end)
    )
    if actual != expected:
        raise AssertionError("CSV rows differ from independent fixture expectations")
    return {
        "rows": sum(actual.values()),
        "seconds": sum(int(row[4]) * count for row, count in actual.items()),
        "sha256": hashlib.sha256(content).hexdigest(),
    }


def verify_exports(client, person, credentials, periods, evidence, checkpoint, timeout=120):
    if set(credentials["jobs"]) != {job.key for job in person.jobs}:
        raise RuntimeError("Finish seeding this persona before verifying exports")
    authenticate(client, credentials)
    for period in periods:
        start, end = PERIODS[period]
        for mode in ("separate", "consolidated"):
            accepted = request(
                client,
                "POST",
                "/exports",
                json={
                    "job_ids": list(credentials["jobs"].values()),
                    "start_date": start.isoformat(),
                    "end_date": end.isoformat(),
                    "output_mode": mode,
                },
            ).json()
            item = {
                "persona": person.key,
                "period": period,
                "mode": mode,
                "request_id": accepted["id"],
                "tasks": [],
            }
            evidence.append(item)
            checkpoint()  # Retain accepted identity even if observation is interrupted.
            expected_count = len(person.jobs) if mode == "separate" else 1
            if accepted["total"] != expected_count:
                raise AssertionError("Wrong request-to-task mapping")
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                result = request(client, "GET", f"/exports/{accepted['id']}").json()
                if result["status"] == "failed":
                    raise RuntimeError("An accepted fixture export failed")
                if result["status"] == "completed":
                    break
                time.sleep(0.2)
            else:
                raise TimeoutError("Fixture export did not complete before its deadline")
            reverse = {value: key for key, value in credentials["jobs"].items()}
            if len(result["tasks"]) != expected_count:
                raise AssertionError("Completed request has an unexpected number of tasks")
            for task in result["tasks"]:
                keys = (
                    list(credentials["jobs"])
                    if mode == "consolidated"
                    else [reverse[task["job_id"]]]
                )
                response = request(client, "GET", f"/exports/{accepted['id']}/files/{task['id']}")
                checked = validate_csv(response.content, person, keys, start, end)
                if (
                    checked["sha256"] != task["checksum"]
                    or response.headers["X-Content-SHA256"] != checked["sha256"]
                    or task["row_count"] != checked["rows"]
                ):
                    raise AssertionError("Saved/download checksum or row count differs")
                item["tasks"].append({"task_id": task["id"], **checked})
            checkpoint()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seed", "verify"))
    parser.add_argument("--state-file", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8080/api")
    parser.add_argument("--namespace", default="demo_v1")
    parser.add_argument("--seed", type=int, default=6397)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--persona", action="append", choices=tuple(JOBS))
    parser.add_argument("--period", action="append", choices=tuple(PERIODS))
    args = parser.parse_args()
    artifacts = (Path.cwd() / "artifacts").resolve()
    if not args.state_file.resolve().is_relative_to(
        artifacts
    ) or not args.output.resolve().is_relative_to(artifacts):
        parser.error(
            "Run from repository root and keep private state/evidence under ignored artifacts/"
        )
    if args.output.exists() or args.state_file.resolve() == args.output.resolve():
        parser.error("Use a fresh evidence output file distinct from private state")
    if args.action == "verify" and not args.state_file.exists():
        parser.error("Seed the private state first")
    evidence = {
        "passed": False,
        "version": VERSION,
        "seed": args.seed,
        "action": args.action,
        "results": [],
    }

    def checkpoint():
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    with state_lock(args.state_file):
        state = load_state(args.state_file, args.namespace, args.seed, args.base_url)
        with httpx.Client(base_url=state["base_url"], timeout=30) as client:
            try:
                for key in args.persona or JOBS:
                    person, credentials = build_persona(key, args.seed), state["personas"][key]
                    if args.action == "seed":
                        summary = seed_persona(
                            client,
                            person,
                            credentials,
                            lambda: save_private(args.state_file, state),
                        )
                        evidence["results"].append(summary)
                        print(json.dumps(summary))
                    else:
                        verify_exports(
                            client,
                            person,
                            credentials,
                            args.period or PERIODS,
                            evidence["results"],
                            checkpoint,
                        )
                evidence["passed"] = True
            except Exception as exc:
                evidence["error_type"] = type(exc).__name__
                raise
            finally:
                checkpoint()
    print(json.dumps({"passed": True, "evidence": str(args.output)}))


if __name__ == "__main__":
    main()

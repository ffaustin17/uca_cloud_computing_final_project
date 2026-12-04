"""Read-only local operator observation and retryable Grafana event delivery."""

import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
from pydantic import Field, model_validator

from .data_cli import read_private, save_private
from .recovery import ROOT, AlreadyOwned, Configuration, Control, Docker, ownership


class ObserverConfig(Configuration):
    grafana_url: str = "http://127.0.0.1:43000"
    grafana_token_file: Path
    state_file: Path = ROOT / "artifacts/demo-control/observer.json"
    interval_seconds: float = Field(default=2, ge=1, le=10)

    @model_validator(mode="after")
    def private_paths(self):
        url = urlsplit(self.grafana_url)
        if (
            url.scheme not in ("http", "https")
            or url.hostname not in ("localhost", "127.0.0.1", "::1")
            or url.username
            or url.query
            or url.fragment
        ):
            raise ValueError("Local Grafana requires a credential-free loopback URL")
        self.grafana_token_file = (ROOT / self.grafana_token_file).resolve()
        self.state_file = (ROOT / self.state_file).resolve()
        if not self.state_file.is_relative_to(ROOT / "artifacts"):
            raise ValueError("Observer state must remain under artifacts")
        return self


def memory_bytes(value):
    match = re.fullmatch(r"([0-9.]+)\s*(B|kB|MB|GB|KiB|MiB|GiB)", value.strip())
    if not match:
        raise ValueError("Unrecognized Docker memory unit")
    return (
        float(match[1])
        * {
            "B": 1,
            "kB": 1000,
            "MB": 10**6,
            "GB": 10**9,
            "KiB": 1024,
            "MiB": 1024**2,
            "GiB": 1024**3,
        }[match[2]]
    )


ANNOTATED = {
    "window_started",
    "traffic_applied",
    "publisher_applied",
    "publication_cycle",
    "operator_observation",
    "session_completed",
    "session_failed",
    "controller_restarted",
    "ui_export_accepted",
    "worker_crashed",
    "task_redelivered",
    "duplicate_ack",
    "task_committed",
}


def annotation_text(event):
    kind = event["kind"]
    if kind == "traffic_applied":
        config = event["traffic"]
        return f"Traffic {event['desired']}: {config['interval_seconds']:g}s per user"
    if kind == "publisher_applied":
        return f"Publisher {'paused' if event['paused'] else 'active'}: batch {event.get('batch_size', 100)}, interval {event.get('interval_seconds', 1):g}s"
    if kind == "publication_cycle":
        return f"Published {event['sent']} task intent(s)"
    if kind == "operator_observation":
        return f"{event['resource'].capitalize()}: {event['observed_state'].replace('_', ' ')}"
    return {
        "window_started": "UI observation window started",
        "session_completed": "Run verified and drained",
        "session_failed": "Run needs investigation",
        "controller_restarted": "Controller restarted; admission paused",
        "ui_export_accepted": "UI export accepted",
        "worker_crashed": "Worker exited after commit, before ACK",
        "task_redelivered": "Task redelivered",
        "duplicate_ack": "Committed result verified; duplicate ACK sent",
        "task_committed": "UI result committed",
    }[kind]


class Annotations:
    def __init__(self, client, checkpoint):
        self.client, self.checkpoint = client, checkpoint

    def deliver(self, controller_id, events, view):
        if self.checkpoint.get("controller_id") != controller_id:
            self.checkpoint.update(
                controller_id=controller_id, cursor=events[-1]["sequence"] if events else 0
            )
            return
        pending = [
            event for event in events if event["sequence"] > self.checkpoint.get("cursor", 0)
        ]
        if pending and pending[0]["sequence"] > self.checkpoint.get("cursor", 0) + 1:
            self.checkpoint["event_gaps"] = self.checkpoint.get("event_gaps", 0) + 1
        # Event catch-up must yield to fresh operational measurements. Each HTTP
        # request is separately bounded; resume the saved cursor next tick.
        deadline = time.monotonic() + 1
        for event in pending[:30]:
            if time.monotonic() >= deadline:
                break
            eligible = event["kind"] in ANNOTATED and (
                event["kind"] != "task_committed"
                or (view and view["kind"] == "ui" and event.get("view_id") == view["id"])
            )
            if eligible:
                tag = (
                    "lab-event-"
                    + hashlib.sha256(f"{controller_id}:{event['sequence']}".encode()).hexdigest()
                )
                response = self.client.get(
                    "/api/annotations",
                    params={"dashboardUID": "timesheet-demo", "tags": tag, "limit": 1000},
                )
                response.raise_for_status()
                if not any(tag in row.get("tags", []) for row in response.json()):
                    response = self.client.post(
                        "/api/annotations",
                        json={
                            "dashboardUID": "timesheet-demo",
                            "time": round(event["at"] * 1000),
                            "text": annotation_text(event),
                            "tags": ["lab-demo", tag, event["kind"]],
                        },
                    )
                    response.raise_for_status()
            self.checkpoint["cursor"] = event["sequence"]


class Observer:
    def __init__(self, config):
        self.config = config
        self.docker = Docker(config.project)
        self.control = Control(config, None)
        token = config.grafana_token_file.read_text(encoding="utf-8").strip()
        self.grafana = httpx.Client(
            base_url=config.grafana_url, headers={"Authorization": "Bearer " + token}, timeout=2
        )
        self.saved = read_private(config.state_file) if config.state_file.exists() else {}
        self.saved.pop("stopped_at", None)
        self.dispatch = Annotations(self.grafana, self.saved)
        self.observer_id, self.sequence, self.view_id = str(uuid4()), 0, None
        self.task_ids, self.known_tasks = set(), False
        self.model_key, self.model = None, None
        self.resources_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="demo-resources")
        self.stop = False

    def inventory(self, service):
        ids = self.docker.call(
            "ps",
            "-a",
            "-q",
            "--filter",
            "label=com.docker.compose.project=" + self.config.project,
            "--filter",
            "label=com.docker.compose.service=" + service,
        ).split()
        return [self.docker.inspect(value, service) for value in ids]

    def resources(self):
        frame = {}
        workers = self.inventory("worker")
        running = [row for row in workers if row["status"] == "running"]
        frame["running_workers"] = len(running)
        cpu, memory = 0, 0
        if running:
            raw = self.docker.call(
                "stats",
                "--no-stream",
                "--format",
                "{{json .}}",
                *[row["id"] for row in running],
            )
            rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
            if len(rows) != len(running):
                raise ValueError("Incomplete Docker resource observations")
            cpu = sum(float(row["CPUPerc"].rstrip("%")) / 100 for row in rows)
            memory = sum(memory_bytes(row["MemUsage"].split("/")[0]) for row in rows)
            key = tuple(row["id"] for row in running)
            if key != self.model_key:
                model = json.loads(
                    self.docker.call(
                        "exec",
                        "-i",
                        running[0]["id"],
                        "python",
                        "-m",
                        "timesheet_lab.demo.operator_db",
                        body={"action": "work_config"},
                    )
                )
                self.model_key, self.model = key, model["work_model"]
            frame["work_model"] = self.model
        frame.update(cpu_cores=cpu, memory_bytes=memory)
        frame["docker_at"] = time.time()
        return frame, workers

    def frame(self, status, evidence):
        view = status["view"]
        if view["id"] != self.view_id:
            self.view_id, self.task_ids, self.known_tasks = view["id"], set(), False
        frame = {
            "view_id": view["id"],
            "observer_id": self.observer_id,
            "sequence": self.sequence + 1,
            "observed_at": time.time(),
            "events": [],
        }
        errors = []
        api = self.inventory("api")
        if len(api) != 1:
            raise ValueError("Expected one operator SQL execution target")
        baseline = {"api": api[0]}
        # Slow container stats cannot add their full latency ahead of SQL sampling.
        resources = self.resources_pool.submit(self.resources)
        try:
            if view["kind"] == "bots":
                scope = {
                    "request_ids": [
                        row["request_id"]
                        for row in evidence["session"]["requests"]
                        if row.get("request_id")
                    ]
                }
            else:
                fixtures = read_private(self.config.fixture_file)
                scope = {
                    "user_ids": [row["user_id"] for row in fixtures["personas"].values()],
                    "since": datetime.fromtimestamp(view["started_at"], UTC).isoformat(),
                    "until": datetime.fromtimestamp(view["deadline"], UTC).isoformat(),
                }
            snapshot = self.docker.db(baseline, "snapshot", **scope)
            frame["database"] = snapshot["database"]
            frame["database_at"] = snapshot["database_at"]
            self.task_ids, self.known_tasks = set(snapshot["task_ids"]), True
            if view["kind"] == "ui":
                for row in snapshot["accepted"]:
                    frame["events"].append(
                        self.make_event("ui_export_accepted", row["at"], row["id"])
                    )
            for row in snapshot["committed"]:
                frame["events"].append(self.make_event("task_committed", row["at"], row["id"]))
        except Exception as exc:
            errors.append("database:" + type(exc).__name__)
        try:
            resource_frame, workers = resources.result()
            frame.update(resource_frame)
            if self.known_tasks:
                events = []
                since = datetime.fromtimestamp(view["started_at"], UTC).isoformat()
                for worker in workers:
                    events.extend(self.docker.events({"worker": worker}, since, self.task_ids))
                frame.update(
                    crash_deliveries=sum(
                        row["event"] == "injected_crash_after_commit" for row in events
                    ),
                    redeliveries=sum(
                        row["event"] == "task_received" and row.get("redelivered") is True
                        for row in events
                    ),
                    duplicate_acks=sum(
                        row["event"] == "task_ack_sent" and row.get("duplicate") is True
                        for row in events
                    ),
                )
                for row in events:
                    kind = {
                        "injected_crash_after_commit": "worker_crashed",
                        "task_received": "task_redelivered" if row.get("redelivered") else None,
                        "task_ack_sent": "duplicate_ack" if row.get("duplicate") else None,
                    }.get(row["event"])
                    if kind:
                        frame["events"].append(
                            self.make_event(
                                kind,
                                datetime.fromisoformat(
                                    row["at"].replace("Z", "+00:00")
                                ).timestamp(),
                                row["task_id"],
                            )
                        )
                work = sorted(
                    (row for row in events if row["event"] == "task_work_finished"),
                    key=lambda row: row["at"],
                )
                if work:
                    frame.update(
                        last_render_seconds=work[-1]["csv_render_seconds"],
                        last_modeled_wait_seconds=work[-1]["observed_wait_seconds"],
                    )
                frame["logs_at"] = time.time()
        except Exception as exc:
            errors.append("docker:" + type(exc).__name__)
        try:
            frame["api_ready"] = (
                httpx.get(self.config.api_url + "/health/ready", timeout=2).status_code == 200
            )
            frame["api_at"] = time.time()
        except httpx.HTTPError:
            errors.append("api:unavailable")
        frame["observed_at"] = time.time()
        frame["events"] = frame["events"][-500:]
        self.sequence += 1
        self.saved["source_errors"] = errors
        return frame

    @staticmethod
    def make_event(kind, at, identity):
        return {
            "event_id": hashlib.sha256(f"{kind}:{identity}:{at}".encode()).hexdigest(),
            "kind": kind,
            "at": at,
        }

    def tick(self):
        status = self.control.get()
        evidence = self.control.get("evidence")
        if status.get("view"):
            frame = self.frame(status, evidence)
            response = self.control.client.post("/v1/telemetry", json=frame)
            response.raise_for_status()
        try:
            self.dispatch.deliver(status["controller_id"], evidence["events"], status.get("view"))
            self.saved["annotations_ok"] = True
        except httpx.HTTPError:
            self.saved["annotations_ok"] = False
        self.saved.update(
            observed_at=time.time(),
            observer_pid=os.getpid(),
            view_id=status["view"]["id"] if status.get("view") else None,
        )
        save_private(self.config.state_file, self.saved)

    def run(self, seconds):
        deadline = time.monotonic() + seconds
        try:
            while (
                not self.stop
                and not self.config.state_file.with_suffix(".stop").exists()
                and time.monotonic() < deadline
            ):
                started = time.monotonic()
                try:
                    self.tick()
                    self.saved.pop("error_type", None)
                except Exception as exc:
                    self.saved.update(
                        error_type=type(exc).__name__,
                        observer_pid=os.getpid(),
                        observed_at=time.time(),
                    )
                    save_private(self.config.state_file, self.saved)
                self.saved["tick_seconds"] = time.monotonic() - started
                time.sleep(max(0.1, self.config.interval_seconds - (time.monotonic() - started)))
        finally:
            self.resources_pool.shutdown(wait=True, cancel_futures=True)
            self.control.close()
            self.grafana.close()
            self.saved["stopped_at"] = time.time()
            save_private(self.config.state_file, self.saved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "run", "status", "stop"])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=3600)
    args = parser.parse_args()
    if not 30 <= args.seconds <= 7200:
        parser.error("Observer duration must be 30..7200 seconds")
    config = ObserverConfig(**read_private(args.config))
    config.state_file.parent.mkdir(parents=True, exist_ok=True)
    lock = config.state_file.with_suffix(".lock")
    if args.action == "run":
        with ownership(lock):
            observer = Observer(config)
            signal.signal(signal.SIGTERM, lambda *_: setattr(observer, "stop", True))
            signal.signal(signal.SIGINT, lambda *_: setattr(observer, "stop", True))
            observer.run(args.seconds)
    elif args.action == "start":
        try:
            with ownership(lock):
                pass
        except AlreadyOwned:
            raise SystemExit("An observer already owns this state file") from None
        config.state_file.with_suffix(".stop").unlink(missing_ok=True)
        with config.state_file.with_suffix(".log").open("ab") as log:
            kwargs = (
                {
                    "creationflags": subprocess.DETACHED_PROCESS
                    | subprocess.CREATE_NEW_PROCESS_GROUP
                    | subprocess.CREATE_NO_WINDOW
                }
                if os.name == "nt"
                else {"start_new_session": True}
            )
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "timesheet_lab.demo.observe",
                    "run",
                    "--config",
                    str(args.config.resolve()),
                    "--seconds",
                    str(args.seconds),
                ],
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                close_fds=True,
                **kwargs,
            )
        print(json.dumps({"launcher_pid": process.pid, "state_file": str(config.state_file)}))
    elif args.action == "stop":
        save_private(config.state_file.with_suffix(".stop"), {"requested_at": time.time()})
        print(json.dumps({"stop_requested": True}))
    else:
        print(json.dumps(read_private(config.state_file), indent=2))


if __name__ == "__main__":
    main()

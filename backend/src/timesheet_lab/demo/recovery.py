"""Detached Compose recovery guardian and reconnectable operator client.

Only this operator process invokes Docker. The application/controller never gains
infrastructure access. A durable baseline precedes faults; a detached guardian owns
the observation timer, restoration and verification independently of the terminal.
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import httpx
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .data_cli import read_private, save_private

ROOT = Path(__file__).resolve().parents[4]
PERSONAS = {"publisher": "alice", "broker": "bob", "worker": "charlie"}
SERVICES = {"publisher": "publisher", "broker": "rabbitmq", "worker": "worker"}


class AlreadyOwned(RuntimeError):
    """Only a failed kernel-lock acquisition, never a later journal I/O error."""


class Configuration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{1,62}$")
    control_url: str = "http://127.0.0.1:49010"
    api_url: str = "http://127.0.0.1:48001"
    operator_token_file: Path
    fixture_file: Path
    run_directory: Path = ROOT / "artifacts/recovery"

    @model_validator(mode="after")
    def local_scope(self):
        for value in (self.control_url, self.api_url):
            url = urlsplit(value)
            if (
                url.scheme not in ("http", "https")
                or url.hostname not in ("localhost", "127.0.0.1", "::1")
                or url.username
                or url.query
                or url.fragment
            ):
                raise ValueError("Compose recovery requires credential-free loopback URLs")
        for name in ("operator_token_file", "fixture_file", "run_directory"):
            value = getattr(self, name)
            setattr(
                self, name, (ROOT / value).resolve() if not value.is_absolute() else value.resolve()
            )
        if not self.run_directory.is_relative_to(ROOT / "artifacts"):
            raise ValueError("Recovery evidence must stay under repository artifacts")
        return self


class Options(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    scenario: str = Field(pattern="^(publisher|broker|worker)$")
    requests: int = Field(default=8, ge=1, le=40)
    interval_seconds: float = Field(default=2, ge=0.2, le=30)
    hold_seconds: float = Field(default=30, ge=10, le=120)
    drain_seconds: float = Field(default=300, ge=20, le=600)

    @model_validator(mode="after")
    def fits(self):
        if (self.requests - 1) * self.interval_seconds > self.hold_seconds - 2:
            raise ValueError("Request schedule must fit inside the observation window")
        return self


@contextmanager
def ownership(path):
    """Kernel-owned locks survive stale lock files and release after process death."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt

                if handle.tell() == 0:
                    handle.write(b"0")
                    handle.flush()
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise AlreadyOwned("Another guardian owns this project") from None
        yield


class Docker:
    def __init__(self, project):
        self.project = project

    def call(self, *args, body=None, timeout=15):
        result = subprocess.run(
            ["docker", *args],
            input=json.dumps(body) if body is not None else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if result.returncode:
            raise RuntimeError("Docker operation failed; inspect the named project")
        return result.stdout

    def inspect(self, identity, service):
        data = json.loads(self.call("inspect", identity))[0]
        labels = data["Config"].get("Labels", {})
        if (
            labels.get("com.docker.compose.project") != self.project
            or labels.get("com.docker.compose.service") != service
        ):
            raise ValueError("Container is outside the recorded project/service")
        # Never save inspect's environment, labels or mounts: they can contain secrets.
        return {
            "id": data["Id"],
            "service": service,
            "image": data["Image"],
            "status": data["State"]["Status"],
            "health": data["State"].get("Health", {}).get("Status"),
            "restarts": data["RestartCount"],
        }

    def baseline(self):
        endpoint = os.getenv("DOCKER_HOST") or json.loads(
            self.call("context", "inspect", "--format", "{{json .Endpoints.docker.Host}}")
        )
        if not endpoint.startswith(("npipe://", "unix://")):
            raise ValueError("The Compose adapter requires a local Docker socket/context")
        baseline = {}
        for service in ("api", "publisher", "worker", "rabbitmq", "postgres"):
            ids = self.call(
                "ps",
                "-a",
                "-q",
                "--filter",
                "label=com.docker.compose.project=" + self.project,
                "--filter",
                "label=com.docker.compose.service=" + service,
            ).split()
            if len(ids) != 1:
                raise ValueError("Recovery requires exactly one container for each baseline role")
            state = self.inspect(ids[0], service)
            if state["status"] != "running" or state["health"] not in (None, "healthy"):
                raise ValueError("Every baseline role must be running and healthy")
            baseline[service] = state
        return baseline

    def db(self, baseline, action, **fields):
        identity = baseline["api"]["id"]
        self.inspect(identity, "api")
        return json.loads(
            self.call(
                "exec",
                "-i",
                identity,
                "python",
                "-m",
                "timesheet_lab.demo.operator_db",
                body={"action": action, **fields},
            )
        )

    def queue(self, baseline):
        identity = baseline["rabbitmq"]["id"]
        self.inspect(identity, "rabbitmq")
        data = json.loads(
            self.call(
                "exec",
                identity,
                "rabbitmqctl",
                "--quiet",
                "list_queues",
                "--formatter",
                "json",
                "name",
                "messages_ready",
                "messages_unacknowledged",
                "consumers",
            )
        )
        return next(row for row in data if row["name"] == "exports")

    def start(self, baseline, service):
        state = self.inspect(baseline[service]["id"], service)
        if state["status"] != "running":
            self.call("start", state["id"])

    def stop(self, baseline, service):
        state = self.inspect(baseline[service]["id"], service)
        self.call("stop", "--time", "5", state["id"])
        if self.inspect(state["id"], service)["status"] != "exited":
            raise RuntimeError("Requested service is not observed stopped")

    def events(self, baseline, since, task_ids):
        text = self.call("logs", "--timestamps", "--since", since, baseline["worker"]["id"])
        selected = []
        for line in text.splitlines():
            try:
                at, raw = line.split(" ", 1)
                event = json.loads(raw)
                if event.get("task_id") in task_ids:
                    selected.append(
                        {
                            "at": at,
                            **{
                                key: value
                                for key, value in event.items()
                                if key
                                in (
                                    "event",
                                    "task_id",
                                    "checksum",
                                    "rows",
                                    "csv_render_seconds",
                                    "observed_wait_seconds",
                                    "work_model",
                                    "duplicate",
                                    "redelivered",
                                    "delivery_tag",
                                )
                            },
                        }
                    )
            except (ValueError, TypeError):
                continue
        return selected


class Control:
    def __init__(self, config, operation_id):
        credential = config.operator_token_file.read_text(encoding="utf-8").strip()
        if len(credential) < 32:
            raise ValueError("Invalid operator credential file")
        self.client = httpx.Client(
            base_url=config.control_url,
            headers={"Authorization": "Bearer " + credential},
            timeout=5,
        )
        self.operation_id = operation_id

    def get(self, path="status"):
        response = self.client.get("/v1/" + path)
        response.raise_for_status()
        return response.json()

    def change(self, path, **fields):
        payload = {
            "command_id": str(uuid4()),
            "expected_revision": self.get()["revision"],
            "operation_id": self.operation_id,
            **fields,
        }
        for attempt in range(3):
            try:
                result = self.client.post("/v1/" + path, json=payload)
                if result.status_code == 409 and result.json().get("detail", "").startswith(
                    "Configuration revision changed"
                ):
                    payload.update(
                        command_id=str(uuid4()), expected_revision=self.get()["revision"]
                    )
                    if attempt < 2:
                        continue
                result.raise_for_status()
                return result.json()
            except httpx.TransportError:
                if attempt == 2:
                    raise

    def close(self):
        self.client.close()


def crash_proof(events, task_id):
    """Require the same task's commit -> crash -> redelivery -> duplicate ACK order."""
    expected = [
        lambda row: row.get("event") == "result_committed",
        lambda row: row.get("event") == "injected_crash_after_commit",
        lambda row: row.get("event") == "task_received" and row.get("redelivered") is True,
        lambda row: row.get("event") == "task_ack_sent" and row.get("duplicate") is True,
    ]
    index = 0
    for row in events:
        if row.get("task_id") == task_id and expected[index](row):
            index += 1
            if index == len(expected):
                return True
    return False


def worker_recovered(events, task_id, worker):
    """Correlate this task's failure with a running restarted consumer.

    Docker's deliberate stop/start boundary can reset RestartCount between
    scenarios. A delta against the earlier running container is not monotonic.
    The task-specific ordered log sequence remains the primary failure proof.
    """
    return crash_proof(events, task_id) and worker["status"] == "running" and worker["restarts"] > 0


class Guardian:
    def __init__(self, config, folder):
        self.config, self.folder = config, folder
        self.state = read_private(folder / "state.json")
        self.options = Options(**self.state["options"])
        self.docker = Docker(config.project)
        self.control = Control(config, self.state["id"])
        self.interrupted = False

    def update(self, stage=None, **fields):
        if stage and stage != self.state.get("stage"):
            self.state.setdefault("events", []).append(
                {"at": datetime.now(UTC).isoformat(), "stage": stage}
            )
        self.state.update(fields, heartbeat_at=time.time())
        if stage:
            self.state["stage"] = stage
        save_private(self.folder / "state.json", self.state)

    def requested(self):
        return self.interrupted or (self.folder / "restore.request").exists()

    def wait(self, check, seconds, *, cancellable=False):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if cancellable and self.requested():
                raise InterruptedError("Restoration requested")
            result = check()
            if result:
                return result
            self.update()
            time.sleep(0.5)
        raise TimeoutError("Observed condition did not become ready")

    def observed_event(self, state):
        self.control.change("operator-events", resource=self.options.scenario, observed_state=state)

    def scope(self):
        evidence = self.control.get("evidence")
        if evidence["session"]["id"] != self.state["session_id"]:
            raise RuntimeError("Controller session ownership changed")
        return evidence

    def inspect_work(self):
        evidence = self.scope()
        ids = [
            row["request_id"] for row in evidence["session"]["requests"] if row.get("request_id")
        ]
        return self.docker.db(self.state["baseline"], "inspect", request_ids=ids)

    def run(self, recover_only=False):
        if recover_only:
            current = self.control.get().get("operation")
            if not current or current["id"] != self.state["id"]:
                self.control.close()
                return  # Preserve completed evidence; this run no longer owns mutations.
        claimed = recover_only
        try:
            if recover_only:
                if self.state.get("cleanup_error_type"):
                    self.state.setdefault("cleanup_failures", []).append(
                        {
                            "at": self.state.get("heartbeat_at"),
                            "error_type": self.state["cleanup_error_type"],
                        }
                    )
                self.update(
                    "Recovering", guardian_pid=os.getpid(), restoration_source="explicit_recover"
                )
                return
            baseline = self.docker.baseline()
            queue = self.docker.queue(baseline)
            if (
                queue["messages_ready"]
                or queue["messages_unacknowledged"]
                or queue["consumers"] != 1
            ):
                raise ValueError("Require one idle consumer and an empty application queue")
            self.update(baseline=baseline)
            self.control.change("recovery/claim", scenario=self.options.scenario)
            claimed = True
            self.update(
                "Preparing",
                baseline=baseline,
                queue_before=queue,
                started_at=datetime.now(UTC).isoformat(),
            )
            self.control.change(
                "start",
                paused=True,
                active_personas=[PERSONAS[self.options.scenario]],
                initial_sequence=5 if self.options.scenario == "worker" else 0,
                interval_seconds=self.options.interval_seconds,
                duration_seconds=self.options.hold_seconds + 30,
                max_requests=self.options.requests,
                max_outstanding_tasks=200,
                drain_timeout_seconds=self.options.drain_seconds,
            )
            self.update(session_id=self.control.get()["session"]["id"])
            status = self.wait(
                lambda: s if (s := self.control.get())["session"]["state"] == "Paused" else None, 25
            )
            self.update(session_id=status["session"]["id"])
            worker_config = json.loads(
                self.docker.call(
                    "exec",
                    "-i",
                    baseline["worker"]["id"],
                    "python",
                    "-m",
                    "timesheet_lab.demo.operator_db",
                    body={"action": "work_config"},
                )
            )
            if worker_config["queue"] != "exports":
                raise ValueError("Recovery adapter expects the isolated exports queue")
            if self.requested():
                raise InterruptedError("Restoration requested before fault")
            self.update(
                "Armed",
                guardian_pid=os.getpid(),
                worker_config=worker_config,
                restore_deadline=time.time() + self.options.hold_seconds,
            )
            self.observed_event("fault_armed")
            service = SERVICES[self.options.scenario]
            self.docker.stop(baseline, service)
            self.observed_event("stopped")
            self.update("FaultStopped", stopped_at=datetime.now(UTC).isoformat())
            self.control.change("traffic", paused=False)
            if self.options.scenario == "worker":
                first = self.wait(
                    lambda: next(
                        (
                            row
                            for row in self.scope()["session"]["requests"]
                            if row.get("request_id")
                        ),
                        None,
                    ),
                    10,
                    cancellable=True,
                )
                detail = self.inspect_work()
                task_id = detail["tasks"][0]["id"]
                fixture = json.loads(self.config.fixture_file.read_text(encoding="utf-8"))
                target = {
                    "task_id": task_id,
                    "request_id": first["request_id"],
                    "user_id": fixture["personas"]["charlie"]["user_id"],
                }
                self.update(target=target)
                self.docker.db(baseline, "arm", **target)
                self.docker.start(baseline, "worker")
                self.update(crash_armed_at=datetime.now(UTC).isoformat())
            self.update("Observing")
            while time.time() < self.state["restore_deadline"] and not self.requested():
                ready = (
                    httpx.get(self.config.api_url + "/health/ready", timeout=5).status_code == 200
                )
                observation = self.inspect_work()
                self.state.setdefault("observations", []).append(
                    {
                        "at": time.time(),
                        "api_ready": ready,
                        "publisher_running": self.docker.inspect(
                            baseline["publisher"]["id"], "publisher"
                        )["status"]
                        == "running",
                        "broker_running": self.docker.inspect(
                            baseline["rabbitmq"]["id"], "rabbitmq"
                        )["status"]
                        == "running",
                        **observation,
                    }
                )
                self.update()
                time.sleep(1)
        except Exception as exc:
            self.update(error_type=type(exc).__name__)
        finally:
            if not claimed and self.state.get("baseline"):
                try:
                    owner = self.control.get().get("operation")
                    claimed = bool(owner and owner["id"] == self.state["id"])
                except httpx.HTTPError:
                    self.update(
                        "CleanupFailed",
                        cleanup_verified=False,
                        passed=False,
                        cleanup_error_type="ControlUnavailableBeforeClaimConfirmation",
                    )
            if claimed:
                try:
                    self.restore()
                except Exception as exc:
                    # A failed journal/control write must not prevent an attempt
                    # to restore the exact recorded service and disarm our task.
                    try:
                        self.docker.start(self.state["baseline"], SERVICES[self.options.scenario])
                        if self.state.get("target"):
                            self.docker.db(self.state["baseline"], "clear", **self.state["target"])
                    finally:
                        self.update(
                            "CleanupFailed",
                            cleanup_verified=False,
                            cleanup_error_type=type(exc).__name__,
                            passed=False,
                        )
            else:
                if self.state.get("stage") != "CleanupFailed":
                    self.update("Rejected", passed=False, cleanup_verified=False)
            self.control.close()

    def restore(self):
        trigger = self.state.get("restoration_source") or (
            "signal"
            if self.interrupted
            else "presenter"
            if (self.folder / "restore.request").exists()
            else "error"
            if self.state.get("error_type")
            else "timer"
        )
        self.update(
            "Restoring",
            restore_started_at=datetime.now(UTC).isoformat(),
            restoration_trigger=trigger,
        )
        baseline = self.state["baseline"]
        # Admission is bounded even if the control channel is temporarily absent.
        # Always attempt infrastructure restoration before any control-plane retry.
        for service in (SERVICES[self.options.scenario],):
            self.docker.start(baseline, service)
        self.wait(
            lambda: (
                self.docker.inspect(
                    baseline[SERVICES[self.options.scenario]]["id"], SERVICES[self.options.scenario]
                )["health"]
                in (None, "healthy")
            ),
            65,
        )
        if self.state.get("target"):
            self.docker.db(baseline, "clear", **self.state["target"])

        def record_restoration():
            try:
                self.observed_event("restored")
                return True
            except httpx.HTTPError:
                return False

        self.request_drain()
        self.wait(record_restoration, 30)
        if not self.state.get("session_id"):
            self.wait(lambda: self.release_if_ready(), 15)
            self.update("Failed", cleanup_verified=True, passed=False)
            return
        status = self.control.get()
        if (
            status["session"]
            and status["session"]["id"] == self.state.get("session_id")
            and status["session"]["state"] not in ("Completed", "Failed")
        ):
            self.wait(
                lambda: self.control.get()["session"]["state"] in ("Completed", "Failed"),
                self.options.drain_seconds,
            )
        evidence = self.scope()
        save_private(self.folder / "controller-evidence.json", evidence)
        db = self.inspect_work()
        queue = self.wait(
            lambda: (
                q
                if not (q := self.docker.queue(baseline))["messages_ready"]
                and not q["messages_unacknowledged"]
                and q["consumers"] == 1
                else None
            ),
            30,
        )
        task_ids = {row["id"] for row in db["tasks"]}
        events = self.docker.events(baseline, self.state["started_at"], task_ids)
        save_private(self.folder / "worker-events.json", events)
        verified = sum(len(row.get("verified", [])) for row in evidence["session"]["requests"])
        completed = evidence["session"]["state"] == "Completed"
        durable = any(
            row["api_ready"]
            and row["scoped_unpublished"] > 0
            and (
                row["broker_running"] and not row["publisher_running"]
                if self.options.scenario == "publisher"
                else not row["broker_running"] and row["publisher_running"]
            )
            for row in self.state.get("observations", [])
        )
        target = self.state.get("target", {}).get("task_id")
        worker_after = self.docker.inspect(baseline["worker"]["id"], "worker") if target else None
        proof = worker_recovered(events, target, worker_after) if target else False
        result_valid = (
            len(db["results"]) == len(task_ids) == verified
            and all(row["checksum_valid"] for row in db["results"])
            and not db["armed_tasks"]
        )
        expected_requests = len(evidence["session"]["requests"]) == self.options.requests
        if self.options.scenario != "worker" and self.state.get("stopped_at"):
            first, last = (
                datetime.fromisoformat(self.state[key])
                for key in ("stopped_at", "restore_started_at")
            )
            during_fault = sum(
                first <= datetime.fromisoformat(row["accepted_at"]) <= last
                for row in evidence["session"]["requests"]
                if row.get("accepted_at")
            )
            expected_requests = expected_requests and during_fault == self.options.requests
            self.state["accepted_during_fault"] = during_fault
        checks = {
            "controller_completed": completed,
            "all_artifacts_verified": result_valid,
            "requested_admissions_observed": expected_requests,
            "fault_observed": proof if self.options.scenario == "worker" else durable,
            "no_unfinished_work": db["global_unfinished"] == db["global_unpublished"] == 0,
        }
        if target:
            matching = [row for row in db["results"] if row["task_id"] == target]
            checks["target_has_one_nonempty_result"] = (
                len(matching) == 1 and matching[0]["row_count"] > 0
            )
        self.wait(lambda: self.release_if_ready(), 15)
        self.update(
            "Completed" if all(checks.values()) and not self.state.get("error_type") else "Failed",
            passed=all(checks.values()) and not self.state.get("error_type"),
            checks=checks,
            cleanup_verified=True,
            cleanup_error_type=None,
            final_database=db,
            worker_after=worker_after,
            queue_after=queue,
            verified_tasks=verified,
            finished_at=datetime.now(UTC).isoformat(),
        )

    def request_drain(self):
        status = self.control.get()
        session = status["session"]
        if (
            not session
            or session["id"] != self.state.get("session_id")
            or session["state"] in ("Completed", "Failed")
        ):
            return
        try:
            self.control.change("drain")
        except httpx.HTTPStatusError as exc:
            current = self.control.get()["session"]
            if (
                exc.response.status_code != 409
                or not current
                or current["id"] != session["id"]
                or current["state"] not in ("Completed", "Failed")
            ):
                raise

    def release_if_ready(self):
        try:
            self.control.change("recovery/release")
            return True
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 409:
                raise
            return False


def load(path):
    return Configuration(**json.loads(path.read_text(encoding="utf-8")))


def summary(state):
    """Keep the presenter command readable; complete observations stay in evidence."""
    result = {
        key: state[key]
        for key in (
            "id",
            "project",
            "options",
            "stage",
            "passed",
            "guardian_pid",
            "restore_deadline",
            "restoration_trigger",
            "verified_tasks",
            "accepted_during_fault",
            "cleanup_verified",
            "checks",
            "error_type",
            "cleanup_error_type",
            "reason",
        )
        if key in state
    }
    result["guardian_heartbeat_fresh"] = time.time() - state.get("heartbeat_at", 0) < 15
    if state.get("observations"):
        latest = state["observations"][-1]
        result["latest_observation"] = {
            key: latest[key]
            for key in (
                "at",
                "api_ready",
                "publisher_running",
                "broker_running",
                "scoped_tasks",
                "scoped_unpublished",
                "scoped_oldest_outbox_seconds",
                "global_unfinished",
            )
        }
    return result


def spawn(config_path, folder, recover=False):
    with (folder / "guardian.log").open("ab") as log:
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
                "timesheet_lab.demo.recovery",
                "_guard",
                "--config",
                str(config_path.resolve()),
                "--run-id",
                folder.name,
                *(["--recover-only"] if recover else []),
            ],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            close_fds=True,
            **kwargs,
        )
        return process.pid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["start", "status", "restore", "stop", "recover", "_guard"]
    )
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--run-id", type=UUID)
    parser.add_argument("--scenario", choices=list(PERSONAS))
    parser.add_argument("--requests", type=int, default=8)
    parser.add_argument("--interval-seconds", type=float, default=2)
    parser.add_argument("--hold-seconds", type=float, default=30)
    parser.add_argument("--drain-seconds", type=float, default=300)
    parser.add_argument("--recover-only", action="store_true")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    config = load(args.config)
    if args.action == "start":
        options = Options(
            scenario=args.scenario,
            requests=args.requests,
            interval_seconds=args.interval_seconds,
            hold_seconds=args.hold_seconds,
            drain_seconds=args.drain_seconds,
        )
        folder = config.run_directory / str(uuid4())
        folder.mkdir(parents=True)
        save_private(
            folder / "state.json",
            {
                "id": folder.name,
                "project": config.project,
                "options": options.model_dump(),
                "stage": "Starting",
                "starter_pid": os.getpid(),
                "passed": None,
                "events": [],
            },
        )
        pid = spawn(args.config, folder)
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            state = read_private(folder / "state.json")
            if state["stage"] in (
                "Observing",
                "Restoring",
                "Completed",
                "Failed",
                "Rejected",
                "CleanupFailed",
            ):
                print(
                    json.dumps(
                        {
                            "run_id": folder.name,
                            "guardian_pid": state.get("guardian_pid", pid),
                            "stage": state["stage"],
                            "evidence_directory": str(folder),
                            "restore_deadline": state.get("restore_deadline"),
                        }
                    )
                )
                if state["stage"] in ("Rejected", "CleanupFailed", "Failed"):
                    raise SystemExit(1)
                return
            time.sleep(0.2)
        print(
            json.dumps(
                {
                    "run_id": folder.name,
                    "launcher_pid": pid,
                    "stage": "StartupPending",
                    "evidence_directory": str(folder),
                }
            )
        )
        return
    if not args.run_id:
        parser.error("Supply --run-id")
    folder = config.run_directory / str(args.run_id)
    state = read_private(folder / "state.json")
    if state["project"] != config.project:
        raise ValueError("Recorded run belongs to another project")
    if args.action == "_guard":
        try:
            with ownership(config.run_directory / (config.project + ".lock")):
                guardian = Guardian(config, folder)
                signal.signal(signal.SIGTERM, lambda *_: setattr(guardian, "interrupted", True))
                signal.signal(signal.SIGINT, lambda *_: setattr(guardian, "interrupted", True))
                guardian.run(args.recover_only)
        except AlreadyOwned:
            if not args.recover_only:
                save_private(
                    folder / "state.json",
                    {
                        **state,
                        "stage": "Rejected",
                        "passed": False,
                        "reason": "Another guardian owns this project",
                    },
                )
            raise SystemExit(1) from None
    elif args.action in ("restore", "stop"):
        save_private(folder / "restore.request", {"requested_at": time.time()})
        print(
            json.dumps(
                {
                    "run_id": folder.name,
                    "restoration_requested": True,
                    "completion": "Inspect Status for observed cleanup",
                }
            )
        )
    elif args.action == "recover":
        # The project kernel lock prevents a second guardian from mutating a live run.
        print(
            json.dumps(
                {"run_id": folder.name, "launcher_pid": spawn(args.config, folder, recover=True)}
            )
        )
    else:
        print(json.dumps(state if args.full else summary(state), indent=2))


if __name__ == "__main__":
    main()

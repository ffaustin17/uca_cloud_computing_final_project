"""Independent open-loop admissions and bounded observation of durable accepted work."""

import asyncio
import time
from collections import Counter
from datetime import date
from uuid import UUID, uuid4

import httpx

from .data_cli import entry_identity, validate_csv
from .fixtures import JOBS, VERSION, build_persona, export_choice, fingerprint


class Engine:
    def __init__(self, store, fixtures, api_url, *, poll_interval=1.0):
        if fixtures["version"] != VERSION:
            raise ValueError("Fixture version differs")
        self.store, self.fixtures, self.api_url = store, fixtures, api_url
        self.people = {key: build_persona(key, fixtures["seed"]) for key in JOBS}
        for key, person in self.people.items():
            owner = fixtures["personas"][key]
            if (
                owner["fingerprint"] != fingerprint(person)
                or not owner["user_id"]
                or set(owner["jobs"]) != {job.key for job in person.jobs}
            ):
                raise ValueError("Finish seeding the exact fixture before starting a controller")
        self.clients = {}
        self.inflight, self.observing = {}, {}
        self.next_due, self.poll_due = {}, {}
        self.poll_interval = poll_interval
        self.poll_limit = asyncio.Semaphore(6)
        self.initialized_session = None
        self.observed_revision = None
        self.halt = asyncio.Event()

    async def login(self, key):
        client = self.clients[key]
        owner = self.fixtures["personas"][key]
        client.headers.pop("Authorization", None)
        result = await client.post(
            "/auth/login", json={"username": owner["username"], "password": owner["password"]}
        )
        if result.status_code != 200:
            raise RuntimeError("fixture_authentication_failed")
        client.headers["Authorization"] = "Bearer " + result.json()["access_token"]
        identity = await client.get("/auth/me")
        if (
            identity.status_code != 200
            or identity.json()["id"] != owner["user_id"]
            or identity.json()["timezone"] != self.people[key].timezone
        ):
            raise RuntimeError("fixture_identity_changed")

    async def call(self, key, method, path, **kwargs):
        response = await self.clients[key].request(method, path, **kwargs)
        if response.status_code == 401:
            await self.login(key)  # A clear auth rejection has not accepted an export.
            response = await self.clients[key].request(method, path, **kwargs)
        return response

    async def initialize(self, session_id):
        async def verify(key):
            await self.login(key)
            response = await self.call(key, "GET", "/jobs")
            if response.status_code != 200:
                raise RuntimeError("fixture_jobs_unavailable")
            jobs = {item["id"]: item for item in response.json()}
            owner = self.fixtures["personas"][key]
            person = self.people[key]
            if set(jobs) != set(owner["jobs"].values()):
                raise RuntimeError("fixture_jobs_changed")
            for job in person.jobs:
                identity = owner["jobs"][job.key]
                if (
                    jobs[identity]["name"] != job.name
                    or jobs[identity]["position"] != job.position
                    or jobs[identity]["archived"]
                ):
                    raise RuntimeError("fixture_job_changed")
                result = await self.call(key, "GET", f"/jobs/{identity}/time-entries")
                if result.status_code != 200:
                    raise RuntimeError("fixture_entries_unavailable")
                actual = Counter(entry_identity(item) for item in result.json())
                expected = Counter(
                    (item.start, item.end, item.notes)
                    for item in person.entries
                    if item.job_key == job.key
                )
                if actual != expected:
                    raise RuntimeError("fixture_history_changed")

        await asyncio.gather(*(verify(key) for key in JOBS))
        self.initialized_session = session_id

        def record(data):
            data["session"]["fixture"] = {
                "version": VERSION,
                "seed": self.fixtures["seed"],
                "fingerprints": {key: fingerprint(person) for key, person in self.people.items()},
            }
            self.store.event(data, "fixture_verified", session_id=session_id)

        self.store.edit(record)

    def failure(self, reason):
        def update(data):
            session = data["session"]
            session.update(state="Failed", desired="pause", reason=reason)
            self.store.event(data, "session_failed", reason=reason)

        self.store.edit(update)

    def reserve(self, key, planned):
        def update(data):
            session = data["session"]
            if session["desired"] != "run":
                return None
            pending = sum(
                item.get("total", item["expected_tasks"]) for item in self.store.pending(session)
            )
            choice = export_choice(
                self.people[key],
                session["next_sequence"][key],
                session["traffic"]["separate_requests"],
            )
            count = len(choice["job_keys"]) if choice["output_mode"] == "separate" else 1
            if (
                len(session["requests"]) >= session["limits"]["max_requests"]
                or pending + count > session["limits"]["max_outstanding_tasks"]
            ):
                self.store.begin_drain(data, "admission_limit")
                return None
            item = {
                "submission_id": str(uuid4()),
                "persona": key,
                "choice": choice,
                "state": "sending",
                "planned_at": planned,
                "submitted_at": self.store.clock(),
                "traffic_revision": session["traffic_revision"],
                "expected_tasks": count,
                "completed": 0,
                "verified": [],
            }
            session["requests"].append(item)
            session["next_sequence"][key] += 1
            self.store.event(
                data,
                "request_offered",
                persona=key,
                submission_id=item["submission_id"],
                planned_at=planned,
            )
            if len(session["requests"]) == session["limits"]["max_requests"]:
                self.store.begin_drain(data, "request_limit")
            return item

        return self.store.edit(update)

    def change_request(self, submission_id, **fields):
        def update(data):
            item = next(
                item
                for item in data["session"]["requests"]
                if item["submission_id"] == submission_id
            )
            item.update(fields)

        self.store.edit(update)

    async def submit(self, item):
        key, choice = item["persona"], item["choice"]
        payload = {
            "job_ids": [self.fixtures["personas"][key]["jobs"][job] for job in choice["job_keys"]],
            **{field: choice[field] for field in ("start_date", "end_date", "output_mode")},
        }
        try:
            result = await self.call(key, "POST", "/exports", json=payload)
            if 400 <= result.status_code < 500 and result.status_code != 408:
                self.change_request(
                    item["submission_id"], state="rejected", error=f"HTTP_{result.status_code}"
                )
                self.failure("admission_rejected")
                return
            if result.status_code != 202:
                raise RuntimeError("ambiguous_admission_response")
            body = result.json()
            identity = str(UUID(body["id"]))
            self.change_request(
                item["submission_id"],
                state="accepted",
                request_id=identity,
                total=body["total"],
                accepted_at=body["created_at"],
            )
            if body["total"] != item["expected_tasks"]:
                self.failure("request_task_mapping_changed")
        except asyncio.CancelledError:
            self.change_request(
                item["submission_id"],
                state="uncertain",
                error="controller_interrupted_during_admission",
            )
            raise
        except Exception as exc:
            self.change_request(item["submission_id"], state="uncertain", error=type(exc).__name__)
            self.failure("uncertain_admission_no_retry")

    async def observe(self, item):
        key, choice = item["persona"], item["choice"]
        async with self.poll_limit:
            try:
                response = await self.call(key, "GET", f"/exports/{item['request_id']}")
                if response.status_code != 200:
                    raise RuntimeError("export_observation_unavailable")
                result = response.json()
                if result["status"] == "failed":
                    self.change_request(
                        item["submission_id"], state="failed", completed=result["completed"]
                    )
                    self.failure("accepted_export_failed")
                    return
                if result["completed"] != item["completed"]:
                    self.change_request(item["submission_id"], completed=result["completed"])
                if result["status"] != "completed":
                    return
                if len(result["tasks"]) != item["expected_tasks"]:
                    raise AssertionError("unexpected_task_count")
                reverse = {
                    value: name for name, value in self.fixtures["personas"][key]["jobs"].items()
                }
                checked = []
                for task in result["tasks"]:
                    keys = (
                        choice["job_keys"]
                        if choice["output_mode"] == "consolidated"
                        else [reverse[task["job_id"]]]
                    )
                    content = await self.call(
                        key, "GET", f"/exports/{item['request_id']}/files/{task['id']}"
                    )
                    if content.status_code != 200:
                        raise RuntimeError("download_unavailable")
                    verification = validate_csv(
                        content.content,
                        self.people[key],
                        keys,
                        date.fromisoformat(choice["start_date"]),
                        date.fromisoformat(choice["end_date"]),
                    )
                    if (
                        task["checksum"] != verification["sha256"]
                        or content.headers.get("X-Content-SHA256") != verification["sha256"]
                        or task["row_count"] != verification["rows"]
                    ):
                        raise AssertionError("artifact_metadata_mismatch")
                    checked.append(
                        {
                            "task_id": task["id"],
                            "completed_at": task["completed_at"],
                            **verification,
                        }
                    )
                self.change_request(
                    item["submission_id"],
                    state="completed",
                    completed=len(checked),
                    verified=checked,
                    verified_at=self.store.clock(),
                )
            except asyncio.CancelledError:
                raise
            except AssertionError:
                self.change_request(
                    item["submission_id"], state="failed", error="artifact_verification_failed"
                )
                self.failure("artifact_verification_failed")
            except Exception as exc:
                error_type = type(exc).__name__

                def missed(data):
                    data["session"]["observation_errors"] += 1
                    data["session"]["last_observation_error"] = error_type

                self.store.edit(missed)

    async def run(self):
        self.clients = {
            key: httpx.AsyncClient(
                base_url=self.api_url, timeout=10, limits=httpx.Limits(max_connections=4)
            )
            for key in JOBS
        }
        try:
            while not self.halt.is_set():
                # Unexpected actor/journal errors stop admission instead of silently
                # dropping a failed task and continuing an unrecorded workload.
                for task in [*self.inflight.values(), *self.observing.values()]:
                    if task.done() and not task.cancelled() and task.exception():
                        raise RuntimeError(
                            "Traffic actor failed; inspect durable journal"
                        ) from task.exception()
                self.inflight = {
                    key: task for key, task in self.inflight.items() if not task.done()
                }
                self.observing = {
                    key: task for key, task in self.observing.items() if not task.done()
                }
                session = self.store.snapshot()["session"]
                if not session or session["state"] == "Completed":
                    await asyncio.sleep(0.1)
                    continue
                if self.initialized_session != session["id"]:
                    try:
                        await self.initialize(session["id"])
                    except Exception as exc:
                        self.initialized_session = session["id"]
                        self.failure(type(exc).__name__)
                    session = self.store.snapshot()["session"]
                now = time.monotonic()
                # Pair clocks before journal writes: fsync/command application
                # latency belongs to actual submission, never the planned time.
                wall_now = self.store.clock()
                if session["desired"] == "run" and self.store.clock() >= session["deadline"]:
                    self.store.edit(lambda data: self.store.begin_drain(data, "session_deadline"))
                    continue
                if self.observed_revision != session["traffic_revision"]:
                    interval = session["traffic"]["interval_seconds"]
                    active = session["traffic"]["active_personas"]
                    self.next_due = {
                        key: now + index * interval / len(active)
                        for index, key in enumerate(active)
                    }
                    self.observed_revision = session["traffic_revision"]
                target_state = {"run": "Running", "pause": "Paused", "drain": "Draining"}[
                    session["desired"]
                ]
                if not self.inflight and (
                    session["applied_revision"] != session["traffic_revision"]
                    or session["state"] not in (target_state, "Failed")
                ):

                    def applied(data):
                        current = data["session"]
                        if current["applied_revision"] != current["traffic_revision"]:
                            current["applied_revision"] = current["traffic_revision"]
                            self.store.event(
                                data,
                                "traffic_applied",
                                revision=current["traffic_revision"],
                                traffic=current["traffic"],
                                desired=current["desired"],
                            )
                        if current["state"] != "Failed":
                            current["state"] = {
                                "run": "Running",
                                "pause": "Paused",
                                "drain": "Draining",
                            }[current["desired"]]

                    self.store.edit(applied)
                if session["desired"] == "run" and session["state"] != "Failed":
                    interval = session["traffic"]["interval_seconds"]
                    for key in session["traffic"]["active_personas"]:
                        due = self.next_due[key]
                        if now >= due:
                            missed = int((now - due) // interval) + (key in self.inflight)
                            if missed:
                                self.store.edit(
                                    lambda data, count=missed: data["session"].update(
                                        missed_arrivals=data["session"]["missed_arrivals"] + count
                                    )
                                )
                            if key not in self.inflight:
                                item = self.reserve(key, wall_now + due - now)
                                if item:
                                    self.inflight[key] = asyncio.create_task(self.submit(item))
                            self.next_due[key] = due + (int((now - due) // interval) + 1) * interval
                for item in session["requests"]:
                    identity = item["submission_id"]
                    if (
                        item["state"] == "accepted"
                        and identity not in self.observing
                        and now >= self.poll_due.get(identity, 0)
                        and len(self.observing) < 6
                    ):
                        self.observing[identity] = asyncio.create_task(self.observe(item))
                        self.poll_due[identity] = now + self.poll_interval
                latest = self.store.snapshot()
                current = latest["session"]
                if current["desired"] == "drain":
                    pub = latest["publisher_observation"]
                    clean = (
                        pub
                        and pub["using_defaults"]
                        and pub["applied_revision"] == latest["publisher"]["revision"]
                        and self.store.clock() - pub["received_at"] <= 5
                        and abs(self.store.clock() - pub["metrics_at"]) <= 5
                        and pub["db_ready"]
                        and pub["broker"] == "available"
                        and abs(self.store.clock() - pub["broker_checked_at"]) <= 5
                        and pub["outbox_pending"] == 0
                        and pub["unfinished_tasks"] == 0
                    )
                    if (
                        not self.store.pending(current)
                        and not self.inflight
                        and not self.observing
                        and clean
                        and not latest["fault_active"]
                    ):

                        def finished(data):
                            data["session"].update(
                                state="Completed", finished_at=self.store.clock()
                            )
                            self.store.event(data, "session_completed", session_id=current["id"])

                        self.store.edit(finished)
                    elif self.store.clock() > current["drain_deadline"]:
                        self.failure("drain_timeout_work_retained")
                await asyncio.sleep(0.1)
        except Exception:
            self.failure("controller_actor_error")
            raise
        finally:
            tasks = [*self.inflight.values(), *self.observing.values()]
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            for client in self.clients.values():
                await client.aclose()

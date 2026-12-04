"""One-writer durable desired state, admission journal and revision acknowledgements.

The kernel releases the ownership lock after a crash. Every accepted control or
submission reservation is fsynced before acknowledgement/network submission.
Secrets never enter this store. Observation writes do not advance config revisions.
"""

import copy
import hashlib
import json
import os
import threading
import time
from pathlib import Path
from uuid import uuid4

from .control_models import PROFILES
from .data_cli import save_private


class ControlError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


class Store:
    def __init__(self, path: Path, clock=time.time):
        self.path, self.clock, self.mutex = path, clock, threading.RLock()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_file = open(path.with_suffix(".lock"), "a+b")
        try:
            if os.name == "nt":
                import msvcrt

                if self.lock_file.tell() == 0:
                    self.lock_file.write(b"0")
                    self.lock_file.flush()
                self.lock_file.seek(0)
                msvcrt.locking(self.lock_file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lock_file.close()
            raise RuntimeError("Another controller owns this state file") from None
        try:
            self.data = (
                json.loads(path.read_text(encoding="utf-8"))
                if path.exists()
                else {
                    "version": 1,
                    "controller_id": str(uuid4()),
                    "revision": 0,
                    "session": None,
                    "publisher": {"revision": 0, "values": None, "expires_at": 0},
                    "publisher_observation": None,
                    "commands": {},
                    "events": [],
                    "event_sequence": 0,
                    "fault_active": False,
                }
            )
            if self.data["version"] != 1:
                raise ValueError("Unsupported controller state version")
            self.edit(self._recover)
        except Exception:
            self.close()
            raise

    def close(self):
        self.lock_file.close()

    def snapshot(self):
        with self.mutex:
            return copy.deepcopy(self.data)

    def edit(self, operation):
        with self.mutex:
            updated = copy.deepcopy(self.data)
            result = operation(updated)
            save_private(self.path, updated)
            self.data = updated
            return result

    def event(self, data, kind, **fields):
        data["event_sequence"] += 1
        data["events"].append(
            {"sequence": data["event_sequence"], "at": self.clock(), "kind": kind, **fields}
        )
        data["events"] = data["events"][-1000:]

    def _recover(self, data):
        data.setdefault("operation", None)
        data.setdefault("view", None)
        data["telemetry"] = None
        data.setdefault("telemetry_event_ids", [])
        data["publisher_observation"] = None  # A pre-crash heartbeat cannot establish freshness.
        session = data["session"]
        if session and session["state"] != "Completed":
            was_failed = session["state"] == "Failed"
            data["revision"] += 1
            for item in session["requests"]:
                if item["state"] == "sending":
                    item["state"] = "uncertain"
            session.update(
                desired="pause",
                state="Paused",
                traffic_revision=data["revision"],
                applied_revision=0,
                reason="controller_restarted",
            )
            if was_failed or any(item["state"] == "uncertain" for item in session["requests"]):
                session["state"] = "Failed"
            self.event(data, "controller_restarted", session_id=session["id"])

    @staticmethod
    def pending(session):
        return [
            item
            for item in session["requests"]
            if item["state"] not in ("completed", "rejected", "failed")
        ]

    def publisher_payload(self, snapshot=None):
        snapshot = self.snapshot() if snapshot is None else snapshot
        data = snapshot["publisher"]
        return {
            **data,
            "controller_id": snapshot["controller_id"],
            "active": bool(data["values"] and data["expires_at"] > self.clock()),
        }

    def command(self, kind, body):
        payload = copy.deepcopy(body)
        command_id = str(payload["command_id"])
        digest = hashlib.sha256(
            json.dumps({"kind": kind, **payload}, sort_keys=True).encode()
        ).hexdigest()

        def apply(data):
            old = data["commands"].get(command_id)
            if old:
                if old["digest"] != digest:
                    raise ControlError(409, "Command ID was used with different input")
                return old["ack"]
            if payload["expected_revision"] != data["revision"]:
                raise ControlError(
                    409, "Configuration revision changed; read status before retrying"
                )
            revision = data["revision"] + 1
            actor = "traffic"
            owner = data.get("operation")
            if owner and payload.get("operation_id") != owner["id"]:
                raise ControlError(409, "A recovery operation owns the lab")
            if not owner and payload.get("operation_id") and kind != "recovery_claim":
                raise ControlError(409, "Recovery operation is no longer the lab owner")
            if kind == "window":
                previous = data["session"]
                if (
                    owner
                    or not self.idle(data)
                    or (
                        previous
                        and (
                            previous["state"] not in ("Completed", "Failed")
                            or self.pending(previous)
                        )
                    )
                ):
                    raise ControlError(
                        409, "Finish active work before starting a UI observation window"
                    )
                actor = "operator"
                data["view"] = {
                    "id": str(uuid4()),
                    "kind": "ui",
                    "started_at": self.clock(),
                    "deadline": self.clock() + payload["duration_seconds"],
                }
                data["telemetry"] = None
                data["telemetry_event_ids"] = []
                self.event(data, "window_started", view_id=data["view"]["id"])
            elif kind == "recovery_claim":
                previous = data["session"]
                if owner or (
                    previous
                    and (previous["state"] not in ("Completed", "Failed") or self.pending(previous))
                ):
                    raise ControlError(
                        409, "The lab already has an active owner or unresolved work"
                    )
                if not self.idle(data) or not data["publisher_observation"]["using_defaults"]:
                    raise ControlError(
                        409, "Recovery requires a healthy idle baseline and publisher defaults"
                    )
                actor = "operator"
                data["operation"] = {
                    "id": payload["operation_id"],
                    "scenario": payload["scenario"],
                    "claimed_at": self.clock(),
                }
            elif kind == "recovery_release":
                session = data["session"]
                if (
                    not owner
                    or not self.idle(data)
                    or (
                        session
                        and (
                            session["state"] not in ("Completed", "Failed") or self.pending(session)
                        )
                    )
                ):
                    raise ControlError(
                        409, "Restore services and resolve accepted work before release"
                    )
                if not data["publisher_observation"]["using_defaults"]:
                    raise ControlError(409, "Restore publisher defaults before release")
                actor = "operator"
                data["operation"] = None
            elif kind == "start":
                previous = data["session"]
                if previous and (
                    previous["state"] not in ("Completed", "Failed") or self.pending(previous)
                ):
                    raise ControlError(409, "Existing session still owns or has unresolved work")
                if not self.idle(data):
                    raise ControlError(
                        409, "Require a fresh healthy idle publisher/database baseline"
                    )
                if previous:
                    runs = self.path.parent / "runs"
                    runs.mkdir(exist_ok=True)
                    save_private(
                        runs / (previous["id"] + ".json"),
                        {"session": previous, "events": data["events"]},
                    )
                traffic = {
                    "profile": payload["profile"],
                    "interval_seconds": PROFILES[payload["profile"]],
                    "active_personas": payload["active_personas"],
                    "separate_requests": payload["separate_requests"],
                }
                if payload["interval_seconds"] is not None:
                    traffic.update(profile="custom", interval_seconds=payload["interval_seconds"])
                data["session"] = {
                    "id": str(uuid4()),
                    "state": "Starting",
                    "desired": "pause" if payload.get("paused") else "run",
                    "operation_id": payload.get("operation_id"),
                    "started_at": self.clock(),
                    "deadline": self.clock() + payload["duration_seconds"],
                    "traffic": traffic,
                    "traffic_revision": revision,
                    "applied_revision": 0,
                    "reason": None,
                    "limits": {
                        key: payload[key]
                        for key in (
                            "max_requests",
                            "max_outstanding_tasks",
                            "drain_timeout_seconds",
                        )
                    },
                    "requests": [],
                    "next_sequence": {
                        key: payload["initial_sequence"]
                        if payload.get("initial_sequence") is not None
                        else offset
                        for key, offset in (("alice", 0), ("bob", 2), ("charlie", 4))
                    },
                    "missed_arrivals": 0,
                    "observation_errors": 0,
                    "drain_deadline": None,
                }
                data["view"] = {
                    "id": data["session"]["id"],
                    "kind": "bots",
                    "started_at": self.clock(),
                    "deadline": data["session"]["deadline"],
                }
                data["telemetry"] = None
                data["telemetry_event_ids"] = []
            elif kind == "publisher":
                actor = "publisher"
                pub = data["publisher"]
                observation = data["publisher_observation"] or {}
                values = (
                    pub["values"]
                    if pub["expires_at"] > self.clock()
                    else {
                        key: observation.get(key, default)
                        for key, default in (
                            ("interval_seconds", 1.0),
                            ("batch_size", 100),
                            ("paused", False),
                        )
                    }
                )
                if payload["reset"]:
                    values, expiry = None, 0
                else:
                    values = {
                        **values,
                        **{
                            key: payload[key]
                            for key in ("interval_seconds", "batch_size", "paused")
                            if payload[key] is not None
                        },
                    }
                    expiry = self.clock() + payload["lease_seconds"]
                data["publisher"] = {"revision": revision, "values": values, "expires_at": expiry}
            elif kind == "operator_event":
                actor = "operator"
                data["fault_active"] = payload["observed_state"] != "restored"
                self.event(
                    data,
                    "operator_observation",
                    resource=payload["resource"],
                    observed_state=payload["observed_state"],
                )
            else:
                session = data["session"]
                if not session or session["state"] in ("Completed", "Failed"):
                    raise ControlError(409, "No controllable active session")
                if any(item["state"] == "uncertain" for item in session["requests"]):
                    raise ControlError(409, "Uncertain admissions require operator investigation")
                if kind == "traffic":
                    if session["desired"] == "drain":
                        raise ControlError(409, "A draining session cannot admit more work")
                    for field in ("active_personas", "separate_requests"):
                        if payload[field] is not None:
                            session["traffic"][field] = payload[field]
                    if payload["profile"] is not None:
                        session["traffic"].update(
                            profile=payload["profile"],
                            interval_seconds=PROFILES[payload["profile"]],
                        )
                    if payload["interval_seconds"] is not None:
                        session["traffic"].update(
                            profile="custom", interval_seconds=payload["interval_seconds"]
                        )
                    if payload["paused"] is not None:
                        session["desired"] = "pause" if payload["paused"] else "run"
                elif kind in ("drain", "stop"):
                    self.begin_drain(data, "operator_requested", revision)
                else:
                    raise ControlError(400, "Unknown control operation")
                session["traffic_revision"] = revision
            data["revision"] = revision
            self.event(data, "control_requested", operation=kind, revision=revision)
            ack = {
                "command_id": command_id,
                "desired_revision": revision,
                "actor": actor,
                "accepted_at": self.clock(),
            }
            data["commands"][command_id] = {"digest": digest, "ack": ack}
            while len(data["commands"]) > 256:
                data["commands"].pop(next(iter(data["commands"])))
            return ack

        return self.edit(apply)

    def idle(self, data):
        """Fresh independent database/broker observations establish the start/release boundary."""
        observation = data["publisher_observation"]
        return bool(
            not data["fault_active"]
            and observation
            and abs(self.clock() - observation["received_at"]) <= 5
            and abs(self.clock() - observation["metrics_at"]) <= 5
            and abs(self.clock() - observation["broker_checked_at"]) <= 5
            and observation["db_ready"]
            and observation["broker"] == "available"
            and not observation["paused"]
            and observation["outbox_pending"] == 0
            and observation["unfinished_tasks"] == 0
        )

    def begin_drain(self, data, reason, revision=None):
        session = data["session"]
        session.update(desired="drain", reason=reason)
        session["drain_deadline"] = (
            session["drain_deadline"] or self.clock() + session["limits"]["drain_timeout_seconds"]
        )
        if revision is None:
            data["revision"] += 1
            revision = data["revision"]
            session["traffic_revision"] = revision
        data["publisher"] = {"revision": revision, "values": None, "expires_at": 0}
        self.event(data, "drain_requested", reason=reason, revision=revision)

    def observe_publisher(self, body):
        def update(data):
            if (
                body["controller_id"] != data["controller_id"]
                or body["applied_revision"] > data["revision"]
            ):
                raise ControlError(
                    409, "Publisher observation belongs to another controller/revision"
                )
            previous = data["publisher_observation"]
            data["publisher_observation"] = {**body, "received_at": self.clock()}
            if not previous or any(
                previous.get(key) != body[key]
                for key in ("applied_revision", "using_defaults", "paused")
            ):
                self.event(
                    data,
                    "publisher_applied",
                    revision=body["applied_revision"],
                    using_defaults=body["using_defaults"],
                    paused=body["paused"],
                    interval_seconds=body["interval_seconds"],
                    batch_size=body["batch_size"],
                )
            if (
                body.get("last_cycle_sent", 0)
                and body.get("cycle_at", 0)
                and (
                    not previous
                    or (body.get("publisher_id"), body.get("cycle_sequence"))
                    != (previous.get("publisher_id"), previous.get("cycle_sequence"))
                )
            ):
                self.event(
                    data, "publication_cycle", at=body["cycle_at"], sent=body["last_cycle_sent"]
                )

        self.edit(update)

    def observe_telemetry(self, body):
        def update(data):
            if not data.get("view") or body["view_id"] != data["view"]["id"]:
                raise ControlError(409, "Observation belongs to another presentation view")
            if abs(self.clock() - body["observed_at"]) > 10:
                raise ControlError(409, "Observation is stale or clocks disagree")
            previous = data.get("telemetry")
            if (
                previous
                and previous["observer_id"] == body["observer_id"]
                and body["sequence"] <= previous["sequence"]
            ):
                return
            if previous and body["observed_at"] < previous["observed_at"]:
                raise ControlError(409, "Observation would replace newer evidence")
            data["telemetry"] = {**body, "received_at": self.clock()}
            seen = set(data["telemetry_event_ids"])
            for item in body["events"]:
                if item["event_id"] not in seen:
                    self.event(data, item["kind"], at=item["at"], view_id=body["view_id"])
                    data["telemetry_event_ids"].append(item["event_id"])
                    seen.add(item["event_id"])
            data["telemetry_event_ids"] = data["telemetry_event_ids"][-8192:]

        self.edit(update)

    def command_status(self, command_id):
        data = self.snapshot()
        if command_id not in data["commands"]:
            raise ControlError(404, "Command is not in the retained acknowledgement window")
        ack = data["commands"][command_id]["ack"]
        revision = ack["desired_revision"]
        state = "pending"
        if ack["actor"] == "publisher":
            desired, observed = data["publisher"], data["publisher_observation"]
            if desired["revision"] > revision:
                state = "superseded"
            elif desired["values"] and desired["expires_at"] <= self.clock():
                state = "expired"
            elif (
                observed
                and self.clock() - observed["received_at"] <= 5
                and observed["applied_revision"] == revision
            ):
                expected = desired["values"]
                if (
                    expected is None
                    and observed["using_defaults"]
                    or expected is not None
                    and not observed["using_defaults"]
                    and all(observed[key] == value for key, value in expected.items())
                ):
                    state = "applied"
        elif ack["actor"] == "operator":
            state = "observed"
        elif data["session"]:
            session = data["session"]
            if session["traffic_revision"] > revision:
                state = "superseded"
            elif session["applied_revision"] == revision:
                state = "applied"
        return {**ack, "application_state": state}

    def status(self):
        data = self.snapshot()
        session = data["session"]
        summary = None
        if session:
            requests = session["requests"]
            summary = {
                key: session[key]
                for key in (
                    "id",
                    "state",
                    "desired",
                    "traffic",
                    "traffic_revision",
                    "applied_revision",
                    "reason",
                    "limits",
                    "deadline",
                    "missed_arrivals",
                    "observation_errors",
                )
            }
            summary["counts"] = {
                "offered_requests": len(requests),
                "accepted_requests": sum(bool(item.get("request_id")) for item in requests),
                "accepted_tasks": sum(item.get("total", 0) for item in requests),
                "completed_tasks": sum(item.get("completed", 0) for item in requests),
                "verified_tasks": sum(len(item.get("verified", [])) for item in requests),
                "unresolved_requests": len(self.pending(session)),
                "uncertain_requests": sum(item["state"] == "uncertain" for item in requests),
            }
        return {
            "controller_id": data["controller_id"],
            "revision": data["revision"],
            "session": summary,
            "publisher": self.publisher_payload(data),
            "publisher_observation": data["publisher_observation"],
            "fault_active": data["fault_active"],
            "operation": data.get("operation"),
            "view": data.get("view"),
        }

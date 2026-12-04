"""Control-plane invariants independent of the application database and broker."""

import asyncio
import time
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from timesheet_lab.demo.control_models import PublisherChange, PublisherObservation, Start, Traffic
from timesheet_lab.demo.control_state import ControlError, Store
from timesheet_lab.demo.controller import create_app
from timesheet_lab.demo.engine import Engine
from timesheet_lab.demo.fixtures import JOBS, VERSION, build_persona, fingerprint
from timesheet_lab.publisher.runtime import Runtime


def command(store, model, **fields):
    return model(
        command_id=uuid4(), expected_revision=store.snapshot()["revision"], **fields
    ).model_dump(mode="json")


def healthy(store, **changes):
    payload = dict(
        controller_id=store.snapshot()["controller_id"],
        applied_revision=0,
        using_defaults=True,
        interval_seconds=1,
        batch_size=100,
        paused=False,
        state="waiting",
        last_cycle_sent=0,
        db_ready=True,
        metrics_at=store.clock(),
        outbox_pending=0,
        unfinished_tasks=0,
        broker="available",
        broker_checked_at=store.clock(),
    )
    payload.update(changes)
    store.observe_publisher(PublisherObservation(**payload).model_dump(mode="json"))


def fixtures():
    return {
        "version": VERSION,
        "seed": 6397,
        "personas": {
            key: {
                "username": key,
                "password": "private",
                "user_id": str(uuid4()),
                "jobs": {job.key: str(uuid4()) for job in build_persona(key).jobs},
                "fingerprint": fingerprint(build_persona(key)),
            }
            for key in JOBS
        },
    }


def test_revision_replay_and_exclusive_owner(tmp_path):
    store = Store(tmp_path / "state.json")
    try:
        with pytest.raises(RuntimeError, match="Another controller"):
            Store(store.path)
        healthy(store)
        body = command(store, Start)
        ack = store.command("start", body)
        assert store.command("start", body) == ack
        with pytest.raises(ControlError) as mismatch:
            store.command("start", {**body, "max_requests": 2})
        assert mismatch.value.status == 409
        with pytest.raises(ControlError):
            store.command("start", command(store, Start))
        with pytest.raises(ControlError):
            store.command(
                "traffic", {**command(store, Traffic, profile="burst"), "expected_revision": 0}
            )
        assert store.snapshot()["revision"] == 1
        assert store.command_status(body["command_id"])["application_state"] == "pending"
    finally:
        store.close()


@pytest.mark.parametrize(
    "changes",
    [
        {"outbox_pending": 1},
        {"unfinished_tasks": 1},
        {"db_ready": False},
        {"metrics_at": 0},
        {"metrics_at": 9999999999},
        {"broker": "unknown"},
        {"broker_checked_at": 0},
        {"paused": True},
    ],
)
def test_start_requires_real_idle_fresh_baseline(tmp_path, changes):
    store = Store(tmp_path / "state.json")
    try:
        healthy(store, **changes)
        with pytest.raises(ControlError):
            store.command("start", command(store, Start))
    finally:
        store.close()


def test_publisher_ack_is_observed_not_assumed_and_expires(tmp_path):
    now = [100.0]
    store = Store(tmp_path / "state.json", clock=lambda: now[0])
    try:
        body = command(store, PublisherChange, paused=True, lease_seconds=5)
        ack = store.command("publisher", body)
        assert store.command_status(body["command_id"])["application_state"] == "pending"
        healthy(store, applied_revision=ack["desired_revision"], using_defaults=False, paused=True)
        assert store.command_status(body["command_id"])["application_state"] == "applied"
        now[0] = 106
        assert not store.publisher_payload()["active"]
        assert store.command_status(body["command_id"])["application_state"] == "expired"
        with pytest.raises(ControlError):
            healthy(store, controller_id=str(uuid4()))
    finally:
        store.close()


def test_restart_preserves_accepted_and_marks_ambiguous_without_replay(tmp_path):
    path = tmp_path / "state.json"
    store = Store(path)
    healthy(store)
    store.command("start", command(store, Start))
    engine = Engine(store, fixtures(), "http://example.test")
    first, second = engine.reserve("alice", 1), engine.reserve("bob", 2)
    engine.change_request(
        first["submission_id"],
        state="accepted",
        request_id=str(uuid4()),
        total=first["expected_tasks"],
    )
    store.close()
    reopened = Store(path)
    try:
        current = reopened.snapshot()["session"]
        assert current["desired"] == "pause" and current["state"] == "Failed"
        assert current["requests"][0]["state"] == "accepted"
        assert current["requests"][1]["state"] == "uncertain"
        assert current["requests"][1]["submission_id"] == second["submission_id"]
        assert reopened.snapshot()["publisher_observation"] is None
    finally:
        reopened.close()


def test_api_scopes_reject_application_jwt_and_invalid_changes(tmp_path):
    store = Store(tmp_path / "state.json")
    operator, publisher = "o" * 40, "p" * 40
    with TestClient(create_app(store, operator, publisher)) as client:
        for credential in ("application.jwt.token", publisher):
            assert (
                client.get(
                    "/v1/status", headers={"Authorization": "Bearer " + credential}
                ).status_code
                == 401
            )
        assert (
            client.get("/v1/publisher", headers={"Authorization": "Bearer " + operator}).status_code
            == 401
        )
        assert (
            client.post(
                "/v1/start", headers={"Authorization": "Bearer " + publisher}, json={}
            ).status_code
            == 401
        )
        assert (
            client.get(
                "/v1/publisher", headers={"Authorization": "Bearer " + publisher}
            ).status_code
            == 200
        )
        assert (
            client.post(
                "/v1/publisher",
                headers={"Authorization": "Bearer " + operator},
                json={"command_id": str(uuid4()), "expected_revision": 0, "batch_size": 0},
            ).status_code
            == 422
        )
        assert store.snapshot()["revision"] == 0
        assert "private" not in client.get("/metrics").text


def test_cached_publisher_pause_expires_when_controller_unavailable(tmp_path):
    now = [100.0]
    runtime = Runtime(clock=lambda: now[0])
    identity = str(uuid4())
    payload = {
        "controller_id": identity,
        "revision": 3,
        "values": {"interval_seconds": 20, "batch_size": 2, "paused": True},
        "expires_at": 105,
    }
    runtime.client = httpx.Client(
        base_url="http://control.test",
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload)),
    )
    runtime.fetch()
    assert runtime.adopt()["paused"]
    payload["revision"] = 2
    runtime.fetch()
    assert runtime.effective()["revision"] == 3
    runtime.client.close()
    runtime.client = httpx.Client(
        base_url="http://control.test",
        transport=httpx.MockTransport(lambda request: httpx.Response(503)),
    )
    runtime.fetch()
    assert not runtime.available and runtime.effective()["paused"]
    now[0] = 106
    assert runtime.changed()
    assert runtime.adopt() == {"revision": 3, "using_defaults": True, **runtime.defaults}
    runtime.close()


def test_publisher_rejects_invalid_expiry_and_accepts_new_controller_generation():
    runtime = Runtime(clock=lambda: 100)
    payload = {
        "controller_id": str(uuid4()),
        "revision": 3,
        "values": {"interval_seconds": 20, "batch_size": 2, "paused": True},
        "expires_at": 105,
    }
    runtime.client = httpx.Client(
        base_url="http://control.test",
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload)),
    )
    try:
        runtime.fetch()
        assert runtime.adopt()["paused"]
        payload["expires_at"] = "forever"
        runtime.fetch()
        assert not runtime.available and runtime.effective()["paused"]
        payload.update(controller_id=str(uuid4()), revision=0, values=None, expires_at=0)
        runtime.fetch()
        assert runtime.adopt()["using_defaults"]
        assert runtime.effective()["revision"] == 0
    finally:
        runtime.close()


def test_ambiguous_submission_is_never_retried(tmp_path):
    store = Store(tmp_path / "state.json")
    try:
        healthy(store)
        store.command("start", command(store, Start))
        engine = Engine(store, fixtures(), "http://example.test")
        item = engine.reserve("alice", 1)
        attempts = []

        async def timeout(*args, **kwargs):
            attempts.append(1)
            raise httpx.ReadTimeout("lost response")

        engine.call = timeout
        asyncio.run(engine.submit(item))
        assert len(attempts) == 1
        session = store.snapshot()["session"]
        assert session["requests"][0]["state"] == "uncertain"
        assert session["state"] == "Failed" and session["desired"] == "pause"
    finally:
        store.close()


def test_admission_limit_drains_without_cancelling_reserved_work(tmp_path):
    store = Store(tmp_path / "state.json")
    try:
        healthy(store)
        store.command("start", command(store, Start, max_requests=2))
        engine = Engine(store, fixtures(), "http://example.test")
        assert engine.reserve("alice", 1)
        assert engine.reserve("bob", 2)
        assert engine.reserve("charlie", 3) is None
        state = store.snapshot()
        assert len(state["session"]["requests"]) == 2
        assert state["session"]["desired"] == "drain"
        assert state["publisher"]["values"] is None
    finally:
        store.close()


def test_unexpected_child_error_stops_traffic_and_retains_failure(tmp_path):
    store = Store(tmp_path / "state.json")
    try:
        healthy(store)
        store.command("start", command(store, Start))
        engine = Engine(store, fixtures(), "http://example.test")

        async def run_failed_child():
            async def broken_journal():
                raise OSError("injected journal failure")

            engine.inflight["alice"] = asyncio.create_task(broken_journal())
            await asyncio.sleep(0)
            with pytest.raises(RuntimeError, match="Traffic actor failed"):
                await engine.run()

        asyncio.run(run_failed_child())
        state = store.snapshot()["session"]
        assert state["state"] == "Failed" and state["desired"] == "pause"
        assert state["reason"] == "controller_actor_error"
    finally:
        store.close()


def test_planned_arrival_excludes_slow_control_journal_application(tmp_path, monkeypatch):
    store = Store(tmp_path / "state.json", clock=lambda: time.monotonic() + 1000)
    try:
        healthy(store)
        store.command("start", command(store, Start))
        engine = Engine(store, fixtures(), "http://example.test")
        engine.initialized_session = store.snapshot()["session"]["id"]
        original = store.edit
        edits = []

        def delayed(update):
            if not edits:
                time.sleep(0.15)
            edits.append(1)
            return original(update)

        async def submitted(item):
            engine.halt.set()

        monkeypatch.setattr(store, "edit", delayed)
        monkeypatch.setattr(engine, "submit", submitted)
        asyncio.run(engine.run())
        first = store.snapshot()["session"]["requests"][0]
        initial_due = engine.next_due["alice"] - 30
        assert first["planned_at"] == pytest.approx(initial_due + 1000, abs=0.01)
        assert first["submitted_at"] - first["planned_at"] >= 0.15
    finally:
        store.close()

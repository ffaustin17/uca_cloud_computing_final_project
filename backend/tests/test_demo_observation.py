"""Presentation scopes, missing data, authentication and annotation retry boundaries."""

import json
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from test_demo_control import command, healthy

from timesheet_lab.demo.control_models import (
    PresentationWindow,
    PublisherObservation,
    Start,
    TelemetryObservation,
)
from timesheet_lab.demo.control_state import ControlError, Store
from timesheet_lab.demo.controller import create_app
from timesheet_lab.demo.metrics import render_metrics
from timesheet_lab.demo.observe import Annotations, memory_bytes


def frame(store, **fields):
    return TelemetryObservation(
        view_id=store.status()["view"]["id"],
        observer_id=uuid4(),
        sequence=1,
        observed_at=store.clock(),
        docker_at=store.clock(),
        **fields,
    ).model_dump(mode="json")


def test_current_view_resets_and_rejects_previous_scope_and_late_measurements(tmp_path):
    now = [100.0]
    store = Store(tmp_path / "state.json", clock=lambda: now[0])
    try:
        healthy(store)
        store.command("window", command(store, PresentationWindow))
        body = frame(store, running_workers=1)
        store.observe_telemetry(body)
        assert store.snapshot()["telemetry"]["running_workers"] == 1
        store.command("window", command(store, PresentationWindow))
        assert store.snapshot()["telemetry"] is None
        with pytest.raises(ControlError):
            store.observe_telemetry(body)
        stale = frame(store)
        now[0] += 11
        with pytest.raises(ControlError):
            store.observe_telemetry(stale)
        healthy(store)
        store.command("start", command(store, Start))
        assert store.status()["view"]["id"] == store.status()["session"]["id"]
        with pytest.raises(ControlError):
            store.command("window", command(store, PresentationWindow))
    finally:
        store.close()


def test_no_data_is_distinct_from_zero_and_snapshot_expires(tmp_path):
    now = [100.0]
    store = Store(tmp_path / "state.json", clock=lambda: now[0])
    try:
        healthy(store)
        store.command("window", command(store, PresentationWindow))
        store.observe_telemetry(frame(store, running_workers=0))
        metrics = render_metrics(store).decode()
        assert 'lab_demo_observed{kind="running_workers"} 0.0' in metrics
        assert 'kind="cpu_cores"' not in metrics
        assert store.status()["view"]["id"] not in metrics
        now[0] += 11
        assert 'kind="running_workers"' not in render_metrics(store).decode()
    finally:
        store.close()


def test_observation_replay_does_not_duplicate_events(tmp_path):
    store = Store(tmp_path / "state.json")
    try:
        healthy(store)
        store.command("window", command(store, PresentationWindow))
        body = frame(
            store, events=[{"event_id": "a" * 64, "kind": "worker_crashed", "at": store.clock()}]
        )
        store.observe_telemetry(body)
        store.observe_telemetry(body)
        body["observer_id"], body["sequence"] = str(uuid4()), 2
        store.observe_telemetry(body)
        assert sum(row["kind"] == "worker_crashed" for row in store.snapshot()["events"]) == 1
    finally:
        store.close()


def test_a_new_delivery_timestamp_does_not_refresh_an_old_database_measurement(tmp_path):
    store = Store(tmp_path / "state.json", clock=lambda: 100)
    try:
        healthy(store)
        store.command("window", command(store, PresentationWindow))
        body = frame(
            store,
            cpu_cores=1,
            database={
                "accepted_requests": 1,
                "accepted_tasks": 1,
                "completed_tasks": 0,
                "failed_tasks": 0,
                "processing_tasks": 0,
                "outbox_pending": 1,
                "oldest_outbox_seconds": 20,
                "historical_results": 10,
            },
        )
        body["database_at"] = 80
        store.observe_telemetry(body)
        metrics = render_metrics(store).decode()
        assert 'kind="outbox_pending"' not in metrics
        assert 'lab_demo_observed{kind="cpu_cores"} 1.0' in metrics
    finally:
        store.close()


def test_application_and_publisher_tokens_cannot_publish_operator_telemetry(tmp_path):
    store = Store(tmp_path / "state.json")
    with TestClient(create_app(store, "o" * 40, "p" * 40)) as client:
        for value in ("application.jwt.token", "p" * 40):
            assert (
                client.post(
                    "/v1/window", headers={"Authorization": "Bearer " + value}, json={}
                ).status_code
                == 401
            )
            assert (
                client.post(
                    "/v1/telemetry", headers={"Authorization": "Bearer " + value}, json={}
                ).status_code
                == 401
            )


def test_lost_annotation_ack_is_reconciled_before_reposting():
    written, posts = [], []

    def transport(request):
        if request.method == "GET":
            return httpx.Response(200, json=written)
        posts.append(1)
        written.append({"id": 1, "tags": json.loads(request.content)["tags"]})
        raise httpx.ReadTimeout("Acknowledgement lost after commit")

    with httpx.Client(
        base_url="http://grafana.test", transport=httpx.MockTransport(transport)
    ) as client:
        checkpoint = {"controller_id": "controller", "cursor": 0}
        dispatch = Annotations(client, checkpoint)
        events = [{"sequence": 1, "at": 100, "kind": "window_started"}]
        with pytest.raises(httpx.ReadTimeout):
            dispatch.deliver("controller", events, None)
        assert checkpoint["cursor"] == 0
        dispatch.deliver("controller", events, None)
        assert len(posts) == 1 and checkpoint["cursor"] == 1


def test_publication_cycles_are_recorded_once_per_publisher_sequence(tmp_path):
    store = Store(tmp_path / "state.json")
    try:
        publisher = dict(
            controller_id=store.status()["controller_id"],
            publisher_id=str(uuid4()),
            cycle_sequence=1,
            cycle_at=store.clock(),
            applied_revision=0,
            using_defaults=True,
            interval_seconds=1,
            batch_size=100,
            paused=False,
            state="waiting",
            last_cycle_sent=2,
            db_ready=True,
            metrics_at=store.clock(),
            outbox_pending=0,
            unfinished_tasks=0,
            broker="available",
            broker_checked_at=store.clock(),
        )
        body = PublisherObservation(**publisher).model_dump(mode="json")
        store.observe_publisher(body)
        store.observe_publisher(body)
        assert sum(row["kind"] == "publication_cycle" for row in store.snapshot()["events"]) == 1
    finally:
        store.close()


def test_docker_units_are_decoded_without_assuming_decimal_megabytes():
    assert memory_bytes("16MiB") == 16 * 1024**2
    assert memory_bytes("2 MB") == 2000000
    with pytest.raises(ValueError):
        memory_bytes("unavailable")


def test_annotation_identity_survives_tag_parsing_and_unrelated_results():
    written = [{"id": 99, "tags": ["another-marker"]}]

    def transport(request):
        if request.method == "GET":
            return httpx.Response(200, json=written)
        body = json.loads(request.content)
        identity = next(tag for tag in body["tags"] if tag.startswith("lab-event-"))
        assert ":" not in identity
        written.append({"id": len(written), "tags": body["tags"]})
        return httpx.Response(200, json={"id": len(written)})

    with httpx.Client(
        base_url="http://grafana.test", transport=httpx.MockTransport(transport)
    ) as client:
        checkpoint = {"controller_id": "controller", "cursor": 0}
        dispatch = Annotations(client, checkpoint)
        dispatch.deliver(
            "controller",
            [
                {"sequence": 1, "at": 100, "kind": "window_started"},
                {"sequence": 2, "at": 101, "kind": "window_started"},
            ],
            None,
        )
        assert len(written) == 3 and checkpoint["cursor"] == 2


def test_repeated_worker_scenario_uses_task_proof_across_counter_reset():
    from timesheet_lab.demo.recovery import worker_recovered

    events = [
        {"task_id": "current", "event": "result_committed"},
        {"task_id": "current", "event": "injected_crash_after_commit"},
        {"task_id": "current", "event": "task_received", "redelivered": True},
        {"task_id": "current", "event": "task_ack_sent", "duplicate": True},
    ]
    # A second scenario can finish at one restart again after manual start.
    assert worker_recovered(events, "current", {"status": "running", "restarts": 1})
    assert not worker_recovered(events, "old", {"status": "running", "restarts": 1})
    assert not worker_recovered(events, "current", {"status": "exited", "restarts": 1})
    assert not worker_recovered(events, "current", {"status": "running", "restarts": 0})


def test_annotation_backlog_yields_and_resumes_without_duplicate_posts(monkeypatch):
    from timesheet_lab.demo import observe

    clock, written = [0], []
    monkeypatch.setattr(observe.time, "monotonic", lambda: clock[0])

    def transport(request):
        clock[0] += 0.6
        if request.method == "GET":
            return httpx.Response(200, json=[])
        written.append(json.loads(request.content))
        return httpx.Response(200, json={"id": len(written)})

    with httpx.Client(
        base_url="http://grafana.test", transport=httpx.MockTransport(transport)
    ) as client:
        checkpoint = {"controller_id": "controller", "cursor": 0}
        dispatch = Annotations(client, checkpoint)
        events = [{"sequence": n, "at": 100 + n, "kind": "window_started"} for n in (1, 2)]
        dispatch.deliver("controller", events, None)
        assert len(written) == 1 and checkpoint["cursor"] == 1
        dispatch.deliver("controller", events, None)
        assert len(written) == 2 and checkpoint["cursor"] == 2

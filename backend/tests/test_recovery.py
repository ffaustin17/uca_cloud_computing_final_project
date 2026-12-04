"""Recovery ownership, constrained Docker actions, and target-specific crash proof."""

import json
import os
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest

from timesheet_lab.demo.data_cli import read_private, save_private
from timesheet_lab.demo.recovery import (
    AlreadyOwned,
    Configuration,
    Docker,
    Guardian,
    Options,
    crash_proof,
    ownership,
)


def test_docker_refuses_targets_outside_recorded_project_and_service():
    docker = Docker("owned-lab")
    source = {
        "Id": "some-id",
        "Config": {
            "Labels": {
                "com.docker.compose.project": "unrelated",
                "com.docker.compose.service": "worker",
            },
            "Env": ["SECRET=never-export"],
        },
        "State": {"Status": "running"},
        "Image": "sha",
        "RestartCount": 0,
    }
    docker.call = lambda *args, **kwargs: json.dumps([source])
    with pytest.raises(ValueError):
        docker.inspect("some-id", "worker")
    source["Config"]["Labels"]["com.docker.compose.project"] = "owned-lab"
    with pytest.raises(ValueError):
        docker.inspect("some-id", "publisher")
    record = docker.inspect("some-id", "worker")
    assert "SECRET" not in json.dumps(record) and "Env" not in record


def test_crash_proof_requires_same_task_order_and_duplicate_ack():
    task = str(uuid4())
    events = [
        {"task_id": task, "event": "result_committed"},
        {"task_id": task, "event": "injected_crash_after_commit"},
        {"task_id": task, "event": "task_received", "redelivered": True},
        {"task_id": task, "event": "task_ack_sent", "duplicate": True},
    ]
    assert crash_proof(events, task)
    assert not crash_proof(events[::-1], task)
    events[-1]["task_id"] = str(uuid4())
    assert not crash_proof(events, task)


@pytest.mark.parametrize(
    "settings",
    [
        {"hold_seconds": float("nan")},
        {"requests": 50},
        {"requests": 20, "interval_seconds": 30},
        {"hold_seconds": 121},
    ],
)
def test_unbounded_or_impossible_observation_is_rejected(settings):
    with pytest.raises(ValueError):
        Options(scenario="publisher", **settings)


def test_config_cannot_target_remote_daemon_surfaces_or_outside_artifacts(tmp_path):
    values = {
        "project": "owned-lab",
        "operator_token_file": tmp_path / "token",
        "fixture_file": tmp_path / "fixture",
    }
    with pytest.raises(ValueError):
        Configuration(**values, control_url="http://example.com")
    with pytest.raises(ValueError):
        Configuration(**values, run_directory=tmp_path)


def test_lock_conflicts_and_body_io_errors_are_distinct(tmp_path):
    path = tmp_path / "owner.lock"
    with ownership(path):
        with pytest.raises(AlreadyOwned):
            with ownership(path):
                pass
    with pytest.raises(PermissionError):
        with ownership(path):
            raise PermissionError("Injected write error after acquisition")
    with ownership(path):
        pass


@pytest.mark.parametrize("cleanup_journal_fails", [False, True])
def test_fault_is_refused_without_durable_arm_and_cleanup_still_attempted(
    tmp_path, cleanup_journal_fails
):
    calls = []
    guardian = Guardian.__new__(Guardian)
    guardian.folder = tmp_path
    guardian.state = {"id": str(uuid4())}
    guardian.options = Options(scenario="publisher")
    guardian.interrupted = False
    baseline = {"worker": {"id": "owned-worker"}, "publisher": {"id": "owned-publisher"}}
    guardian.docker = SimpleNamespace(
        baseline=lambda: baseline,
        queue=lambda _: {"messages_ready": 0, "messages_unacknowledged": 0, "consumers": 1},
        call=lambda *args, **kwargs: '{"queue":"exports"}',
        stop=lambda *args: calls.append("stop"),
        start=lambda *args: calls.append("restore_service"),
    )
    guardian.control = SimpleNamespace(
        change=lambda *args, **kwargs: None,
        get=lambda: {"session": {"id": "session", "state": "Paused"}},
        close=lambda: None,
    )

    def update(stage=None, **fields):
        guardian.state.update(fields)
        if stage == "Armed":
            raise OSError("Injected durable-arm failure")

    def restore():
        calls.append("cleanup")
        if cleanup_journal_fails:
            raise OSError("Injected cleanup journal failure")

    guardian.update, guardian.restore = update, restore
    guardian.run()
    assert "stop" not in calls and "cleanup" in calls
    if cleanup_journal_fails:
        assert "restore_service" in calls


def test_recover_cannot_mutate_or_overwrite_a_released_run():
    guardian = Guardian.__new__(Guardian)
    guardian.state = {"id": str(uuid4()), "stage": "Completed", "passed": True}
    calls = []
    guardian.control = SimpleNamespace(
        get=lambda: {"operation": None}, close=lambda: calls.append("closed")
    )
    guardian.update = lambda *args, **kwargs: calls.append("changed")
    guardian.run(recover_only=True)
    assert calls == ["closed"] and guardian.state["passed"] is True


@pytest.mark.parametrize("same_session", [True, False])
def test_cleanup_drain_accepts_only_own_session_completion_race(same_session):
    guardian = Guardian.__new__(Guardian)
    guardian.state = {"session_id": "ours"}
    replies = iter(
        [
            {"session": {"id": "ours", "state": "Draining"}},
            {"session": {"id": "ours" if same_session else "other", "state": "Completed"}},
        ]
    )

    def conflict(*args, **kwargs):
        response = httpx.Response(
            409, request=httpx.Request("POST", "http://control.test/v1/drain")
        )
        response.raise_for_status()

    guardian.control = SimpleNamespace(get=lambda: next(replies), change=conflict)
    if same_session:
        guardian.request_drain()
    else:
        with pytest.raises(httpx.HTTPStatusError):
            guardian.request_drain()


@pytest.mark.skipif(os.name != "nt", reason="Windows delete-sharing behavior")
def test_atomic_checkpoint_retries_windows_reader_sharing_and_retains_old_on_failure(
    tmp_path, monkeypatch
):
    path = tmp_path / "state.json"
    save_private(path, {"baseline": "original"})
    replace = os.replace
    attempts = []

    def transient(source, target):
        attempts.append(1)
        if len(attempts) == 1:
            raise PermissionError("Transient Windows reader sharing")
        replace(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", transient)
        save_private(path, {"baseline": "updated"})
    assert len(attempts) == 2
    assert json.loads(path.read_text())["baseline"] == "updated"

    def denied(*args):
        raise PermissionError("Persistent write denial")

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", denied)
        with pytest.raises(PermissionError):
            save_private(path, {"baseline": "lost"})
    assert json.loads(path.read_text())["baseline"] == "updated"


@pytest.mark.skipif(os.name != "nt", reason="Windows delete-sharing behavior")
def test_status_reader_retries_transient_windows_replace_sharing(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    save_private(path, {"baseline": "preserved"})
    original = type(path).read_text
    attempts = []

    def blocked_once(self, **kwargs):
        attempts.append(1)
        if len(attempts) == 1:
            raise PermissionError("Transient destination replacement")
        return original(self, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(type(path), "read_text", blocked_once)
        assert read_private(path)["baseline"] == "preserved"
    assert len(attempts) == 2

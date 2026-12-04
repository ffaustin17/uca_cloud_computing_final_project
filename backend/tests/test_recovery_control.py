"""Exclusive recovery claims and verified release on the private controller."""

from uuid import uuid4

import pytest
from test_demo_control import command, healthy

from timesheet_lab.demo.control_models import (
    Command,
    OperatorEvent,
    RecoveryClaim,
    RecoveryRelease,
    Start,
    Traffic,
)
from timesheet_lab.demo.control_state import ControlError, Store


def test_recovery_claim_blocks_overlap_and_preserves_owner_on_restart(tmp_path):
    path = tmp_path / "state.json"
    store = Store(path)
    operation = str(uuid4())
    healthy(store)
    store.command(
        "recovery_claim",
        command(store, RecoveryClaim, operation_id=operation, scenario="publisher"),
    )
    with pytest.raises(ControlError):
        store.command("start", command(store, Start))
    with pytest.raises(ControlError):
        store.command(
            "recovery_claim",
            command(store, RecoveryClaim, operation_id=str(uuid4()), scenario="broker"),
        )
    store.command(
        "start",
        command(
            store,
            Start,
            operation_id=operation,
            paused=True,
            active_personas=["alice"],
            initial_sequence=5,
        ),
    )
    current = store.snapshot()["session"]
    assert current["desired"] == "pause" and current["next_sequence"]["alice"] == 5
    with pytest.raises(ControlError):
        store.command("traffic", command(store, Traffic, paused=False))
    store.close()
    reopened = Store(path)
    try:
        assert reopened.status()["operation"]["id"] == operation
        assert reopened.snapshot()["session"]["desired"] == "pause"
        with pytest.raises(ControlError):
            reopened.command(
                "recovery_release", command(reopened, RecoveryRelease, operation_id=operation)
            )
    finally:
        reopened.close()


def test_release_requires_observed_baseline_and_resolved_work(tmp_path):
    store = Store(tmp_path / "state.json")
    try:
        healthy(store)
        operation = str(uuid4())
        store.command(
            "recovery_claim",
            command(store, RecoveryClaim, operation_id=operation, scenario="broker"),
        )
        store.command(
            "operator_event",
            command(
                store,
                OperatorEvent,
                operation_id=operation,
                resource="broker",
                observed_state="stopped",
            ),
        )
        with pytest.raises(ControlError):
            store.command(
                "recovery_release", command(store, RecoveryRelease, operation_id=operation)
            )
        store.command(
            "operator_event",
            command(
                store,
                OperatorEvent,
                operation_id=operation,
                resource="broker",
                observed_state="restored",
            ),
        )
        healthy(store)
        store.command("recovery_release", command(store, RecoveryRelease, operation_id=operation))
        assert store.status()["operation"] is None
        with pytest.raises(ControlError):
            store.command("drain", command(store, Command, operation_id=operation))
    finally:
        store.close()

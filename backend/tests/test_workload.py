"""Prevent unbounded demo waits and accidental mixing of experiment models."""

import pytest

from timesheet_lab.shared.config import Settings
from timesheet_lab.shared.workload import RowWorkModel


def test_row_cost_tracks_task_size_and_caps_long_reports():
    model = RowWorkModel()
    assert model.duration(10) == 1.2
    assert model.duration(200) == 5
    assert model.duration(1000) == 18
    # The combined report bears the work of every row rather than one job's rows.
    assert model.duration(200) > model.duration(50)
    assert Settings(work_model="none", work_delay_seconds=0).modeled_delay(1000) == 0


@pytest.mark.parametrize(
    "values",
    [
        (-1, 0.02, 18),
        (2, 0.02, 1),
        (1, -1, 18),
        (1, 2, 18),
        (1, 0.02, 31),
        (0, 0, 0),
        (float("nan"), 0.02, 18),
        (1, float("inf"), 18),
    ],
)
def test_invalid_or_unbounded_model_is_rejected(values):
    with pytest.raises(ValueError):
        RowWorkModel(*values)


@pytest.mark.parametrize("legacy", [{"work_delay_seconds": 2}, {"work_iterations": 100}])
def test_row_model_rejects_legacy_workload_controls(legacy):
    with pytest.raises(ValueError):
        Settings(work_model="rows-v1", **legacy)

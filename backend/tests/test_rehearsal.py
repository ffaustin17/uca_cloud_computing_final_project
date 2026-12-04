"""Frozen workload semantics and honest partial resource integration."""

from collections import Counter

import pytest

from timesheet_lab.demo.rehearsal import counter_window, summarize_samples, workload_plan


def test_replay_contains_independent_owners_nonempty_ranges_and_full_export_cycles():
    plan = workload_plan(6397)
    assert Counter(row["persona"] for row in plan) == {"alice": 6, "bob": 6, "charlie": 6}
    assert [row["offset_seconds"] for row in plan] == list(range(18))
    for owner in ("alice", "bob", "charlie"):
        choices = [r["choice"] for r in plan if r["persona"] == owner]
        assert Counter(c["output_mode"] for c in choices) == {"separate": 5, "consolidated": 1}
        annual = next(c for c in choices if c["output_mode"] == "consolidated")
        assert annual["start_date"] == "2025-12-01"
        assert len(annual["job_keys"]) == {"alice": 5, "bob": 3, "charlie": 2}[owner]
        assert len({tuple(c["job_keys"]) for c in choices}) > 1


def test_resource_integral_excludes_missing_intervals_and_unobserved_window_edges():
    value = summarize_samples([[2, "1"], [4, "3"], [14, "5"], [16, "7"]], 0, 20)
    assert value["coverage_seconds"] == 4
    assert value["coverage_fraction"] == 0.2
    assert value["partial_integral"] == 16
    assert value["largest_gap_seconds"] == 10
    assert value["max"] == 7


def test_unavailable_resources_remain_unavailable_and_nonfinite_samples_are_excluded():
    missing = summarize_samples([], 0, 10)
    assert missing["samples"] == 0 and missing["max"] is None
    assert missing["coverage_seconds"] == 0
    observed = summarize_samples([[0, "1"], [2, "NaN"], [4, "2"]], 0, 10)
    assert observed["samples"] == 2
    assert observed["coverage_seconds"] == 0
    assert observed["partial_integral"] == 0


def test_counter_window_uses_scrape_times_and_excludes_lookback_before_start():
    result = counter_window(
        [[0, "100"], [2, "102"], [4, "105"], [6, "109"]],
        [[0, "-1"], [2, "1"], [4, "3"], [6, "5"]],
        0,
        6,
    )
    assert result["cpu_seconds"] == 7
    assert result["first"] == 1 and result["last"] == 5
    assert result["coverage_seconds"] == 4


def test_counter_reset_is_rejected_instead_of_becoming_negative_resource_use():
    with pytest.raises(ValueError, match="reset"):
        counter_window([[0, "10"], [2, "1"]], [[0, "0"], [2, "2"]], 0, 4)

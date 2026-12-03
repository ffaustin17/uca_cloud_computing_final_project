"""Fixture quality, reproducibility and independent clipping expectations."""

from collections import Counter
from datetime import date

import pytest

from timesheet_lab.demo.fixtures import (
    END,
    JOBS,
    PERIODS,
    build_persona,
    expected_rows,
    export_choice,
    fingerprint,
)


@pytest.mark.parametrize("key,count", [("alice", 5), ("bob", 3), ("charlie", 2)])
def test_fixture_is_repeatable_nonempty_and_has_no_overlapping_entries(key, count):
    person = build_persona(key)
    assert len(person.jobs) == count
    assert fingerprint(person) == fingerprint(build_persona(key))
    assert fingerprint(person) != fingerprint(build_persona(key, seed=42))
    assert len(person.entries) > 300
    assert all(a.end <= b.start for a, b in zip(person.entries, person.entries[1:]))
    assert all(
        0 < (entry.end - entry.start).total_seconds() <= 5 * 3600 for entry in person.entries
    )
    totals = Counter(entry.job_key for entry in person.entries)
    assert set(totals) == {job.key for job in person.jobs}
    assert len(set(totals.values())) > 1
    daily = Counter()
    for entry in person.entries:
        daily[entry.start.date()] += (entry.end - entry.start).total_seconds()
    assert max(daily.values()) <= 10 * 3600


def test_known_overnight_shifts_clip_at_month_and_dst_boundaries():
    person = build_persona("charlie")
    rows = expected_rows(person, ["events"], date(2026, 11, 1), END)
    overnight = [row for row in rows if "Overnight" in row["notes"] or "overnight" in row["notes"]]
    assert [int(row["duration_seconds"]) for row in overnight] == [10800, 7200]
    assert overnight[0]["start"] == "2026-11-01T00:00:00-05:00"
    assert overnight[0]["end"] == "2026-11-01T02:00:00-06:00"
    assert overnight[1]["end"] == "2026-12-01T00:00:00-06:00"


@pytest.mark.parametrize("key", JOBS)
def test_export_choices_have_five_to_one_mix_and_larger_combined_work(key):
    person = build_persona(key)
    choices = [export_choice(person, index) for index in range(12)]
    assert Counter(item["output_mode"] for item in choices) == {"separate": 10, "consolidated": 2}
    assert len({tuple(item["job_keys"]) for item in choices}) > 1
    all_keys = [job.key for job in person.jobs]
    for period in PERIODS.values():
        combined = expected_rows(person, all_keys, *period)
        assert len(combined) == sum(len(expected_rows(person, [key], *period)) for key in all_keys)
        assert combined
    with pytest.raises(ValueError):
        expected_rows(person, [all_keys[0], all_keys[0]], *PERIODS["month"])

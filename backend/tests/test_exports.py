"""Pure checks of time boundaries and CSV contracts, independent of infrastructure."""

import csv
import io
from datetime import date

from timesheet_lab.shared.exports import interval, render_csv


def test_dst_calendar_day_is_not_assumed_to_be_24_hours():
    start, end = interval(date(2026, 11, 1), date(2026, 11, 1), "America/Chicago")
    assert (end - start).total_seconds() == 25 * 3600


def test_empty_job_headers_and_subset_and_formula_escaping():
    data = {
        "timezone": "UTC",
        "start_date": "2026-11-01",
        "end_date": "2026-11-30",
        "jobs": [
            {"id": "a", "name": "=SUM(1)", "position": "Engineer"},
            {"id": "b", "name": "Empty", "position": ""},
        ],
        "entries": [
            {
                "job_id": "a",
                "start": "2026-11-02T12:00:00+00:00",
                "end": "2026-11-02T13:30:00+00:00",
                "notes": "@formula",
            }
        ],
    }
    empty, _, count, _ = render_csv(data, "b")
    assert count == 0 and len(list(csv.reader(io.StringIO(empty.decode())))) == 1
    content, _, count, checksum = render_csv(data, None)
    rows = list(csv.DictReader(io.StringIO(content.decode())))
    assert count == 1 and rows[0]["duration_seconds"] == "5400"
    assert rows[0]["job"].startswith("'") and rows[0]["notes"].startswith("'")
    assert render_csv(data, None)[3] == checksum

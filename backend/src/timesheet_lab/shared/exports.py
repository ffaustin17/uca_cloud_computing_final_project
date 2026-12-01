"""Snapshot capture and pure, deterministic CSV generation.

Snapshot capture reads selected jobs and entries at REPEATABLE READ in the API.
Persisted snapshots contain values, not references requiring future live-data reads.
CSV cells originating from users are escaped against spreadsheet formula execution.
"""

import csv
import hashlib
import io
import re
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select

from .models import Job, TimeEntry


def interval(start: date, end: date, zone: str) -> tuple[datetime, datetime]:
    """Translate inclusive local dates into UTC bounds, preserving DST transitions."""
    tz = ZoneInfo(zone)
    return (
        datetime.combine(start, time.min, tz).astimezone(timezone.utc),
        datetime.combine(end + timedelta(days=1), time.min, tz).astimezone(timezone.utc),
    )


def snapshot(session, user, job_ids, start: date, end: date) -> dict:
    """Copy all selected jobs, including empty jobs, and clip overlapping entries."""
    jobs = list(
        session.scalars(
            select(Job)
            .where(Job.user_id == user.id, Job.id.in_(job_ids))
            .order_by(Job.name, Job.id)
        )
    )
    if len(jobs) != len(job_ids):
        raise LookupError("One or more selected jobs do not exist")
    lower, upper = interval(start, end, user.timezone)
    entries = session.scalars(
        select(TimeEntry)
        .where(
            TimeEntry.user_id == user.id,
            TimeEntry.job_id.in_(job_ids),
            TimeEntry.started_at < upper,
            TimeEntry.ended_at > lower,
        )
        .order_by(TimeEntry.started_at, TimeEntry.id)
    )
    return {
        "version": 1,
        "timezone": user.timezone,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "jobs": [{"id": str(j.id), "name": j.name, "position": j.position} for j in jobs],
        "entries": [
            {
                "id": str(e.id),
                "job_id": str(e.job_id),
                "start": max(e.started_at, lower).isoformat(),
                "end": min(e.ended_at, upper).isoformat(),
                "notes": e.notes,
            }
            for e in entries
        ],
    }


def safe_cell(value: str) -> str:
    """Retain text while avoiding executable spreadsheet formulas in downloaded CSV."""
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def render_csv(data: dict, job_id: str | None) -> tuple[bytes, str, int, str]:
    """Return UTF-8 CSV, safe filename, row count and SHA-256 for one stable snapshot."""
    jobs = {j["id"]: j for j in data["jobs"]}
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["job", "position", "start", "end", "duration_seconds", "notes"])
    count = 0
    tz = ZoneInfo(data["timezone"])
    for entry in data["entries"]:
        if job_id is not None and entry["job_id"] != job_id:
            continue
        job = jobs[entry["job_id"]]
        start, end = datetime.fromisoformat(entry["start"]), datetime.fromisoformat(entry["end"])
        writer.writerow(
            [
                safe_cell(job["name"]),
                safe_cell(job["position"]),
                start.astimezone(tz).isoformat(),
                end.astimezone(tz).isoformat(),
                int((end - start).total_seconds()),
                safe_cell(entry["notes"]),
            ]
        )
        count += 1
    content = stream.getvalue().encode("utf-8")
    label = jobs[job_id]["name"] if job_id else "consolidated"
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", label).strip("-")[:50] or "timesheet"
    filename = f"{slug}-{data['start_date']}-{data['end_date']}.csv"
    return content, filename, count, hashlib.sha256(content).hexdigest()

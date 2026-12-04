"""Seeded work histories and an independent calendar/CSV expectation oracle.

No application renderer, database session, or export snapshot implementation is
used to derive expected rows. Unix-second clipping keeps DST expectations based
on elapsed time, including the explicitly seeded overnight boundary shifts.
"""

import hashlib
import json
import random
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

VERSION = "work-history-v1"
START = date(2025, 6, 1)
END = date(2026, 11, 30)
PERIODS = {
    "month": (date(2026, 11, 1), END),
    "quarter": (date(2026, 9, 1), END),
    "year": (date(2025, 12, 1), END),
}


@dataclass(frozen=True)
class Job:
    key: str
    name: str
    position: str


@dataclass(frozen=True)
class Entry:
    job_key: str
    start: datetime
    end: datetime
    notes: str


@dataclass(frozen=True)
class Persona:
    key: str
    jobs: tuple[Job, ...]
    entries: tuple[Entry, ...]
    timezone: str = "America/Chicago"


JOBS = {
    "alice": (
        Job("acme", "Acme Corporation", "Independent consultant"),
        Job("northstar", "Northstar Design", "Product consultant"),
        Job("maple", "Maple Analytics", "Data consultant"),
        Job("harbor", "Harbor Logistics", "Systems consultant"),
        Job("cedar", "Cedar Foundation", "Technical adviser"),
    ),
    "bob": (
        Job("meridian", "Meridian Health", "Contract developer"),
        Job("nimbus", "Nimbus Retail", "Integration developer"),
        Job("bright", "Bright Learning", "Platform developer"),
    ),
    "charlie": (
        Job("events", "Riverside Events", "Event technician"),
        Job("tutoring", "Community Tutoring", "Part-time tutor"),
    ),
}


def build_persona(key: str, seed: int = 6397) -> Persona:
    """Generate a stable history with uneven clients, leave, lunch and short shifts."""
    jobs = JOBS[key]
    rng = random.Random(f"{VERSION}:{seed}:{key}")
    zone = ZoneInfo("America/Chicago")
    entries = []
    day = START
    while day <= END:
        scheduled = day.weekday() < 5 if key != "charlie" else day.weekday() in (1, 3, 5)
        if scheduled and (day.month, day.day) not in {(1, 1), (7, 4), (12, 25)}:
            if rng.random() >= 0.05:  # Deterministic personal leave, never overlapping shifts.
                blocks = rng.choice((2, 3, 4)) if key == "alice" else 2
                minutes = rng.choice((360, 390, 420, 450, 480))
                hour = rng.choice((8, 9))
                if key == "charlie":
                    minutes = 240 if day.weekday() == 5 else rng.choice((180, 210, 240))
                    hour = 9 if day.weekday() == 5 else 17
                cursor = datetime.combine(day, time(hour), zone)
                # Divide into whole-minute blocks while preserving the chosen daily total.
                for index in range(blocks):
                    duration = minutes // blocks + (index < minutes % blocks)
                    weights = (
                        (6, 4, 3, 2, 1)
                        if key == "alice"
                        else ((4, 2, 1) if key == "bob" else (2, 3))
                    )
                    job = rng.choices(jobs, weights=weights)[0]
                    end = cursor + timedelta(minutes=duration)
                    note = rng.choice(
                        (
                            "Planning and delivery",
                            "Review and follow-up",
                            "Scheduled project work",
                            "Preparation and coordination",
                        )
                    )
                    entries.append(
                        Entry(job.key, cursor.astimezone(UTC), end.astimezone(UTC), note)
                    )
                    cursor = end
                    if index == blocks // 2 - 1 and key != "charlie":
                        cursor += timedelta(minutes=45)
        day += timedelta(days=1)
    if key == "charlie":
        # Nov 1 changes offset: this shift is five elapsed hours, with three in November.
        for start, end, note in (
            (
                datetime(2026, 10, 31, 22, tzinfo=zone),
                datetime(2026, 11, 1, 2, tzinfo=zone),
                "Overnight event support across the clock change",
            ),
            (
                datetime(2026, 11, 30, 22, tzinfo=zone),
                datetime(2026, 12, 1, 2, tzinfo=zone),
                "Month-end overnight event support",
            ),
        ):
            entries.append(Entry("events", start.astimezone(UTC), end.astimezone(UTC), note))
    return Persona(key, jobs, tuple(sorted(entries, key=lambda item: item.start)))


def expected_rows(persona: Persona, keys: list[str], start: date, end: date) -> list[dict]:
    """Derive expected field values from original fixture records, not saved snapshots."""
    jobs = {job.key: job for job in persona.jobs}
    if start > end or not keys or len(set(keys)) != len(keys) or not set(keys) <= jobs.keys():
        raise ValueError("Expected rows require an ordered date range and distinct owned jobs")
    zone = ZoneInfo(persona.timezone)
    lower = int(datetime.combine(start, time.min, zone).timestamp())
    upper = int(datetime.combine(end + timedelta(days=1), time.min, zone).timestamp())
    rows = []
    for entry in persona.entries:
        if entry.job_key not in keys:
            continue
        first = max(lower, int(entry.start.timestamp()))
        last = min(upper, int(entry.end.timestamp()))
        if first < last:
            job = jobs[entry.job_key]
            rows.append(
                {
                    "job": job.name,
                    "position": job.position,
                    "start": datetime.fromtimestamp(first, zone).isoformat(),
                    "end": datetime.fromtimestamp(last, zone).isoformat(),
                    "duration_seconds": str(last - first),
                    "notes": entry.notes,
                }
            )
    return rows


def fingerprint(persona: Persona) -> str:
    data = json.dumps(asdict(persona), default=str, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def export_choice(persona: Persona, sequence: int, separate_requests: int = 5) -> dict:
    """Replay a bounded separate/consolidated cycle; default is five to one."""
    if sequence < 0 or not 1 <= separate_requests <= 20:
        raise ValueError("Require a nonnegative sequence and 1..20 separate requests")
    keys = [job.key for job in persona.jobs]
    consolidated = sequence % (separate_requests + 1) == separate_requests
    offset = sequence % len(keys)
    rotated = keys[offset:] + keys[:offset]
    selected = keys if consolidated else rotated[: 1 + sequence % len(keys)]
    period = "year" if consolidated else ("quarter" if sequence % 3 == 2 else "month")
    start, end = PERIODS[period]
    return {
        "job_keys": selected,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "output_mode": "consolidated" if consolidated else "separate",
    }

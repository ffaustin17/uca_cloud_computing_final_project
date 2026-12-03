"""Measure actual CSV rendering separately from the proposed row-based wait model."""

import argparse
import json
import math
import statistics
import time
from datetime import date
from pathlib import Path

from timesheet_lab.shared.exports import render_csv
from timesheet_lab.shared.workload import RowWorkModel

from .data_cli import validate_csv
from .fixtures import (
    JOBS,
    PERIODS,
    VERSION,
    build_persona,
    expected_rows,
    export_choice,
    fingerprint,
)


def calibrate(seed=6397, repeats=30):
    model = RowWorkModel()
    evidence = {
        "fixture_version": VERSION,
        "seed": seed,
        "repeats": repeats,
        "interpretation": "Actual local CSV rendering; row-model seconds are proposed added waits, not CPU time",
        "model": {
            "name": "rows-v1",
            "base_seconds": model.base_seconds,
            "seconds_per_row": model.seconds_per_row,
            "maximum_seconds": model.maximum_seconds,
        },
        "people": [],
        "cases": [],
        "mix": [],
    }
    for key in JOBS:
        person = build_persona(key, seed)
        evidence["people"].append(
            {
                "persona": key,
                "jobs": len(person.jobs),
                "entries": len(person.entries),
                "fingerprint": fingerprint(person),
            }
        )
        by_name = {job.name: job.key for job in person.jobs}
        keys = list(by_name.values())
        work = []
        for sequence in range(6):
            choice = export_choice(person, sequence)
            first = date.fromisoformat(choice["start_date"])
            last = date.fromisoformat(choice["end_date"])
            groups = (
                [[key] for key in choice["job_keys"]]
                if choice["output_mode"] == "separate"
                else [choice["job_keys"]]
            )
            row_counts = [len(expected_rows(person, group, first, last)) for group in groups]
            work.append(
                {
                    "sequence": sequence,
                    **choice,
                    "task_rows": row_counts,
                    "modeled_work_seconds": sum(model.duration(count) for count in row_counts),
                }
            )
        evidence["mix"].append(
            {
                "persona": key,
                "requests": work,
                "mean_modeled_work_seconds_per_request": statistics.mean(
                    item["modeled_work_seconds"] for item in work
                ),
            }
        )
        for period, (start, end) in PERIODS.items():
            rows = expected_rows(person, keys, start, end)
            data = {
                "version": 1,
                "timezone": person.timezone,
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "jobs": [
                    {"id": job.key, "name": job.name, "position": job.position}
                    for job in person.jobs
                ],
                "entries": [
                    {
                        "job_id": by_name[row["job"]],
                        "start": row["start"],
                        "end": row["end"],
                        "notes": row["notes"],
                    }
                    for row in rows
                ],
            }
            for job_key in [*keys, None]:
                samples = []
                checksum = None
                for _ in range(repeats):
                    began = time.perf_counter()
                    content, _, count, current = render_csv(data, job_key)
                    samples.append(time.perf_counter() - began)
                    if checksum is not None and current != checksum:
                        raise AssertionError("Identical snapshot rendered nondeterministically")
                    checksum = current
                checked = validate_csv(content, person, [job_key] if job_key else keys, start, end)
                if checked["rows"] != count:
                    raise AssertionError("Calibration row count differs from fixture oracle")
                evidence["cases"].append(
                    {
                        "persona": key,
                        "period": period,
                        "job_key": job_key,
                        "mode": "separate" if job_key else "consolidated",
                        "rows": count,
                        "csv_bytes": len(content),
                        "checksum": checksum,
                        "render_median_seconds": statistics.median(samples),
                        "render_p95_seconds": sorted(samples)[math.ceil(0.95 * repeats) - 1],
                        "modeled_wait_seconds": model.duration(count),
                        "render_samples_seconds": samples,
                    }
                )
    total = sum(item["mean_modeled_work_seconds_per_request"] for item in evidence["mix"])
    evidence["arrival_candidates"] = [
        {
            "profile": name,
            "per_person_interval_seconds": interval,
            "modeled_service_seconds_per_second": total / interval,
        }
        for name, interval in (("normal", 30), ("busy", 10), ("burst", 3))
    ]
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=6397)
    parser.add_argument("--repeats", type=int, default=30)
    args = parser.parse_args()
    if not 1 <= args.repeats <= 1000:
        parser.error("Repeats must be between 1 and 1000")
    if (
        not args.output.resolve().is_relative_to((Path.cwd() / "artifacts").resolve())
        or args.output.exists()
    ):
        parser.error("Use a fresh output file under ignored artifacts/ from repository root")
    evidence = calibrate(args.seed, args.repeats)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "passed": True,
                "cases": len(evidence["cases"]),
                "people": evidence["people"],
                "output": str(args.output),
            }
        )
    )


if __name__ == "__main__":
    main()

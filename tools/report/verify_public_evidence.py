"""Recompute report claims using only the committed public evidence files."""

import argparse
import csv
import hashlib
import json
import re
import statistics
from datetime import datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / "evidence/report-20261210"


def load(folder, name):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def timestamp(value):
    prefix, fraction = value.removesuffix("Z").split(".")
    seconds = int(datetime.fromisoformat(prefix + "+00:00").timestamp())
    return Decimal(seconds) + Decimal("0." + fraction)


def verified_count(requests):
    result = []
    for request in requests:
        assert len(request["verified"]) == request["expected_tasks"]
        for item in request["verified"]:
            assert item["rows"] >= 0 and re.fullmatch(r"[a-f0-9]{64}", item["sha256"])
            result.append(item["task_id"])
    assert len(set(result)) == len(result)
    return len(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, default=DEFAULT)
    parser.add_argument("--figure-data", type=Path)
    args = parser.parse_args()
    folder = args.evidence_dir
    manifest = load(folder, "provenance.json")
    for file in manifest["files"]:
        path = folder / file["path"]
        assert path.parent == folder
        data = path.read_bytes()
        assert len(data) == file["bytes"]
        assert hashlib.sha256(data).hexdigest() == file["sha256"], file["path"]

    trials = load(folder, "allocation-trials.json")
    earlier = {}
    for mode in ("fixed-one", "fixed-two", "automatic"):
        rows = [t for t in trials if t["mode"] == mode]
        assert len(rows) == 3
        for row in rows:
            assert row["passed"] and row["restore_requests_succeeded"]
            assert row["accepted_tasks"] == 40 and row["synthetic_delay_seconds"] == 2
            assert len(row["accepted_request_ids"]) == 10
            assert abs(40 / row["completion_seconds"] - row["throughput_tasks_per_second"]) < 1e-12
        earlier[mode] = {
            "trials": [
                {
                    "path": t["source_member"],
                    "completion_seconds": t["completion_seconds"],
                    "throughput": t["throughput_tasks_per_second"],
                }
                for t in rows
            ],
            "mean_seconds": statistics.mean(t["completion_seconds"] for t in rows),
            "min_seconds": min(t["completion_seconds"] for t in rows),
            "max_seconds": max(t["completion_seconds"] for t in rows),
            "mean_throughput": statistics.mean(t["throughput_tasks_per_second"] for t in rows),
        }
    assert [round(v["mean_seconds"], 2) for v in earlier.values()] == [88.87, 44.77, 53.11]
    speedup = earlier["fixed-one"]["mean_seconds"] / earlier["fixed-two"]["mean_seconds"]
    assert round(speedup, 3) == 1.985

    recovery = load(folder, "recovery-runs.json")
    recovery_summary = []
    worker_times = {}
    for run in recovery:
        assert run["passed"] and run["cleanup_verified"] and all(run["checks"].values())
        count = verified_count(run["requests"])
        assert count == run["verified_tasks"]
        assert len(run["requests"]) == run["options"]["requests"] == 8
        assert run["final_database"]["scoped_unpublished"] == 0
        assert run["queue_after"] == {
            "messages_ready": 0,
            "messages_unacknowledged": 0,
            "consumers": 1,
        }
        scenario = run["options"]["scenario"]
        maximum = max(o["scoped_unpublished"] for o in run["observations"])
        if scenario in ("publisher", "broker"):
            assert all(o["api_ready"] for o in run["observations"])
            assert maximum == {"publisher": 21, "broker": 13}[scenario]
        if scenario == "worker":
            task = run["target"]["task_id"]
            results = [r for r in run["final_database"]["results"] if r["task_id"] == task]
            assert (
                len(results) == 1
                and results[0]["checksum_valid"]
                and results[0]["row_count"] == 284
            )
            events = run["worker_events"]
            commit = next(e for e in events if e["event"] == "result_committed")
            crash = next(e for e in events if e["event"] == "injected_crash_after_commit")
            receipt = next(
                e for e in events if e["event"] == "task_received" and e.get("redelivered")
            )
            ack = next(e for e in events if e["event"] == "task_ack_sent" and e.get("duplicate"))
            assert results[0]["checksum"] == commit["checksum"]
            downloaded = next(
                v for r in run["requests"] for v in r["verified"] if v["task_id"] == task
            )
            assert downloaded["sha256"] == commit["checksum"]
            origin = timestamp(commit["at"])
            worker_times = {
                "exit": float(timestamp(crash["at"]) - origin),
                "redelivery": float(timestamp(receipt["at"]) - origin),
                "acknowledgement": float(timestamp(ack["at"]) - origin),
            }
            assert [round(v, 3) for v in worker_times.values()] == [0.077, 1.978, 2.180]
        recovery_summary.append(
            {"scenario": scenario, "verified_tasks": count, "max_unpublished": maximum}
        )
    assert sorted((r["scenario"], r["verified_tasks"]) for r in recovery_summary) == [
        ("broker", 13),
        ("publisher", 21),
        ("worker", 10),
    ]

    scaling = []
    for session in load(folder, "scaling-sessions.json"):
        assert session["passed"]
        samples = session["samples"]
        assert all(1 <= s["ready"] <= 4 and 1 <= s["desired"] <= 4 for s in samples)
        origin = samples[0]["at"]
        transitions = []
        for sample in samples:
            if not transitions or transitions[-1][1] != sample["ready"]:
                transitions.append([round(sample["at"] - origin, 3), sample["ready"]])
        assert [count for _, count in transitions] == [1, 2, 3, 4, 3, 2, 1]
        scaling.append(
            {
                "path": session["source_member"],
                "requests": len(session["requests"]),
                "verified_tasks": verified_count(session["requests"]),
                "ready_transitions": transitions,
                "samples": samples,
            }
        )
    assert sorted((s["requests"], s["verified_tasks"]) for s in scaling) == [(76, 147), (79, 150)]

    queues = load(folder, "queue-series.json")
    assert {s["kind"] for s in queues["series"]} == {"ready", "unacknowledged"}
    metrics = {"queries": []}
    for series in queues["series"]:
        assert all(float(value) >= 0 for _, value in series["values"])
        metrics["queries"].append(
            {
                "panel": "RabbitMQ work queue",
                "query": "messages_unacked"
                if series["kind"] == "unacknowledged"
                else "messages_ready",
                "response": {"data": {"result": [{"values": series["values"]}]}},
            }
        )
    deployment = load(folder, "deployment-checks.json")
    assert deployment["node_count"] == 3
    assert sorted(deployment["workers_per_compute_node"].values()) == [2, 2]
    assert all(
        value.startswith("blocked after name resolution")
        for value in deployment["network_probe"].values()
    )
    assert deployment["integration"]["passed"] == 13
    browser = load(folder, "browser-check.json")
    with (folder / "browser-export.csv").open(encoding="utf-8-sig", newline="") as handle:
        assert len(list(csv.DictReader(handle))) == browser["rows"] == 738
    assert (
        hashlib.sha256((folder / "browser-export.csv").read_bytes()).hexdigest()
        == browser["recorded_checksum"]
    )

    figure_data = {
        "earlier": earlier,
        "earlier_speedup": speedup,
        "scaling": scaling,
        "metrics": metrics,
    }
    if args.figure_data:
        args.figure_data.parent.mkdir(parents=True, exist_ok=True)
        args.figure_data.write_text(json.dumps(figure_data, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "passed": True,
                "verified_manifest_files": len(manifest["files"]),
                "legacy_mean_seconds": {m: round(v["mean_seconds"], 2) for m, v in earlier.items()},
                "legacy_duration_ratio": round(speedup, 3),
                "recovery": recovery_summary,
                "worker_seconds_after_commit": worker_times,
                "scaling": [
                    {k: v for k, v in s.items() if k not in ("samples", "path")} for s in scaling
                ],
                "browser_rows": 738,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

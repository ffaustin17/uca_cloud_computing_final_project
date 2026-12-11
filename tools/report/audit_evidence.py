"""Derive report exhibits from retained cloud evidence without accessing AWS."""

import hashlib
import json
import statistics
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/report-20261210"
ARCHIVES = {
    "earlier": (
        "artifacts/demo/evidence-20261201-023829.tar.gz",
        "818ce33e3f57208b2b9a5caba83be06b981b8949ca0f2b3dc2083ff1e632b7fd",
    ),
    "redesigned": (
        "artifacts/aws-rebuild-20261206/cloud-acceptance-20261207.tar.gz",
        "5089699ce6df91daebb6b48b95f07d89202b79d9211e0064f1c2009d1429cf29",
    ),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    evidence = {"archives": {}, "earlier": {}, "scaling": [], "recovery": []}
    for label, (name, expected) in ARCHIVES.items():
        path = ROOT / name
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == expected, name
        evidence["archives"][label] = {"path": name, "sha256": actual}
    with tarfile.open(ROOT / ARCHIVES["earlier"][0]) as archive:
        for mode in ("fixed-one", "fixed-two", "automatic"):
            rows = []
            for member in archive.getmembers():
                if "/rehearsals/scaling-" not in member.name or not member.name.endswith(
                    "/summary.json"
                ):
                    continue
                row = json.load(archive.extractfile(member))
                if row["mode"] == mode:
                    assert row["passed"] and row["accepted_tasks"] == 40
                    rows.append(
                        {
                            "path": member.name,
                            "completion_seconds": row["completion_seconds"],
                            "throughput": row["throughput_tasks_per_second"],
                        }
                    )
            assert len(rows) == 3
            evidence["earlier"][mode] = {
                "trials": rows,
                "mean_seconds": statistics.mean(r["completion_seconds"] for r in rows),
                "min_seconds": min(r["completion_seconds"] for r in rows),
                "max_seconds": max(r["completion_seconds"] for r in rows),
                "mean_throughput": statistics.mean(r["throughput"] for r in rows),
            }
    with tarfile.open(ROOT / ARCHIVES["redesigned"][0]) as archive:
        for member in archive.getmembers():
            if member.name.startswith("acceptance/") and member.name.endswith(
                "-scaling/summary.json"
            ):
                row = json.load(archive.extractfile(member))
                assert row["passed"]
                session = row["controller_evidence"]["session"]
                samples = row["samples"]
                start = samples[0]["at"]
                unique_states = []
                for sample in samples:
                    if not unique_states or unique_states[-1][1] != sample["ready"]:
                        unique_states.append([round(sample["at"] - start, 3), sample["ready"]])
                result = {
                    "path": member.name,
                    "requests": len(session["requests"]),
                    "verified_tasks": sum(len(r.get("verified", [])) for r in session["requests"]),
                    "ready_transitions": unique_states,
                    "samples": [
                        {k: s[k] for k in ("at", "label", "desired", "ready")} for s in samples
                    ],
                }
                evidence["scaling"].append(result)
            if member.name.startswith("recovery/") and member.name.endswith("/state.json"):
                row = json.load(archive.extractfile(member))
                if row.get("passed") and row.get("cleanup_verified"):
                    evidence["recovery"].append(
                        {
                            k: row.get(k)
                            for k in (
                                "id",
                                "stage",
                                "options",
                                "checks",
                                "verified_tasks",
                                "started_at",
                                "stopped_at",
                                "restore_started_at",
                                "finished_at",
                                "events",
                                "target",
                                "queue_after",
                                "worker_after",
                            )
                        }
                    )
        metrics = json.load(archive.extractfile("scaling-metrics-range.json"))
        evidence["metrics"] = metrics
    evidence["earlier_speedup"] = (
        evidence["earlier"]["fixed-one"]["mean_seconds"]
        / evidence["earlier"]["fixed-two"]["mean_seconds"]
    )
    (OUT / "audited-evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    concise = {
        "legacy_means": {k: round(v["mean_seconds"], 2) for k, v in evidence["earlier"].items()},
        "legacy_speedup": round(evidence["earlier_speedup"], 3),
        "scaling": [{k: v for k, v in s.items() if k != "samples"} for s in evidence["scaling"]],
        "recovery": [
            {
                k: r.get(k)
                for k in (
                    "id",
                    "verified_tasks",
                    "options",
                    "started_at",
                    "restore_started_at",
                    "finished_at",
                )
            }
            for r in evidence["recovery"]
        ],
    }
    (OUT / "evidence-summary.json").write_text(json.dumps(concise, indent=2), encoding="utf-8")
    print(json.dumps(concise, indent=2))


if __name__ == "__main__":
    main()

"""Publish selected, credential-free report data with exact retained-run locators."""

import argparse
import csv
import hashlib
import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "artifacts/report-20261210"
OUT = BASE / "final"
SELECTED = {
    "publisher": "e4dcb693-8f92-47f7-b7f9-e63208aa24fd",
    "broker": "d6fb47ab-fe8b-478a-834c-410c00ecbf51",
    "worker": "19a8065c-a9fb-462d-b5ab-00ba0ee942b8",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    parser.add_argument("--pages", type=int, default=9)
    args = parser.parse_args()
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    evidence = json.loads((BASE / "audited-evidence.json").read_text(encoding="utf-8"))
    sources = json.loads((BASE / "sources/source-register.json").read_text(encoding="utf-8"))
    manuscript = json.loads((ROOT / "docs/report/manuscript.json").read_text(encoding="utf-8"))
    # Whitelist fields rather than exporting private controller journals or logs.
    public = {key: evidence[key] for key in ("archives", "earlier", "earlier_speedup", "scaling")}
    public["recovery"] = []
    with tarfile.open(ROOT / evidence["archives"]["redesigned"]["path"]) as archive:
        for scenario, run in SELECTED.items():
            path = f"recovery/{run}/state.json"
            state = json.load(archive.extractfile(path))
            assert state["passed"] and state["cleanup_verified"]
            public["recovery"].append(
                {
                    "scenario": scenario,
                    "path": path,
                    "id": run,
                    "accepted_requests": state["options"]["requests"],
                    "verified_tasks": state["verified_tasks"],
                    "started_at": state["started_at"],
                    "finished_at": state["finished_at"],
                }
            )
    (output / "Report_Evidence_Data.json").write_text(
        json.dumps(public, indent=2), encoding="utf-8"
    )
    with (output / "Earlier_Allocation_Trials.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["condition", "completion_seconds", "unique_tasks_per_second", "archive_member"]
        )
        for mode, data in evidence["earlier"].items():
            for row in data["trials"]:
                writer.writerow([mode, row["completion_seconds"], row["throughput"], row["path"]])
    lines = [
        manuscript["title"],
        "Accompanying evidence and source index",
        "Prepared December 10, 2026",
        "",
        "Scope",
        "This companion identifies the retained sources of the report's empirical results.",
        f"The report itself is {args.pages} pages, including references. This index is supplementary.",
        "No new cloud trials were run for report preparation. December 7 status is historical.",
        "Reference [5] links the GitHub repository containing source and public experiment records:",
        "https://github.com/ffaustin17/uca_cloud_computing_final_project/tree/main/evidence/report-20261210",
        "The public records reproduce the report claims and plots using a standalone verifier.",
        "Complete raw archives include private operational material and remain local.",
        "The accompanying JSON/CSV contains selected measurements and archive-member locators.",
        "",
        "Archive identities (SHA-256)",
    ]
    for label, entry in evidence["archives"].items():
        lines.extend([f"{label}: {entry['path']}", f"  {entry['sha256']}"])
    lines.extend(
        [
            "",
            "Release and environments",
            "Main cloud environment: three EC2/K3s nodes; gate7-r4 backend source",
            "5b17763934a660014183ca6d2125ad5c742c2130; host-operator fixes recorded separately",
            "in the local project history (e546316 and 1a50ed2).",
            "Earlier comparison: December 1 two-node environment, forty header-only tasks,",
            "two seconds of modeled delay per task, three trials per condition.",
            "",
            "Table 02 and Figure 04: selected redesigned recovery runs",
        ]
    )
    for item in public["recovery"]:
        lines.append(
            f"{item['scenario']}: {item['path']}; {item['accepted_requests']} requests; {item['verified_tasks']} verified tasks"
        )
    lines.extend(
        [
            "Worker detail: recovery/19a8065c-a9fb-462d-b5ab-00ba0ee942b8/worker-events.json",
            "Target task: 73cd2dd6-d396-4996-93f4-f29bb8c0ebdb, 284 output rows.",
            "UTC events: commit 13:27:55.069074826; exit 13:27:55.146555818;",
            "redelivered receipt 13:27:57.047220777; duplicate acknowledgement 13:27:57.249415860.",
            "These are event-log timestamps, not distributed-clock latency guarantees.",
            "",
            "Figure 05: redesigned elasticity sessions",
        ]
    )
    for item in public["scaling"]:
        lines.extend(
            [
                f"{item['path']}: {item['requests']} requests; {item['verified_tasks']} verified tasks",
                f"  Ready transitions [seconds from first sample, count]: {item['ready_transitions']}",
            ]
        )
    lines.extend(
        [
            "Figure 05 uses the second session's samples and scaling-metrics-range.json.",
            "Queue and worker series were sampled independently; missing observations were not filled.",
            "Figure 06 and means: Earlier_Allocation_Trials.csv lists all nine raw summary locators.",
            "Means, ranges and speedup are recomputed by tools/report/audit_evidence.py.",
            "",
            "Other redesigned coverage",
            "worker-placement.json: captured four Ready pods across both compute agents.",
            "integration-20261207T132945/: isolated real-service integration and denied-path probes.",
            "Run failures and cleanup corrections are retained in the archives and project progress log.",
            "The broker run a8ec3529-f7b4-43aa-83a8-2b79208655c4 required later recovery; it is",
            "excluded from the report's selected passing intervention table.",
            "",
            "Primary reference verification",
            "All fifteen URLs resolved successfully during preparation. Source identity, version",
            "and relevance were reviewed; reference [5] supplies the repository's public evidence index.",
        ]
    )
    for source in sources:
        lines.extend(
            [
                f"[{source['id']}] {source['organization']}: {source['title']}",
                f"  {source['url']}",
                f"  Checked: {source['checked_at']}; HTTP {source['status']}",
                f"  Supports: {source['supports']}",
            ]
        )
    (output / "Report_Evidence_Index.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "selected_recovery_runs": len(public["recovery"]),
                "sources": len(sources),
                "manuscript_sha256": hashlib.sha256(
                    (ROOT / "docs/report/manuscript.json").read_bytes()
                ).hexdigest(),
            }
        )
    )


if __name__ == "__main__":
    main()

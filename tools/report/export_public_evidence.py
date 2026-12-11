"""Project retained experiments into an explicit, credential-free public schema."""

import csv
import hashlib
import io
import json
import re
import tarfile
from collections import Counter
from pathlib import Path

from audit_evidence import ARCHIVES

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence/report-20261210"
RUNS = {
    "publisher": "e4dcb693-8f92-47f7-b7f9-e63208aa24fd",
    "broker": "d6fb47ab-fe8b-478a-834c-410c00ecbf51",
    "worker": "19a8065c-a9fb-462d-b5ab-00ba0ee942b8",
}


def select(record, fields):
    return {key: record[key] for key in fields.split() if key in record}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def requests(session):
    output = []
    for item in session["requests"]:
        row = select(
            item,
            "submission_id persona state planned_at submitted_at accepted_at verified_at request_id expected_tasks total completed",
        )
        row["choice"] = select(item["choice"], "output_mode start_date end_date job_keys")
        row["verified"] = [
            select(v, "task_id completed_at rows seconds sha256") for v in item.get("verified", [])
        ]
        output.append(row)
    return output


def database(record):
    output = select(
        record,
        "observed_at scoped_tasks scoped_unpublished scoped_oldest_outbox_seconds global_unfinished global_unpublished armed_tasks",
    )
    output["tasks"] = [select(t, "id status attempts") for t in record.get("tasks", [])]
    output["results"] = [
        select(r, "task_id checksum row_count checksum_valid") for r in record.get("results", [])
    ]
    return output


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sources = []
    outputs = []

    def write(name, value):
        data = (json.dumps(value, indent=2) + "\n").encode()
        (OUT / name).write_bytes(data)
        outputs.append({"path": name, "sha256": digest(data), "bytes": len(data)})

    def read(archive, label, name):
        data = archive.extractfile(name).read()
        sources.append({"archive": label, "member": name, "sha256": digest(data)})
        return json.loads(data)

    archives = {}
    for label, (name, expected) in ARCHIVES.items():
        assert digest((ROOT / name).read_bytes()) == expected
        archives[label] = {"filename": Path(name).name, "sha256": expected}

    with tarfile.open(ROOT / ARCHIVES["earlier"][0]) as archive:
        trials = []
        for name in sorted(archive.getnames()):
            if "/rehearsals/scaling-" not in name or not name.endswith("/summary.json"):
                continue
            row = read(archive, "earlier", name)
            trial = select(
                row,
                "started_at passed synthetic_delay_seconds mode dataset interpretation load_started_at accepted_request_ids accepted_tasks completion_seconds throughput_tasks_per_second observed_two_ready drained_at condition_finished_at restore_requests_succeeded finished_at",
            )
            trial["source_member"] = name
            trials.append(trial)
        assert len(trials) == 9
        write("allocation-trials.json", trials)

    with tarfile.open(ROOT / ARCHIVES["redesigned"][0]) as archive:
        recovery = []
        for scenario, run in RUNS.items():
            prefix = f"recovery/{run}"
            state = read(archive, "redesigned", prefix + "/state.json")
            row = select(
                state,
                "id stage options passed started_at stopped_at restore_started_at finished_at checks cleanup_verified verified_tasks",
            )
            row["options"] = select(
                state["options"], "scenario requests interval_seconds hold_seconds drain_seconds"
            )
            row["checks"] = {
                key: value for key, value in state["checks"].items() if isinstance(value, bool)
            }
            row["source_member"] = prefix + "/state.json"
            row["observations"] = []
            for observation in state["observations"]:
                item = database(observation)
                item.update(select(observation, "at api_ready publisher_running broker_running"))
                row["observations"].append(item)
            row["final_database"] = database(state["final_database"])
            row["queue_after"] = select(
                state["queue_after"], "messages_ready messages_unacknowledged consumers"
            )
            controller = read(archive, "redesigned", prefix + "/controller-evidence.json")
            row["requests"] = requests(controller["session"])
            if scenario == "worker":
                row["target"] = select(state["target"], "task_id request_id")
                events = read(archive, "redesigned", prefix + "/worker-events.json")
                row["worker_events"] = [
                    select(
                        event,
                        "at event task_id redelivered duplicate checksum rows csv_render_seconds observed_wait_seconds work_model",
                    )
                    for event in events
                    if event.get("task_id") == row["target"]["task_id"]
                ]
            recovery.append(row)
        write("recovery-runs.json", recovery)

        sessions = []
        for name in sorted(archive.getnames()):
            if not name.startswith("acceptance/") or not name.endswith("-scaling/summary.json"):
                continue
            state = read(archive, "redesigned", name)
            row = select(
                state,
                "started_at environment passed interpretation observed_ready_counts finished_at",
            )
            row["source_member"] = name
            row["samples"] = [
                select(sample, "at label desired ready") for sample in state["samples"]
            ]
            row["requests"] = requests(state["controller_evidence"]["session"])
            sessions.append(row)
        assert len(sessions) == 2
        write("scaling-sessions.json", sessions)

        metrics = read(archive, "redesigned", "scaling-metrics-range.json")
        series = []
        for query in metrics["queries"]:
            if query["panel"] != "RabbitMQ work queue":
                continue
            assert len(query["response"]["data"]["result"]) == 1
            series.append(
                {
                    "kind": "unacknowledged" if "unacked" in query["query"] else "ready",
                    "values": query["response"]["data"]["result"][0]["values"],
                }
            )
        write("queue-series.json", {**select(metrics, "start end step"), "series": series})

        placement = read(archive, "redesigned", "worker-placement.json")
        worker_nodes = sorted({w["node"] for w in placement["workers"]})
        aliases = {node: f"compute-agent-{i}" for i, node in enumerate(worker_nodes, 1)}
        deployment = {
            "observed_at": placement["observed_at"],
            "node_count": len(placement["nodes"]),
            "workers_per_compute_node": dict(
                Counter(aliases[w["node"]] for w in placement["workers"])
            ),
        }
        network_name = "integration-20261207T132945/network.private.log"
        network = read(archive, "redesigned", network_name)
        deployment["network_probe"] = {
            "postgres": network["postgres:5432"],
            "rabbitmq": network["rabbitmq:5672"],
            "instance_metadata": network["169.254.169.254:80"],
        }
        integration_name = "integration-20261207T132945/integration.private.log"
        data = archive.extractfile(integration_name).read()
        sources.append(
            {"archive": "redesigned", "member": integration_name, "sha256": digest(data)}
        )
        match = re.search(rb"(\d+) passed, (\d+) warnings in ([\d.]+)s", data)
        assert match
        deployment["integration"] = {
            "passed": int(match[1]),
            "warnings": int(match[2]),
            "seconds": float(match[3]),
        }
        write("deployment-checks.json", deployment)

        # Retain failure/correction coverage without free-form errors or host bindings.
        outcomes = []
        for name in sorted(archive.getnames()):
            if name.startswith("recovery/") and name.endswith("/state.json"):
                state = read(archive, "redesigned", name)
                row = select(
                    state, "id stage passed cleanup_verified started_at finished_at verified_tasks"
                )
                row["scenario"] = state["options"]["scenario"]
                row["selected_for_report"] = state["id"] in RUNS.values()
                row["source_member"] = name
                row["stages"] = [select(event, "at stage") for event in state.get("events", [])]
                outcomes.append(row)
        write("recovery-outcomes.json", outcomes)

    folder = ROOT / "artifacts/aws-rebuild-20261206/browser-ui-final"
    csv_data = (folder / "ui-annual.csv").read_bytes()
    browser_data = (folder / "ui-browser-evidence.json").read_bytes()
    browser = json.loads(browser_data)
    assert digest(csv_data) == browser["checksum"]
    rows = list(csv.DictReader(io.StringIO(csv_data.decode("utf-8-sig"))))
    assert len(rows) == 738
    # This download contains the synthetic fixture's fictional work history only.
    (OUT / "browser-export.csv").write_bytes(csv_data)
    outputs.append(
        {"path": "browser-export.csv", "sha256": digest(csv_data), "bytes": len(csv_data)}
    )
    sources.extend(
        [
            {"local_source": "browser-ui-final/ui-annual.csv", "sha256": digest(csv_data)},
            {
                "local_source": "browser-ui-final/ui-browser-evidence.json",
                "sha256": digest(browser_data),
            },
        ]
    )
    write(
        "browser-check.json",
        {
            "rows": len(rows),
            "sha256": digest(csv_data),
            "recorded_checksum": browser["checksum"],
            "status": browser["second"]["status"],
            "tasks": [
                select(task, "id status completed_at row_count checksum")
                for task in browser["second"]["tasks"]
            ],
        },
    )

    for name in ("elasticity.png", "earlier_comparison.png"):
        data = (ROOT / "artifacts/report-ten-page-20261210/figures" / name).read_bytes()
        (OUT / name).write_bytes(data)
        outputs.append({"path": name, "sha256": digest(data), "bytes": len(data)})
    manifest = {
        "schema_version": 1,
        "collected": "December 1, 6 and 7, 2026",
        "exported": "December 10, 2026",
        "archives": archives,
        "projection": "Explicit field allowlists; credentials, endpoints, host IDs, user IDs, free-form logs and controller secrets excluded. Node names replaced by role aliases. CSV contains fictional fixture data.",
        "sources": sources,
        "files": outputs,
    }
    (OUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {"public_files": len(outputs) + 1, "source_records": len(sources), "folder": str(OUT)}
        )
    )


if __name__ == "__main__":
    main()

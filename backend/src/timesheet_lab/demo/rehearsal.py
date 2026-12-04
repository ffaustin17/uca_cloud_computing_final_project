"""Local operator acceptance harness; capacity changes are explicitly manual.

The ordinary controller supplies authenticated arrivals and independent artifact
verification. This harness allocates only the named Compose project's consumers,
retains failed trials, and measures identical business recipes over equal windows.
It never implements an autoscaler or changes application transaction boundaries.
"""

import argparse
import hashlib
import json
import math
import subprocess
import time
from datetime import datetime
from pathlib import Path

import httpx
from pydantic import model_validator

from .data_cli import read_private, save_private
from .fixtures import build_persona, export_choice
from .observe import ObserverConfig
from .recovery import ROOT, Control, Docker, ownership

OFFSETS = {"alice": 0, "bob": 2, "charlie": 4}
QUERIES = {
    "cpu_cores": 'max(lab_demo_observed{kind="cpu_cores"})',
    "memory_bytes": 'max(lab_demo_observed{kind="memory_bytes"})',
    "running_workers": 'max(lab_demo_observed{kind="running_workers"})',
    "connected_consumers": 'rabbitmq_detailed_queue_consumers{queue="exports"}',
    "busy_workers": 'sum(lab_worker_busy{app="worker"})',
    "ready_messages": 'rabbitmq_detailed_queue_messages_ready{queue="exports"}',
    "unacknowledged_messages": 'rabbitmq_detailed_queue_messages_unacked{queue="exports"}',
    "outbox_pending": 'max(lab_demo_observed{kind="outbox_pending"})',
    "database_age": 'time() - max(lab_demo_source_timestamp_seconds{source="database"})',
    "process_cpu_seconds": 'process_cpu_seconds_total{app="worker"}',
}


class RehearsalConfig(ObserverConfig):
    compose_env_file: Path
    compose_override: Path
    prometheus_url: str = "http://127.0.0.1:49090"

    @model_validator(mode="after")
    def rehearsal_paths(self):
        from urllib.parse import urlsplit

        url = urlsplit(self.prometheus_url)
        if (
            url.scheme not in ("http", "https")
            or url.hostname not in ("localhost", "127.0.0.1", "::1")
            or url.username
            or url.query
            or url.fragment
        ):
            raise ValueError("Use a credential-free loopback Prometheus URL")
        for field in ("compose_env_file", "compose_override"):
            path = (ROOT / getattr(self, field)).resolve()
            if not path.is_relative_to(ROOT / "artifacts") or not path.is_file():
                raise ValueError("Use existing private Compose files under artifacts")
            setattr(self, field, path)
        return self


def wait(check, seconds=30):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        time.sleep(0.5)
    raise TimeoutError("Local rehearsal checkpoint timed out; accepted work is retained")


def workload_plan(seed):
    """Six exports per owner: one full five-separate/one-consolidated cycle."""
    people = {key: build_persona(key, seed) for key in OFFSETS}
    return [
        {
            "persona": key,
            "offset_seconds": index * 3 + order,
            "choice": export_choice(people[key], OFFSETS[key] + index),
        }
        for index in range(6)
        for order, key in enumerate(OFFSETS)
    ]


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def summarize_samples(values, start, end, max_gap=3):
    """Integrate only finite adjacent samples with bounded gaps; never fill edges."""
    points = sorted(
        (float(t), float(v))
        for t, v in values
        if start <= float(t) <= end and math.isfinite(float(v))
    )
    integral, covered = 0.0, 0.0
    for (a, x), (b, y) in zip(points, points[1:]):
        if 0 < b - a <= max_gap:
            integral += (x + y) / 2 * (b - a)
            covered += b - a
    return {
        "samples": len(points),
        "coverage_seconds": covered,
        "coverage_fraction": covered / (end - start),
        "partial_integral": integral,
        "min": min((v for _, v in points), default=None),
        "max": max((v for _, v in points), default=None),
        "largest_gap_seconds": max((b[0] - a[0] for a, b in zip(points, points[1:])), default=None),
    }


def counter_window(values, timestamps, start, end):
    """Use actual scrape times, excluding samples outside the common window."""
    source_times = {float(at): float(value) for at, value in timestamps}
    samples = {}
    for evaluated_at, value in values:
        measured_at = source_times[float(evaluated_at)]
        if start <= measured_at <= end and math.isfinite(float(value)):
            samples[measured_at] = float(value)
    points = sorted(samples.items())
    if len(points) < 2 or any(b[1] < a[1] for a, b in zip(points, points[1:])):
        raise ValueError("Missing worker counter coverage or reset during fixed comparison")
    return {
        "first": points[0][0],
        "last": points[-1][0],
        "cpu_seconds": points[-1][1] - points[0][1],
        "samples": len(points),
        "coverage_seconds": points[-1][0] - points[0][0],
    }


class Lab:
    def __init__(self, config, output):
        self.config, self.output = config, output
        self.docker, self.control = Docker(config.project), Control(config, None)
        self.prometheus = httpx.Client(base_url=config.prometheus_url, timeout=20)
        self.grafana = httpx.Client(
            base_url=config.grafana_url,
            headers={"Authorization": "Bearer " + config.grafana_token_file.read_text().strip()},
            timeout=5,
        )
        self.compose = [
            "docker",
            "compose",
            "--env-file",
            str(config.compose_env_file),
            "-p",
            config.project,
            "-f",
            str(ROOT / "infra/compose.yaml"),
            "-f",
            str(ROOT / "infra/compose.demo.yaml"),
            "-f",
            str(config.compose_override),
            "-f",
            str(ROOT / "infra/compose.monitoring.yaml"),
        ]

    def close(self):
        self.control.close()
        self.prometheus.close()
        self.grafana.close()

    def event(self, kind, **fields):
        event = {"at": time.time(), "kind": kind, **fields}
        with (self.output / "operator-events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event) + "\n")
        print(json.dumps(event), flush=True)
        return event

    def inventory(self, service):
        ids = self.docker.call(
            "ps",
            "-q",
            "--filter",
            "label=com.docker.compose.project=" + self.config.project,
            "--filter",
            "label=com.docker.compose.service=" + service,
        ).split()
        return [self.docker.inspect(identity, service) for identity in ids]

    def sql(self, action, **fields):
        api = self.inventory("api")
        if len(api) != 1:
            raise ValueError("Expected exactly one owned API target")
        return self.docker.db({"api": api[0]}, action, **fields)

    def scalar(self, expression):
        response = self.prometheus.get("/api/v1/query", params={"query": expression})
        response.raise_for_status()
        data = response.json()
        if data["status"] != "success":
            raise ValueError("Prometheus query failed")
        rows = data["data"]["result"]
        return float(rows[0]["value"][1]) if rows else None

    def idle(self):
        status = self.control.get()
        session, pub = status["session"], status["publisher_observation"]
        if status["operation"] or status["fault_active"]:
            raise ValueError("A recovery operation owns the lab")
        return (
            (not session or session["state"] == "Completed")
            and pub
            and pub["using_defaults"]
            and pub["db_ready"]
            and pub["outbox_pending"] == pub["unfinished_tasks"] == 0
            and time.time() - pub["received_at"] < 5
            and abs(time.time() - pub["metrics_at"]) < 5
            and pub["broker"] == "available"
            and abs(time.time() - pub["broker_checked_at"]) < 5
        )

    def scale(self, replicas):
        if replicas not in (1, 2, 4):
            raise ValueError("Manual rehearsal capacity is one, two or four")
        state = self.control.get()
        if state["operation"] or state["fault_active"]:
            raise ValueError("Cannot allocate consumers during recovery ownership")
        self.event("manual_capacity_requested", replicas=replicas)
        result = subprocess.run(
            [
                *self.compose,
                "up",
                "-d",
                "--no-deps",
                "--no-build",
                "--scale",
                f"worker={replicas}",
                "worker",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=90,
        )
        if result.returncode:
            raise RuntimeError("Owned Compose allocation failed; inspect retained lab")
        wait(lambda: len(self.inventory("worker")) == replicas, 30)
        wait(
            lambda: (
                self.scalar('sum(rabbitmq_detailed_queue_consumers{queue="exports"})') == replicas
            ),
            40,
        )
        workers = []
        for worker in self.inventory("worker"):
            limits = json.loads(
                self.docker.call("inspect", "--format", "{{json .HostConfig}}", worker["id"])
            )
            model = json.loads(
                self.docker.call(
                    "exec",
                    "-i",
                    worker["id"],
                    "python",
                    "-m",
                    "timesheet_lab.demo.operator_db",
                    body={"action": "work_config"},
                )
            )
            workers.append(
                {
                    **worker,
                    "cpu_nanos": limits["NanoCpus"],
                    "memory_limit": limits["Memory"],
                    "model": model,
                }
            )
        identities = {
            (w["image"], w["cpu_nanos"], w["memory_limit"], digest(w["model"])) for w in workers
        }
        if len(identities) != 1 or workers[0]["cpu_nanos"] != 500_000_000:
            raise ValueError("Consumer images/resources/model differ")
        observed = self.event("manual_capacity_observed", replicas=replicas, workers=workers)
        response = self.grafana.post(
            "/api/annotations",
            json={
                "dashboardUID": "timesheet-demo",
                "time": round(observed["at"] * 1000),
                "text": f"Manual Compose allocation observed: {replicas} consumer(s)",
                "tags": ["lab-demo", "capacity-manual"],
            },
        )
        response.raise_for_status()
        return workers

    def metrics(self, start, end, folder):
        raw, summary = {}, {}
        for name, query in QUERIES.items():
            response = self.prometheus.get(
                "/api/v1/query_range",
                params={
                    "query": query,
                    "start": start,
                    "end": end,
                    "step": 2,
                },
            )
            response.raise_for_status()
            raw[name] = response.json()
            if raw[name]["status"] != "success":
                raise ValueError("Range query failed")
            series = raw[name]["data"]["result"]
            if name == "process_cpu_seconds":
                # Fixed capacity excludes restarts; require per-series monotonic
                # counters and retain first/last scrape coverage independently.
                stamps = self.prometheus.get(
                    "/api/v1/query_range",
                    params={
                        "query": "timestamp(" + query + ")",
                        "start": start,
                        "end": end,
                        "step": 2,
                    },
                )
                stamps.raise_for_status()
                raw[name + "_sample_timestamps"] = stamps.json()
                if stamps.json()["status"] != "success":
                    raise ValueError("Counter timestamp query failed")
                source_times = {
                    r["metric"]["instance"]: r["values"] for r in stamps.json()["data"]["result"]
                }
                deltas = []
                for row in series:
                    instance = row["metric"]["instance"]
                    deltas.append(
                        {
                            "instance": instance,
                            **counter_window(row["values"], source_times[instance], start, end),
                        }
                    )
                summary[name] = {
                    "series": deltas,
                    "partial_cpu_seconds": sum(d["cpu_seconds"] for d in deltas),
                }
            else:
                if len(series) > 1:
                    raise ValueError("Expected one aggregate observation series")
                summary[name] = summarize_samples(series[0]["values"] if series else [], start, end)
        save_private(
            folder / "metrics.json",
            {"start": start, "end": end, "step_seconds": 2, "raw": raw, "summary": summary},
        )
        return summary

    def trial(self, replicas, repeat, window):
        folder = self.output / f"fixed-{replicas}-repeat-{repeat}"
        folder.mkdir()
        wait(self.idle)
        workers = self.scale(replicas)
        # Startup/config exec overhead occurs before the measured window.
        time.sleep(8)
        fixture = read_private(self.config.fixture_file)
        plan = workload_plan(fixture["seed"])
        result = {
            "passed": False,
            "replicas": replicas,
            "repeat": repeat,
            "manual_allocation": True,
            "window_seconds": window,
            "plan": plan,
            "plan_sha256": digest(plan),
            "workers": workers,
        }
        started = time.time()
        try:
            self.control.change(
                "start",
                profile="burst",
                duration_seconds=90,
                max_requests=18,
                max_outstanding_tasks=100,
                drain_timeout_seconds=300,
            )
            result["load_started_at"] = started
            deadline = time.monotonic() + window
            terminal_at = None
            while time.monotonic() < deadline:
                status = self.control.get()
                session = status["session"]
                if session["state"] == "Failed":
                    raise ValueError("Accepted workload failed; inspect controller evidence")
                if session["state"] == "Completed" and terminal_at is None:
                    terminal_at = time.time()
                time.sleep(min(1, max(0, deadline - time.monotonic())))
            evidence = self.control.get("evidence")
            save_private(folder / "controller-evidence.json", evidence)
            session = evidence["session"]
            if session["state"] != "Completed" or terminal_at is None:
                raise TimeoutError("Work exceeded the common observation window")
            requests = session["requests"]
            actual = [{"persona": row["persona"], "choice": row["choice"]} for row in requests]
            if actual != [{"persona": row["persona"], "choice": row["choice"]} for row in plan]:
                raise ValueError("Actual workload differs from frozen replay plan")
            planned_start = requests[0]["planned_at"]
            deviations = [
                abs(row["planned_at"] - planned_start - p["offset_seconds"])
                for row, p in zip(requests, plan)
            ]
            if (
                max(deviations) > 0.05
                or session["missed_arrivals"]
                or session["observation_errors"]
            ):
                raise ValueError("Arrival schedule/observation differs; retain failed comparison")
            database = self.sql("inspect", request_ids=[r["request_id"] for r in requests])
            save_private(folder / "database.json", database)
            verified = [v for row in requests for v in row["verified"]]
            total = sum(row["expected_tasks"] for row in requests)
            if (
                len(verified) != total
                or len(database["results"]) != total
                or not all(r["checksum_valid"] for r in database["results"])
            ):
                raise ValueError("Unique saved results or independent checks differ")
            latencies = sorted(
                datetime.fromisoformat(v["completed_at"]).timestamp()
                - datetime.fromisoformat(row["accepted_at"]).timestamp()
                for row in requests
                for v in row["verified"]
            )
            last_commit = max(
                datetime.fromisoformat(v["completed_at"]).timestamp() for v in verified
            )
            first_accept = min(
                datetime.fromisoformat(row["accepted_at"]).timestamp() for row in requests
            )
            metrics = self.metrics(started, started + window, folder)
            if len(metrics["process_cpu_seconds"]["series"]) != replicas:
                raise ValueError("Worker process resource coverage differs from allocated capacity")
            result.update(
                passed=True,
                requests=len(requests),
                tasks=total,
                completion_seconds=last_commit - first_accept,
                throughput_tasks_per_second=total / (last_commit - first_accept),
                p95_latency_seconds=latencies[math.ceil(0.95 * len(latencies)) - 1],
                admission_span_seconds=max(r["submitted_at"] for r in requests)
                - min(r["submitted_at"] for r in requests),
                max_submission_lateness_seconds=max(
                    r["submitted_at"] - r["planned_at"] for r in requests
                ),
                terminal_observed_at=terminal_at,
                worker_seconds_allocated=replicas * window,
                metrics=metrics,
            )
        except Exception as exc:
            result["error_type"] = type(exc).__name__
            raise
        finally:
            result["finished_at"] = time.time()
            save_private(folder / "summary.json", result)
        self.event(
            "fixed_trial_verified",
            replicas=replicas,
            repeat=repeat,
            tasks=result["tasks"],
            completion_seconds=result["completion_seconds"],
        )
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--window-seconds", type=int, default=150, choices=range(60, 301))
    parser.add_argument("--repeats", type=int, default=3, choices=range(1, 4))
    parser.add_argument("--workers", type=int, nargs="+", choices=[1, 2, 4], default=[1, 2, 4])
    args = parser.parse_args()
    config = RehearsalConfig(**read_private(args.config))
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "artifacts") or output.exists():
        parser.error("Use a fresh output directory under ignored artifacts")
    output.mkdir(parents=True)
    report = {"passed": False, "cleanup_verified": False, "results": []}
    lab = Lab(config, output)
    try:
        with ownership(config.run_directory / (config.project + ".lock")):
            # Refuse remote Docker contexts and an unhealthy original baseline.
            lab.docker.baseline()
            try:
                for repeat in range(1, args.repeats + 1):
                    for capacity in args.workers:
                        report["results"].append(lab.trial(capacity, repeat, args.window_seconds))
                report["passed"] = True
            finally:
                state = lab.control.get()
                if state["session"] and state["session"]["state"] not in ("Completed", "Failed"):
                    lab.control.change("drain")
                    wait(lab.idle, 300)
                lab.scale(1)
                report["cleanup_verified"] = bool(lab.idle())
    except Exception as exc:
        report.update(passed=False, error_type=type(exc).__name__)
        raise
    finally:
        save_private(output / "summary.json", report)
        lab.close()


if __name__ == "__main__":
    main()

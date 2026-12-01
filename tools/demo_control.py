"""Operator preflight, recovery reset and browser forwarding for this K3s lab."""

import argparse
import json
import signal
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from kubernetes_demo_support import acquire_demo_lock, interrupt, restore_baseline

KUBE = ["/usr/local/bin/k3s", "kubectl", "-n", "timesheet-lab"]


def command(*values, check=True):
    response = subprocess.run([*KUBE, *values], capture_output=True, text=True)
    if check and response.returncode:
        raise RuntimeError(f"kubectl {' '.join(values[:3])} failed: {response.stderr.strip()}")
    return response


def database_counts():
    script = """
import json
from sqlalchemy import func, select
from timesheet_lab.shared.db import Session
from timesheet_lab.shared.models import ExportResult, ExportTask, OutboxMessage
with Session() as session:
    print(json.dumps({
        'results':session.scalar(select(func.count()).select_from(ExportResult)),
        'unfinished_tasks':session.scalar(select(func.count()).select_from(ExportTask).where(ExportTask.status.in_(['pending','processing']))),
        'pending_outbox':session.scalar(select(func.count()).select_from(OutboxMessage).where(OutboxMessage.published_at.is_(None)))
    }))
"""
    response = subprocess.run([*KUBE, "exec", "-i", "deployment/api", "--", "python", "-"],
                              input=script, capture_output=True, text=True)
    if response.returncode:
        raise RuntimeError("Cannot inspect application counts; database/API may not be ready")
    return json.loads(response.stdout)


def status(minimum_minutes):
    nodes = json.loads(command("get", "nodes", "-o", "json").stdout)["items"]
    deployments = json.loads(command("get", "deployments", "-o", "json").stdout)["items"]
    stateful = json.loads(command("get", "statefulsets", "-o", "json").stdout)["items"]
    volumes = json.loads(command("get", "pvc", "-o", "json").stdout)["items"]
    api = json.loads(command("get", "apiservice", "v1beta1.external.metrics.k8s.io", "-o", "json").stdout)
    autoscalers = json.loads(command("get", "scaledobjects,hpa", "-o", "json").stdout)["items"]
    uptime = float(Path("/proc/uptime").read_text().split()[0])
    remaining = max(0, 7200 - uptime)
    deadline = datetime.now(UTC) + timedelta(seconds=remaining)
    timer = subprocess.run(["systemctl", "is-active", "lab-session-stop.timer"], capture_output=True, text=True)
    worker = next(item for item in deployments if item["metadata"]["name"] == "worker")
    overrides = worker["spec"]["template"]["spec"]["containers"][0].get("env", [])
    counts = database_counts()
    checks = {
        "two_nodes_ready": len(nodes) == 2 and all(any(c["type"] == "Ready" and c["status"] == "True" for c in n["status"]["conditions"]) for n in nodes),
        "all_deployments_available": all(d.get("status", {}).get("availableReplicas", 0) >= d["spec"].get("replicas", 1) for d in deployments),
        "both_stateful_services_ready": len(stateful) == 2 and all(s.get("status", {}).get("readyReplicas") == 1 for s in stateful),
        "both_pvcs_bound": len(volumes) == 2 and all(v["status"]["phase"] == "Bound" for v in volumes),
        "external_metrics_available": any(c["type"] == "Available" and c["status"] == "True" for c in api["status"]["conditions"]),
        "fixed_one_without_autoscaler": not autoscalers and worker["spec"]["replicas"] == 1,
        "no_synthetic_override": not any(e["name"] == "WORK_DELAY_SECONDS" for e in overrides),
        "no_unfinished_work": counts["unfinished_tasks"] == 0 and counts["pending_outbox"] == 0,
        "timer_active_and_enough_time": timer.returncode == 0 and remaining >= minimum_minutes * 60,
    }
    report = {"ready": all(checks.values()), "checks": checks, "database": counts,
              "infrastructure_shutdown_central": deadline.astimezone(ZoneInfo("America/Chicago")).isoformat(),
              "infrastructure_minutes_remaining": round(remaining / 60, 1)}
    print(json.dumps(report, indent=2))
    return report["ready"]


def serve():
    """Keep GUI listeners separate from each helper's private random listener."""
    processes, streams = [], []
    try:
        for service, local, remote in (("frontend", 18080, 80), ("grafana", 13000, 3000), ("prometheus", 19090, 9090)):
            stream = Path(f"/tmp/timesheet-{service}-forward.log").open("w")
            process = subprocess.Popen([*KUBE, "port-forward", f"service/{service}", f"{local}:{remote}", "--address=127.0.0.1"],
                                       stdout=stream, stderr=subprocess.STDOUT)
            processes.append(process)
            streams.append(stream)
        time.sleep(2)
        if any(p.poll() is not None for p in processes):
            raise RuntimeError("A browser port is already occupied or forwarding failed; inspect /tmp/timesheet-*-forward.log")
        print("Browser forwarding ready. Keep this terminal open; Ctrl+C closes these forwards only.", flush=True)
        print("Application http://127.0.0.1:18080 | Grafana http://127.0.0.1:13000 | Prometheus http://127.0.0.1:19090", flush=True)
        while all(p.poll() is None for p in processes):
            time.sleep(1)
        raise RuntimeError("A browser forward ended; reconnect Serve after checking service readiness")
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            process.wait(timeout=10)
        for stream in streams:
            stream.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "reset", "serve"])
    parser.add_argument("--minimum-minutes", type=int, default=20)
    args = parser.parse_args()
    for name in ("SIGTERM", "SIGHUP"):
        signal.signal(getattr(signal, name), interrupt)
    if args.action == "serve":
        try:
            serve()
        except KeyboardInterrupt:
            print("Browser forwarding closed.", flush=True)
    elif args.action == "reset":
        with acquire_demo_lock():
            if not restore_baseline(command):
                raise RuntimeError("Baseline restoration failed; inspect broker/worker/controller state")
            for _ in range(60):
                if database_counts()["unfinished_tasks"] == 0:
                    break
                time.sleep(1)
            if not status(args.minimum_minutes):
                raise RuntimeError("Baseline restored but preflight still has failures")
    elif not status(args.minimum_minutes):
        raise SystemExit("Preflight failed: fix the listed checks before presenting")


if __name__ == "__main__":
    main()

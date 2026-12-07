"""Readiness and bounded worker-mode changes for the private three-node demo."""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend/src"))

import httpx  # noqa: E402
from kubernetes_operator import Kubernetes  # noqa: E402
from timesheet_lab.demo.recovery import Control, load, ownership  # noqa: E402

PRIVATE = ROOT / "artifacts/cloud"


def report(adapter, control):
    nodes = adapter.json("get", "nodes")["items"]
    deployments = adapter.json("get", "deployments")["items"]
    stateful = adapter.json("get", "statefulsets")["items"]
    volumes = adapter.json("get", "pvc")["items"]
    state = control.get()
    counts = adapter.db({"api": {"id": adapter.scope["workloads"]["api"]["uid"]}}, "inspect")
    worker = next(item for item in deployments if item["metadata"]["name"] == "worker")
    autoscalers = adapter.json("get", "scaledobjects,hpa")["items"]
    remaining = max(0, 7200 - float(Path("/proc/uptime").read_text().split()[0]))
    timer = subprocess.run(["systemctl", "is-active", "--quiet", "lab-session-stop.timer"]).returncode == 0
    external = adapter.json("get", "apiservice", "v1beta1.external.metrics.k8s.io")
    observer = json.loads((PRIVATE / "observer-state.json").read_text()) if (PRIVATE / "observer-state.json").exists() else {}
    checks = {
        "three_nodes_ready": len(nodes) == 3 and all(any(row["type"] == "Ready" and row["status"] == "True"
                                                       for row in node["status"]["conditions"]) for node in nodes),
        "deployments_available": all(item.get("status", {}).get("availableReplicas", 0) >= item["spec"].get("replicas", 1)
                                     for item in deployments),
        "stateful_services_ready": len(stateful) == 2 and all(item.get("status", {}).get("readyReplicas") == 1 for item in stateful),
        "three_pvcs_bound": len(volumes) == 3 and all(item["status"]["phase"] == "Bound" for item in volumes),
        "external_metrics_available": any(row["type"] == "Available" and row["status"] == "True"
                                          for row in external["status"]["conditions"]),
        "controller_ready": httpx.get("http://127.0.0.1:19010/healthz", timeout=5).status_code == 200,
        "grafana_ready": httpx.get("http://127.0.0.1:13000/api/health", timeout=5).status_code == 200,
        "observer_fresh": time.time() - observer.get("observed_at", 0) < 15 and not observer.get("error_type"),
        "observer_sources_healthy": not observer.get("source_errors"),
        "observer_annotations_healthy": observer.get("annotations_ok") is True,
        "timer_active_and_time_available": timer and remaining >= 20 * 60,
    }
    session = state.get("session")
    idle = (not session or session["state"] in ("Completed", "Failed")) and not state.get("operation")
    baseline = idle and counts["global_unfinished"] == counts["global_unpublished"] == 0 and not autoscalers and worker["spec"]["replicas"] == 1
    return {"ready": all(checks.values()), "checks": checks, "idle_fixed_one_baseline": baseline,
            "unfinished_tasks": counts["global_unfinished"], "unpublished_intents": counts["global_unpublished"],
            "desired_workers": worker["spec"]["replicas"], "ready_workers": worker.get("status", {}).get("readyReplicas", 0),
            "autoscaling": bool(autoscalers), "session_state": session["state"] if session else None,
            "shutdown_central": (datetime.now(UTC) + timedelta(seconds=remaining)).astimezone(ZoneInfo("America/Chicago")).isoformat(),
            "infrastructure_minutes_remaining": round(remaining / 60, 1)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("status", "automatic", "fixed-one"))
    args = parser.parse_args()
    os.environ.setdefault("TIMESHEET_KUBE_SCOPE_FILE", str(PRIVATE / "cluster-scope.json"))
    config = load(PRIVATE / "recovery.json")
    adapter, control = Kubernetes(config.project), Control(config, None)
    try:
        if args.action == "status":
            result = report(adapter, control)
            print(json.dumps(result, indent=2))
            return
        with ownership(config.run_directory / (config.project + ".lock")):
            state = control.get()
            session = state.get("session")
            counts = adapter.db({"api": {"id": adapter.scope["workloads"]["api"]["uid"]}}, "inspect")
            if state.get("operation") or (session and session["state"] not in ("Completed", "Failed")) or counts["global_unfinished"] or counts["global_unpublished"]:
                raise ValueError("Finish recovery/traffic and drain accepted work before changing allocation mode")
            adapter.workload("worker")
            if args.action == "automatic":
                source = json.loads(Path("/opt/timesheet/releases/gate7-r4/bundle/kubernetes/demo-autoscale.json").read_text())
                objects = [item for item in source["items"] if item["kind"] in ("ScaledObject", "TriggerAuthentication")]
                if len(objects) != 2:
                    raise ValueError("Unexpected autoscaling objects")
                adapter.run("apply", "-f", "-", body=json.dumps({"apiVersion": "v1", "kind": "List", "items": objects}))
                print(json.dumps({"autoscaling": True, "minimum": 1, "maximum": 4, "target_outstanding_per_worker": 5}))
            else:
                adapter.run("delete", "scaledobject/export-workers", "triggerauthentication/rabbitmq-scaler", "--ignore-not-found=true")
                for _ in range(60):
                    hpas = adapter.json("get", "hpa")["items"]
                    if not hpas:
                        break
                    time.sleep(.5)
                else:
                    raise RuntimeError("Owned HPA has not disappeared")
                adapter.run("scale", "deployment/worker", "--replicas=1")
                adapter.run("rollout", "status", "deployment/worker", "--timeout=180s", timeout=190)
                print(json.dumps({"autoscaling": False, "workers": 1}))
    finally:
        control.close()


if __name__ == "__main__":
    main()

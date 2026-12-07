"""Exercise real cloud exports, independent recovery and KEDA response; save raw evidence."""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend/src"))

import httpx  # noqa: E402
from kubernetes_operator import Kubernetes  # noqa: E402
from timesheet_lab.demo.data_cli import read_private, save_private  # noqa: E402
from timesheet_lab.demo.recovery import Control, load  # noqa: E402

PRIVATE = ROOT / "artifacts/cloud"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("api", "recovery", "scaling", "queries"))
    parser.add_argument("--scenario", choices=("publisher", "broker", "worker"))
    args = parser.parse_args()
    os.environ.setdefault("TIMESHEET_KUBE_SCOPE_FILE", str(PRIVATE / "cluster-scope.json"))
    os.environ["PYTHONPATH"] = str(ROOT / "backend/src")
    output = PRIVATE / "acceptance" / (datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + args.action + ("-" + args.scenario if args.scenario else ""))
    output.mkdir(parents=True, exist_ok=False)
    config = load(PRIVATE / "recovery.json")
    control, kube = Control(config, None), Kubernetes(config.project)
    evidence = {"started_at": datetime.now(UTC).isoformat(), "environment": "three-node K3s on EC2",
                "action": args.action, "scenario": args.scenario, "passed": False, "samples": []}

    def checkpoint():
        save_private(output / "summary.json", evidence)

    def sample(label):
        worker = kube.workload("worker")
        state = control.get()
        observation = {"at": time.time(), "label": label, "desired": worker["spec"]["replicas"],
                       "ready": worker.get("status", {}).get("readyReplicas", 0),
                       "controller": state, "observer": read_private(PRIVATE / "observer-state.json")}
        evidence["samples"].append(observation)
        checkpoint()
        return observation

    def wait(check, seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            value = check()
            if value:
                return value
            time.sleep(2)
        raise TimeoutError("Cloud acceptance condition did not become true")

    def guardian(action, *extra):
        result = subprocess.run([sys.executable, str(ROOT / "tools/cloud_demo.py"), "recovery", action,
                                 "--config", str(PRIVATE / "recovery.json"), *extra],
                                capture_output=True, text=True)
        (output / (action + ".private.log")).write_text(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError("Remote recovery command failed; inspect private acceptance log")
        return json.loads(result.stdout)

    try:
        if args.action == "api":
            expected = read_private(PRIVATE / "installed-release.json")
            for url in ("http://127.0.0.1:18080/api/version", "http://127.0.0.1:18080/version.json"):
                identity = httpx.get(url, timeout=10).json()
                assert all(identity[key] == expected[key] for key in ("release", "source_revision"))
            result = subprocess.run([sys.executable, "-m", "timesheet_lab.demo.data_cli", "verify",
                                     "--state-file", str(PRIVATE / "fixture.json"), "--base-url", config.api_url,
                                     "--namespace", "release_demo",
                                     "--period", "month", "--output", str(output / "api-oracle.json")],
                                    cwd=ROOT, capture_output=True, text=True)
            (output / "api.private.log").write_text(result.stdout + result.stderr)
            assert result.returncode == 0
            evidence["api_oracle"] = read_private(output / "api-oracle.json")
        elif args.action == "recovery":
            if not args.scenario:
                parser.error("Recovery requires --scenario")
            hold = 60 if args.scenario == "worker" else 30
            started = guardian("start", "--scenario", args.scenario, "--requests", "8", "--hold-seconds", str(hold))
            run_id = started["run_id"]
            evidence["run_id"] = run_id
            state_path = config.run_directory / run_id / "state.json"
            try:
                final = wait(lambda: state if (state := read_private(state_path))["stage"] in ("Completed", "Failed", "CleanupFailed", "Rejected") else (sample("recovery") and None), 420)
                evidence["guardian_result"] = final
                assert final.get("passed") and final.get("cleanup_verified"), final.get("stage")
            finally:
                state = read_private(state_path)
                if state["stage"] not in ("Completed", "Failed", "Rejected"):
                    # A terminal guardian no longer observes restore.request.
                    # Cleanup replay retains the same claim and kernel lock;
                    # it cannot repeat the fault or overlap a live guardian.
                    action = "recover" if state["stage"] == "CleanupFailed" else "restore"
                    guardian(action, "--run-id", run_id)
                    wait(lambda: read_private(state_path).get("cleanup_verified"), 360)
        elif args.action == "scaling":
            subprocess.run([sys.executable, str(ROOT / "tools/cloud_runtime.py"), "automatic"], check=True, capture_output=True)
            control.change("start", profile="normal", duration_seconds=600, max_requests=160, max_outstanding_tasks=200)
            try:
                for label, profile, seconds in (("normal", None, 30), ("burst", "burst", 60), ("normal-return", "normal", 180)):
                    if profile:
                        control.change("traffic", profile=profile)
                    deadline = time.monotonic() + seconds
                    while time.monotonic() < deadline:
                        row = sample(label)
                        if label == "normal-return" and row["ready"] == row["desired"] == 1 and any(s["ready"] == 4 for s in evidence["samples"]):
                            break
                        time.sleep(3)
                assert any(row["ready"] == 4 for row in evidence["samples"]), "Four Ready worker pods were not observed"
                assert evidence["samples"][-1]["ready"] == evidence["samples"][-1]["desired"] == 1, "Scale-in to one was not observed"
            finally:
                control.change("drain")
                wait(lambda: control.get()["session"]["state"] in ("Completed", "Failed"), 420)
                evidence["controller_evidence"] = control.get("evidence")
                subprocess.run([sys.executable, str(ROOT / "tools/cloud_runtime.py"), "fixed-one"], check=True, capture_output=True)
            assert control.get()["session"]["state"] == "Completed"
            evidence["observed_ready_counts"] = sorted({row["ready"] for row in evidence["samples"]})
            evidence["interpretation"] = "Disclosed rows-v1 service-time model; real KEDA decisions, not CPU-throughput evidence"
        else:
            control.change("window", duration_seconds=300)
            view_id = control.get()["view"]["id"]

            def current_observer_ready():
                observer = sample("query-audit")["observer"]
                return (observer.get("view_id") == view_id
                        and observer.get("source_errors") == []
                        and not observer.get("error_type")
                        and observer.get("annotations_ok") is True
                        and time.time() - observer.get("observed_at", 0) < 10)

            wait(current_observer_ready, 30)
            dashboard = read_private(PRIVATE / "cloud-demo-dashboard.json")
            results = []
            for panel in dashboard["panels"]:
                for target in panel.get("targets", []):
                    response = httpx.get("http://127.0.0.1:19090/api/v1/query", params={"query": target["expr"]}, timeout=15)
                    response.raise_for_status()
                    value = response.json()
                    assert value["status"] == "success"
                    if (target["expr"].startswith("kube_deployment_")
                            or panel["title"] in ("Worker CPU", "Worker memory", "RabbitMQ work queue",
                                                   "Publisher scrape", "Broker scrape", "Controller scrape")):
                        assert value["data"]["result"], f"{panel['title']} has no observed series"
                    results.append({"panel": panel["title"], "query": target["expr"], "response": value})
            evidence["query_results"] = results
            observer = read_private(PRIVATE / "observer-state.json")
            assert not observer.get("error_type") and not observer.get("source_errors")
            assert observer.get("annotations_ok")
        evidence["passed"] = True
    except Exception as exc:
        evidence["error_type"] = type(exc).__name__
        raise
    finally:
        evidence["finished_at"] = datetime.now(UTC).isoformat()
        checkpoint()
        control.close()
    print(json.dumps({"passed": True, "action": args.action, "scenario": args.scenario, "evidence": str(output)}))


if __name__ == "__main__":
    main()

"""Fixed/automatic worker checks with disclosed two-second synthetic delay.

Run on the infrastructure node with no overlapping work or autoscaler. Empty-job
exports test controller behavior and concurrency, not CPU throughput. Raw samples
and request IDs are retained; finally restores fixed-one and removes the delay.
"""

import argparse
import hashlib
import json
import secrets
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

from demo_control import database_counts
from kubernetes_demo_support import announce, prepare_run, restore_baseline, start_forward
from verify_kubernetes_recovery import timestamp, wait_for


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=["automatic", "fixed-one", "fixed-two"], default="automatic")
    parser.add_argument("--prometheus-url", default="http://127.0.0.1:19090")
    args = parser.parse_args()
    lock, args.output = prepare_run(args.output, "scaling")
    kube = ["/usr/local/bin/k3s", "kubectl", "-n", "timesheet-lab"]

    def command(*values, check=True):
        result = subprocess.run([*kube, *values], capture_output=True, text=True)
        if check and result.returncode:
            raise RuntimeError(f"kubectl {' '.join(values[:3])} failed: {result.stderr.strip()}")
        return result

    command("get", "node", "timesheet-infrastructure")
    existing = command("get", "scaledobject", "export-workers", check=False)
    if existing.returncode == 0 or "NotFound" not in existing.stderr:
        raise RuntimeError("Start from fixed allocation with readable cluster state")
    deployment = json.loads(command("get", "deployment/worker", "-o", "json").stdout)
    container = deployment["spec"]["template"]["spec"]["containers"][0]
    if any(value["name"] == "WORK_DELAY_SECONDS" for value in container.get("env", [])):
        raise RuntimeError("Refusing to overwrite an existing worker delay override")
    counts = database_counts()
    if counts["unfinished_tasks"] or counts["pending_outbox"]:
        raise RuntimeError("Previous work has not drained. Wait or run Reset before a new rehearsal.")
    token = ""

    def api(method, path, payload=None, binary=False):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(base_url + path,
                          None if payload is None else json.dumps(payload).encode(), headers, method=method)
        with urlopen(request, timeout=20) as response:
            data = response.read()
        return data if binary else json.loads(data)

    evidence = {"started_at": timestamp(), "passed": False, "synthetic_delay_seconds": 2, "mode": args.mode,
                "dataset": "four empty jobs; ten separate-mode requests",
                "interpretation": "synthetic latency/concurrency; not CPU-throughput evidence"}
    history = []
    forward, log, base_url = start_forward(kube, args.output)
    try:
        def reachable():
            if forward.poll() is not None:
                raise RuntimeError("Private helper port-forward exited; inspect its saved log")
            try:
                return api("GET", "/health/ready")
            except OSError:
                return None
        wait_for(reachable, 30)
        announce(f"Mode {args.mode}; enabling the disclosed two-second per-task delay")
        command("set", "env", "deployment/worker", "WORK_DELAY_SECONDS=2")
        target_count = 2 if args.mode == "fixed-two" else 1
        command("scale", "deployment/worker", f"--replicas={target_count}")
        command("rollout", "status", "deployment/worker", "--timeout=120s")
        if args.mode == "automatic":
            command("apply", "-k", str(args.repository / "infra/k8s/overlays/ec2-autoscale"))
            command("wait", "scaledobject/export-workers", "--for=condition=Ready", "--timeout=120s")
        username, password = "scalecheck_" + uuid4().hex[:10], secrets.token_urlsafe(32)
        api("POST", "/auth/signup", {"username": username, "email": username + "@example.com", "password": password, "timezone": "UTC"})
        token = api("POST", "/auth/login", {"username": username, "password": password})["access_token"]
        jobs = [api("POST", "/jobs", {"name": f"Empty scaling job {index}"})["id"] for index in range(4)]
        body = {"job_ids": jobs, "start_date": "2026-11-02", "end_date": "2026-11-02"}
        load_started_at = datetime.now(UTC)
        accepted = [api("POST", "/exports", body) for _ in range(10)]
        evidence["load_started_at"] = load_started_at.isoformat()
        evidence["accepted_request_ids"] = [request["id"] for request in accepted]
        evidence["accepted_tasks"] = sum(request["total"] for request in accepted)
        announce(f"Accepted {evidence['accepted_tasks']} tasks; watch queue depth and ready workers")
        observed_two, drained_at = False, None
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            deployment = json.loads(command("get", "deployment/worker", "-o", "json").stdout)
            hpa = json.loads(command("get", "hpa/keda-hpa-export-workers", "-o", "json").stdout) if args.mode == "automatic" else {}
            requests = [api("GET", f"/exports/{request['id']}") for request in accepted]
            assert all(request["status"] != "failed" for request in requests)
            outstanding = sum(request["total"] - request["completed"] for request in requests)
            ready = deployment.get("status", {}).get("readyReplicas", 0)
            if ready == 2 and not observed_two:
                announce("PASS: two worker pods are actually Ready on the existing compute VM")
            observed_two = observed_two or ready == 2
            metrics = {}
            for label, query in {"ready_messages":'sum(rabbitmq_queue_messages_ready{queue="exports"})',
                                 "unacknowledged_messages":'sum(rabbitmq_queue_messages_unacked{queue="exports"})',
                                 "pending_outbox":'lab_outbox_pending{app="publisher"}'}.items():
                try:
                    with urlopen(args.prometheus_url + "/api/v1/query?" + urlencode({"query":query}), timeout=2) as response:
                        metrics[label] = json.load(response)["data"]["result"]
                except OSError:
                    metrics[label] = None  # Missing telemetry stays missing, never becomes zero.
            history.append({"at": timestamp(), "desired": deployment["spec"]["replicas"], "ready": ready,
                            "unique_tasks_outstanding": outstanding, "prometheus":metrics,
                            "hpa_metrics": hpa.get("status", {}).get("currentMetrics", [])})
            if outstanding == 0 and drained_at is None:
                drained_at = timestamp()
                completion = max(datetime.fromisoformat(task["completed_at"]) for request in requests for task in request["tasks"])
                seconds = (completion - load_started_at).total_seconds()
                evidence["completion_seconds"] = seconds
                evidence["throughput_tasks_per_second"] = evidence["accepted_tasks"] / seconds
                announce("All tasks committed; verifying downloads (automatic mode also waits for scale-in)")
                for request in requests:
                    for task in request["tasks"]:
                        data = api("GET", f"/exports/{request['id']}/files/{task['id']}", binary=True)
                        assert hashlib.sha256(data).hexdigest() == task["checksum"]
            if args.mode != "automatic" and drained_at and ready == target_count:
                break
            if args.mode == "automatic" and observed_two and drained_at and ready == 1 and deployment["spec"]["replicas"] == 1:
                break
            time.sleep(2)
        else:
            raise TimeoutError("Did not observe KEDA scale out, drain and return to one")
        evidence.update({"observed_two_ready": observed_two, "drained_at": drained_at,
                         "condition_finished_at": timestamp(), "passed": True})
        if args.mode == "automatic":
            evidence["returned_to_one_at"] = timestamp()
        announce("PASS: workload and controller checks complete; restoring baseline")
    finally:
        announce("Removing the autoscaler/test delay and waiting for fixed-one readiness")
        evidence["restore_requests_succeeded"] = restore_baseline(command)
        evidence["passed"] = evidence["passed"] and evidence["restore_requests_succeeded"]
        forward.terminate()
        forward.wait(timeout=15)
        log.close()
        evidence["finished_at"] = timestamp()
        (args.output / "summary.json").write_text(json.dumps(evidence, indent=2))
        (args.output / "samples.json").write_text(json.dumps(history, indent=2))
        lock.close()
    print(json.dumps(evidence, indent=2))
    if not evidence["passed"]:
        raise RuntimeError("Scaling verification or restoration failed; inspect saved evidence")


if __name__ == "__main__":
    main()

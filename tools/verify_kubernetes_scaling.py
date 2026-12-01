"""Functional KEDA 1->2->1 check with disclosed two-second synthetic delay.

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
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

from verify_kubernetes_recovery import timestamp, wait_for


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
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
    token = ""

    def api(method, path, payload=None, binary=False):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = Request("http://127.0.0.1:18080/api" + path,
                          None if payload is None else json.dumps(payload).encode(), headers, method=method)
        with urlopen(request, timeout=20) as response:
            data = response.read()
        return data if binary else json.loads(data)

    evidence = {"started_at": timestamp(), "passed": False, "synthetic_delay_seconds": 2,
                "dataset": "four empty jobs; ten separate-mode requests; functional controller check only"}
    history = []
    log = (args.output / "frontend-forward.log").open("w")
    forward = subprocess.Popen([*kube, "port-forward", "service/frontend", "18080:80", "--address=127.0.0.1"],
                               stdout=log, stderr=subprocess.STDOUT)
    try:
        def reachable():
            try:
                return api("GET", "/health/ready")
            except OSError:
                return None
        wait_for(reachable, 30)
        command("set", "env", "deployment/worker", "WORK_DELAY_SECONDS=2")
        command("rollout", "status", "deployment/worker", "--timeout=120s")
        command("apply", "-k", str(args.repository / "infra/k8s/overlays/ec2-autoscale"))
        command("wait", "scaledobject/export-workers", "--for=condition=Ready", "--timeout=120s")
        username, password = "scalecheck_" + uuid4().hex[:10], secrets.token_urlsafe(32)
        api("POST", "/auth/signup", {"username": username, "email": username + "@example.com", "password": password, "timezone": "UTC"})
        token = api("POST", "/auth/login", {"username": username, "password": password})["access_token"]
        jobs = [api("POST", "/jobs", {"name": f"Empty scaling job {index}"})["id"] for index in range(4)]
        body = {"job_ids": jobs, "start_date": "2026-11-02", "end_date": "2026-11-02"}
        accepted = [api("POST", "/exports", body) for _ in range(10)]
        evidence["accepted_request_ids"] = [request["id"] for request in accepted]
        evidence["accepted_tasks"] = sum(request["total"] for request in accepted)
        observed_two, drained_at = False, None
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            deployment = json.loads(command("get", "deployment/worker", "-o", "json").stdout)
            hpa = json.loads(command("get", "hpa/keda-hpa-export-workers", "-o", "json").stdout)
            requests = [api("GET", f"/exports/{request['id']}") for request in accepted]
            assert all(request["status"] != "failed" for request in requests)
            outstanding = sum(request["total"] - request["completed"] for request in requests)
            ready = deployment.get("status", {}).get("readyReplicas", 0)
            observed_two = observed_two or ready == 2
            history.append({"at": timestamp(), "desired": deployment["spec"]["replicas"], "ready": ready,
                            "unique_tasks_outstanding": outstanding, "hpa_metrics": hpa.get("status", {}).get("currentMetrics", [])})
            if outstanding == 0 and drained_at is None:
                drained_at = timestamp()
                for request in requests:
                    for task in request["tasks"]:
                        data = api("GET", f"/exports/{request['id']}/files/{task['id']}", binary=True)
                        assert hashlib.sha256(data).hexdigest() == task["checksum"]
            if observed_two and drained_at and ready == 1 and deployment["spec"]["replicas"] == 1:
                break
            time.sleep(2)
        else:
            raise TimeoutError("Did not observe KEDA scale out, drain and return to one")
        evidence.update({"observed_two_ready": observed_two, "drained_at": drained_at,
                         "returned_to_one_at": timestamp(), "passed": True})
    finally:
        restored = [
            command("delete", "-f", str(args.repository / "infra/k8s/scaling"), "--ignore-not-found=true", "--timeout=90s", check=False),
            command("set", "env", "deployment/worker", "WORK_DELAY_SECONDS-", check=False),
            command("apply", "-k", str(args.repository / "infra/k8s/overlays/ec2-static-one"), check=False),
        ]
        evidence["restore_requests_succeeded"] = all(result.returncode == 0 for result in restored)
        evidence["passed"] = evidence["passed"] and evidence["restore_requests_succeeded"]
        forward.terminate()
        forward.wait(timeout=15)
        log.close()
        evidence["finished_at"] = timestamp()
        (args.output / "summary.json").write_text(json.dumps(evidence, indent=2))
        (args.output / "samples.json").write_text(json.dumps(history, indent=2))
    print(json.dumps(evidence, indent=2))
    if not evidence["passed"]:
        raise RuntimeError("Scaling verification or restoration failed; inspect saved evidence")


if __name__ == "__main__":
    main()

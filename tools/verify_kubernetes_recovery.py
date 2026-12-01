"""Verify real worker/broker recovery in the isolated two-node K3s lab.

Run as the operator on the infrastructure node, with no overlapping workload or
ScaledObject. The script creates a disposable app account, but cluster mutations
use operator kubectl credentials only. It restores broker/one worker in finally.
These are functional checks, not repeated performance measurements.
"""

import argparse
import hashlib
import json
import secrets
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

from demo_control import database_counts
from kubernetes_demo_support import announce, prepare_run, restore_baseline, start_forward


def timestamp():
    return datetime.now(UTC).isoformat()


def wait_for(check, timeout=150):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        time.sleep(1)
    raise TimeoutError("Kubernetes recovery check timed out")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    lock, args.output = prepare_run(args.output, "recovery")
    kube = ["/usr/local/bin/k3s", "kubectl", "-n", "timesheet-lab"]

    def command(*values, check=True, stdin=None):
        result = subprocess.run([*kube, *values], input=stdin, capture_output=True, text=True)
        if check and result.returncode:
            raise RuntimeError(f"kubectl {' '.join(values[:3])} failed: {result.stderr.strip()}")
        return result

    # Refuse unrelated clusters or competing scaling controllers before mutation.
    command("get", "node", "timesheet-infrastructure")
    existing = command("get", "scaledobject", "export-workers", check=False)
    if existing.returncode == 0 or "NotFound" not in existing.stderr:
        raise RuntimeError("Fixed recovery check requires no ScaledObject and readable cluster state")
    counts = database_counts()
    if counts["unfinished_tasks"] or counts["pending_outbox"]:
        raise RuntimeError("Previous work has not drained. Wait or run Reset before a new rehearsal.")
    token = ""

    def api(method, path, payload=None, binary=False):
        body = None if payload is None else json.dumps(payload).encode()
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(base_url + path, body, headers, method=method)
        with urlopen(request, timeout=20) as response:
            content = response.read()
        return content if binary else json.loads(content)

    def database(operation, ids):
        # Credentials stay in the API process environment. Only scoped IDs and
        # verification results cross the exec boundary; secrets never enter logs.
        payload = {"operation": operation, "ids": ids}
        script = "payload=json.loads(" + repr(json.dumps(payload)) + ")\n"
        script = "import json\n" + script + """
from uuid import UUID
from sqlalchemy import func, select
from timesheet_lab.shared.db import Session
from timesheet_lab.shared.exports import render_csv
from timesheet_lab.shared.models import ExportRequest, ExportResult, ExportTask, OutboxMessage
ids = [UUID(value) for value in payload['ids']]
with Session() as session:
    if payload['operation'] == 'arm':
        task = session.get(ExportTask, ids[0])
        assert task.status == 'pending'
        task.crash_after_commit = True
        session.commit()
        result = {'armed': True}
    elif payload['operation'] == 'pending':
        count = session.scalar(select(func.count()).select_from(OutboxMessage).where(
            OutboxMessage.task_id.in_(ids), OutboxMessage.published_at.is_(None)))
        result = {'pending': count}
    else:
        result = {}
        for task_id in ids:
            task = session.get(ExportTask, task_id)
            output = session.get(ExportResult, task_id)
            request = session.get(ExportRequest, task.request_id)
            expected = render_csv(request.snapshot, task.job_id)[0]
            assert output.content == expected and not task.crash_after_commit
            count = session.scalar(select(func.count()).select_from(ExportResult).where(
                ExportResult.task_id == task_id))
            assert count == 1
            result[str(task_id)] = {'result_count': count, 'checksum': output.checksum}
print(json.dumps(result))
"""
        return json.loads(command("exec", "-i", "deployment/api", "--", "python", "-", stdin=script).stdout)

    def completed(request_id):
        result = api("GET", f"/exports/{request_id}")
        if result["status"] == "failed":
            raise RuntimeError("An accepted recovery export failed")
        return result if result["status"] == "completed" else None

    def verify_download(result):
        for task in result["tasks"]:
            content = api("GET", f"/exports/{result['id']}/files/{task['id']}", binary=True)
            assert hashlib.sha256(content).hexdigest() == task["checksum"]

    evidence = {"started_at": timestamp(), "environment": "K3s on EC2; functional recovery only", "passed": False}
    forward, forwarding_log, base_url = start_forward(kube, args.output)
    try:
        def reachable():
            if forward.poll() is not None:
                raise RuntimeError("Private helper port-forward exited; inspect its saved log")
            try:
                return api("GET", "/health/ready")
            except OSError:
                return None
        wait_for(reachable, 30)
        announce("Frontend/API ready; creating an isolated rehearsal account")
        username = "cloudcheck_" + uuid4().hex[:10]
        password = secrets.token_urlsafe(32)
        api("POST", "/auth/signup", {"username": username, "email": username + "@example.com", "password": password, "timezone": "UTC"})
        token = api("POST", "/auth/login", {"username": username, "password": password})["access_token"]
        job = api("POST", "/jobs", {"name": "EC2 recovery check"})
        api("POST", f"/jobs/{job['id']}/time-entries", {"started_at": "2026-11-02T10:00:00Z", "ended_at": "2026-11-02T11:00:00Z", "notes": "Recovery evidence"})
        body = {"job_ids": [job["id"]], "start_date": "2026-11-02", "end_date": "2026-11-02"}
        command("scale", "deployment/worker", "--replicas=0")
        wait_for(lambda: not json.loads(command("get", "pods", "-l", "app=worker", "-o", "json").stdout)["items"])
        export = api("POST", "/exports", body)
        task_id = export["tasks"][0]["id"]
        database("arm", [task_id])
        evidence["crash_task_id"] = task_id
        evidence["crash_armed_at"] = timestamp()
        announce("Task accepted and armed: worker will crash after committing, before ACK")
        command("scale", "deployment/worker", "--replicas=1")
        result = wait_for(lambda: completed(export["id"]))

        def crash_observed():
            pods = json.loads(command("get", "pods", "-l", "app=worker", "-o", "json").stdout)["items"]
            return any(c.get("restartCount", 0) >= 1 for p in pods for c in p.get("status", {}).get("containerStatuses", []))
        wait_for(crash_observed)

        def redelivery_observed():
            response = command("logs", "deployment/worker", "--tail=200", check=False)
            current = response.stdout
            return current if response.returncode == 0 and '"redelivered": true' in current and task_id in current else None
        current_log = wait_for(redelivery_observed)
        previous_log = command("logs", "deployment/worker", "--previous", "--tail=200").stdout
        assert "injected_crash_after_commit" in previous_log and task_id in previous_log
        (args.output / "worker-current.log").write_text(current_log)
        (args.output / "worker-previous.log").write_text(previous_log)
        verify_download(result)
        evidence["worker_results"] = database("verify", [task_id])
        evidence["worker_recovered_at"] = timestamp()
        announce("PASS: worker redelivery recovered with one checksum-correct result")

        command("scale", "statefulset/rabbitmq", "--replicas=0")
        command("wait", "--for=delete", "pod/rabbitmq-0", "--timeout=90s")
        evidence["broker_stopped_at"] = timestamp()
        accepted = [api("POST", "/exports", body) for _ in range(3)]
        task_ids = [request["tasks"][0]["id"] for request in accepted]
        assert database("pending", task_ids)["pending"] == 3
        api("GET", "/health/ready")
        evidence["outbox_pending_during_outage"] = 3
        announce("Broker stopped: API stayed ready; three requests are durable in the outbox")
        evidence["accepted_during_outage"] = [request["id"] for request in accepted]
        command("scale", "statefulset/rabbitmq", "--replicas=1")
        command("rollout", "status", "statefulset/rabbitmq", "--timeout=180s")
        for accepted_request in accepted:
            verify_download(wait_for(lambda: completed(accepted_request["id"])))
        evidence["broker_results"] = database("verify", task_ids)
        evidence["broker_recovered_at"] = timestamp()
        evidence["passed"] = True
        announce("PASS: broker restored and all three accepted requests completed correctly")
    finally:
        announce("Restoring broker and fixed-one worker; preserving data and evidence")
        evidence["restore_requests_succeeded"] = restore_baseline(command)
        evidence["passed"] = evidence["passed"] and evidence["restore_requests_succeeded"]
        forward.terminate()
        forward.wait(timeout=15)
        forwarding_log.close()
        evidence["finished_at"] = timestamp()
        (args.output / "summary.json").write_text(json.dumps(evidence, indent=2))
        lock.close()
    print(json.dumps(evidence, indent=2))
    if not evidence["passed"]:
        raise RuntimeError("Recovery verification or restoration failed; inspect saved evidence")


if __name__ == "__main__":
    main()

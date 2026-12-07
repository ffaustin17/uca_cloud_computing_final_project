"""Host-only Kubernetes adapter for the existing recovery/observation contracts.

The private scope binds namespace and workload UIDs before any fault. Application
pods and the traffic controller receive no kubeconfig or Kubernetes permissions.
Scaling a recorded workload preserves its identity while its pods are replaced.
"""

import json
import os
import subprocess
import time
from pathlib import Path


class Kubernetes:
    services = {"api": "deployment", "publisher": "deployment", "worker": "deployment",
                "rabbitmq": "statefulset", "postgres": "statefulset"}

    def __init__(self, project):
        path = Path(os.environ["TIMESHEET_KUBE_SCOPE_FILE"])
        self.scope = json.loads(path.read_text())
        if self.scope["project"] != project:
            raise ValueError("Operator project differs from the recorded cluster scope")
        if Path("/var/lib/cloud/data/instance-id").read_text().strip() != self.scope["instance_id"]:
            raise ValueError("Operator is outside the recorded infrastructure VM")
        self.namespace = self.scope["namespace"]
        if self.namespace != "timesheet-lab":
            raise ValueError("Unexpected demo namespace")
        self.command = ["/usr/local/bin/k3s", "kubectl", "--kubeconfig",
                        "/etc/rancher/k3s/k3s.yaml", "-n", self.namespace]
        if self.json("get", "namespace", self.namespace)["metadata"]["uid"] != self.scope["namespace_uid"]:
            raise ValueError("Demo namespace was replaced")
        self.event_cache = {}

    def run(self, *args, body=None, timeout=25, check=True):
        result = subprocess.run([*self.command, *args], input=body, capture_output=True,
                                text=True, timeout=timeout)
        if check and result.returncode:
            # kubectl's raw error can contain application values; keep it out of
            # client exceptions. The operator can inspect the cluster privately.
            raise RuntimeError("Scoped Kubernetes operation failed: " + args[0])
        return result

    def json(self, *args):
        return json.loads(self.run(*args, "-o", "json").stdout)

    def workload(self, service):
        if service not in self.services:
            raise ValueError("Service is outside operator scope")
        value = self.json("get", self.services[service], service)
        expected = self.scope["workloads"][service]
        if value["metadata"]["uid"] != expected["uid"]:
            raise ValueError("Recorded workload was replaced")
        images = [c["image"] for c in value["spec"]["template"]["spec"]["containers"]]
        if images != expected["images"]:
            raise ValueError("Recorded workload image changed")
        return value

    def pods(self, service):
        workload = self.workload(service)
        parents = {workload["metadata"]["uid"]}
        if self.services[service] == "deployment":
            for item in self.json("get", "replicasets", "-l", "app=" + service)["items"]:
                if any(owner["uid"] == workload["metadata"]["uid"] and owner["kind"] == "Deployment"
                       for owner in item["metadata"].get("ownerReferences", [])):
                    parents.add(item["metadata"]["uid"])
        return [item for item in self.json("get", "pods", "-l", "app=" + service)["items"]
                if any(owner["uid"] in parents for owner in item["metadata"].get("ownerReferences", []))]

    @staticmethod
    def pod_state(pod, service):
        statuses = pod.get("status", {}).get("containerStatuses", [])
        running = any("running" in row.get("state", {}) for row in statuses)
        ready = running and all(row.get("ready") for row in statuses)
        return {"id": pod["metadata"]["uid"], "pod": pod["metadata"]["name"],
                "service": service, "status": "running" if running else "starting",
                "health": "healthy" if ready else "starting",
                "restarts": sum(row.get("restartCount", 0) for row in statuses),
                "image": statuses[0].get("imageID") if statuses else None}

    def inspect(self, identity, service):
        workload = self.workload(service)
        pods = self.pods(service)
        if identity != workload["metadata"]["uid"]:
            pods = [pod for pod in pods if pod["metadata"]["uid"] == identity]
            if not pods:
                raise ValueError("Pod is outside the recorded workload")
        if not pods and workload["spec"]["replicas"] == 0:
            return {"id": identity, "service": service, "status": "exited", "health": None,
                    "restarts": 0, "image": self.scope["workloads"][service]["images"][0]}
        active = [pod for pod in pods if not pod["metadata"].get("deletionTimestamp")]
        if len(active) != 1:
            return {"id": identity, "service": service, "status": "starting",
                    "health": "starting", "restarts": 0, "image": None}
        state = self.pod_state(active[0], service)
        state["id"] = identity
        return state

    def baseline(self):
        if self.json("get", "scaledobjects")["items"] or self.json("get", "hpa")["items"]:
            raise ValueError("Recovery requires fixed-one allocation without autoscalers")
        result = {}
        for service in self.services:
            workload = self.workload(service)
            if workload["spec"]["replicas"] != 1:
                raise ValueError("Recovery requires one replica for every baseline role")
            state = self.inspect(workload["metadata"]["uid"], service)
            if state["status"] != "running" or state["health"] != "healthy":
                raise ValueError("Require healthy baseline roles")
            result[service] = state
        return result

    def stop(self, baseline, service):
        self.inspect(baseline[service]["id"], service)
        self.run("scale", self.services[service] + "/" + service, "--replicas=0", "--current-replicas=1")
        deadline = time.monotonic() + 90
        while self.pods(service):
            if time.monotonic() >= deadline:
                raise TimeoutError("Recorded pods did not stop")
            time.sleep(0.5)

    def start(self, baseline, service):
        self.inspect(baseline[service]["id"], service)
        replicas = self.workload(service)["spec"]["replicas"]
        if replicas == 0:
            self.run("scale", self.services[service] + "/" + service, "--replicas=1", "--current-replicas=0")
        elif replicas != 1:
            raise ValueError("Unexpected replica count during recovery")

    def execute(self, identity, service, arguments, body=None):
        self.inspect(identity, service)
        pods = [pod for pod in self.pods(service) if not pod["metadata"].get("deletionTimestamp")]
        if service == "worker" and body == {"action": "work_config"} and pods:
            pods = sorted(pods, key=lambda pod: pod["metadata"]["name"])[:1]
        if len(pods) != 1:
            raise ValueError("Expected one operator execution target")
        return self.run("exec", "-i", pods[0]["metadata"]["name"], "--", *arguments,
                        body=json.dumps(body) if body is not None else None).stdout

    def db(self, baseline, action, **fields):
        return json.loads(self.execute(baseline["api"]["id"], "api",
                          ["python", "-m", "timesheet_lab.demo.operator_db"], {"action": action, **fields}))

    def queue(self, baseline):
        raw = self.execute(baseline["rabbitmq"]["id"], "rabbitmq",
                           ["rabbitmqctl", "--quiet", "list_queues", "--formatter", "json",
                            "name", "messages_ready", "messages_unacknowledged", "consumers"])
        return next(row for row in json.loads(raw) if row["name"] == "exports")

    def call(self, *args, body=None, timeout=15):
        # The retained guardian's only generic call reads worker model settings.
        if args[:2] != ("exec", "-i") or args[3:] != ("python", "-m", "timesheet_lab.demo.operator_db"):
            raise ValueError("Generic operator command is not allowed")
        identity = args[2]
        service = next((name for name, row in self.scope["workloads"].items() if row["uid"] == identity), None)
        if not service:
            raise ValueError("Execution identity is outside scope")
        return self.execute(identity, service, list(args[3:]), body)

    def events(self, baseline, since, task_ids):
        identity = baseline["worker"]["id"]
        workload = self.workload("worker")
        for pod in self.pods("worker"):
            if identity not in (workload["metadata"]["uid"], pod["metadata"]["uid"]):
                continue
            for previous in (False, True):
                result = self.run("logs", pod["metadata"]["name"], "--timestamps=true", "--since-time=" + since,
                                  *(["--previous=true"] if previous else []), check=not previous)
                for line in result.stdout.splitlines():
                    try:
                        at, raw = line.split(" ", 1)
                        event = json.loads(raw)
                        if event.get("task_id") in task_ids:
                            selected = {"at": at, **{k: v for k, v in event.items() if k in
                                ("event", "task_id", "checksum", "rows", "csv_render_seconds",
                                 "observed_wait_seconds", "work_model", "duplicate", "redelivered", "delivery_tag")}}
                            self.event_cache[(at, raw)] = selected
                    except (ValueError, TypeError):
                        continue
        return sorted((row for row in self.event_cache.values() if row["task_id"] in task_ids and row["at"] >= since),
                      key=lambda row: row["at"])


def quantity(value, memory=False):
    """Decode only the observed Kubernetes resource quantity forms; fail on unknown units."""
    suffixes = {"Ki": 1024, "Mi": 1024**2, "Gi": 1024**3} if memory else {"n": 1e-9, "u": 1e-6, "m": 1e-3}
    for suffix, factor in suffixes.items():
        if value.endswith(suffix):
            return float(value[:-len(suffix)]) * factor
    return float(value)

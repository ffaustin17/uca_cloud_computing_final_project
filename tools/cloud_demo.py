"""Remote operator entry point; reuse the verified controller and guardian contracts.

Detached children re-enter this host-only adapter. No application image, user JWT,
controller process or pod receives the operator's Kubernetes authority.
"""

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend/src"))

import httpx  # noqa: E402
from kubernetes_operator import Kubernetes, quantity  # noqa: E402
from timesheet_lab.demo import observe, recovery  # noqa: E402


class Guardian(recovery.Guardian):
    def __init__(self, config, folder):
        super().__init__(config, folder)
        self.docker = Kubernetes(config.project)

    def wait(self, check, seconds, *, cancellable=False):
        try:
            return super().wait(check, seconds, cancellable=cancellable)
        except TimeoutError:
            # Identify the failed restoration boundary without persisting local
            # variables, which may include operator credentials.
            code = getattr(check, "__code__", None)
            self.update(wait_timeout_seconds=seconds,
                        wait_timeout_condition=(f"{Path(code.co_filename).name}:{code.co_firstlineno}"
                                                if code else type(check).__name__))
            raise

    def restore(self):
        try:
            return super().restore()
        except TimeoutError:
            # Pod replacement and independent publisher observations can lag a
            # restored process. Replay cleanup once, never the fault, only while
            # this run still owns the controller and recorded workload UIDs.
            owner = self.control.get().get("operation")
            if not owner or owner["id"] != self.state["id"]:
                raise RuntimeError("Cleanup ownership changed before retry") from None
            self.update(restoration_retries=1, first_restore_error="TimeoutError")
            return super().restore()

    def release_if_ready(self):
        try:
            self.control.change("recovery/release")
            return True
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 409:
                raise
            # Keep the controller's actual refusal, rather than reporting only
            # an outer timeout after a Kubernetes restoration checkpoint.
            status = self.control.get()
            self.update(release_wait_reason=exc.response.json().get("detail"),
                        release_wait_observation={"fault_active": status["fault_active"],
                                                  "publisher": status["publisher_observation"],
                                                  "session_state": status["session"]["state"]})
            return False


class Observer(observe.Observer):
    def __init__(self, config):
        super().__init__(config)
        self.docker = Kubernetes(config.project)
        self.ensure_grafana_credential()

    def ensure_grafana_credential(self):
        response = self.grafana.get("/api/dashboards/uid/timesheet-demo")
        if response.status_code == 401:
            # Grafana's disposable database loses service tokens on pod/storage
            # recreation. Only this host operator can use the retained admin
            # credential to replace its own rejected Editor token.
            subprocess.run([sys.executable, str(ROOT / "tools/bootstrap_demo_grafana.py"),
                            "--url", self.config.grafana_url,
                            "--password-file", str(self.config.grafana_token_file.parent / "grafana-admin.password"),
                            "--token-file", str(self.config.grafana_token_file), "--refresh-invalid"],
                           check=True, capture_output=True)
            self.grafana.headers["Authorization"] = "Bearer " + self.config.grafana_token_file.read_text().strip()
            response = self.grafana.get("/api/dashboards/uid/timesheet-demo")
        response.raise_for_status()

    def tick(self):
        super().tick()
        if not self.saved.get("annotations_ok"):
            self.ensure_grafana_credential()

    def inventory(self, service):
        return [self.docker.pod_state(pod, service) for pod in self.docker.pods(service)
                if not pod["metadata"].get("deletionTimestamp")]

    def resources(self):
        workers = self.inventory("worker")
        running = [row for row in workers if row["status"] == "running"]
        frame = {"running_workers": len(running), "cpu_cores": 0, "memory_bytes": 0}
        measured_at = time.time()
        if running:
            result = self.docker.run("get", "--raw", "/apis/metrics.k8s.io/v1beta1/namespaces/timesheet-lab/pods")
            metrics = {row["metadata"]["name"]: row for row in json.loads(result.stdout)["items"]}
            measurements = []
            for worker in running:
                if worker["pod"] not in metrics:
                    raise ValueError("Worker metrics have not yet been observed")
                measurements.append(datetime.fromisoformat(metrics[worker["pod"]]["timestamp"].replace("Z", "+00:00")).timestamp())
                for container in metrics[worker["pod"]]["containers"]:
                    frame["cpu_cores"] += quantity(container["usage"]["cpu"])
                    frame["memory_bytes"] += quantity(container["usage"]["memory"], memory=True)
            measured_at = min(measurements)
            if self.model is None:
                identity = self.docker.workload("worker")["metadata"]["uid"]
                model = json.loads(self.docker.call("exec", "-i", identity, "python", "-m",
                                                  "timesheet_lab.demo.operator_db", body={"action": "work_config"}))
                self.model = model["work_model"]
            frame["work_model"] = self.model
        # Preserve the frozen telemetry wire field while observing Kubernetes,
        # not Docker. Dashboard provenance and runbook identify the actual source.
        frame["docker_at"] = measured_at
        return frame, workers


def spawn_guardian(config_path, folder, recover=False):
    with (folder / "guardian.log").open("ab") as log:
        process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "recovery", "_guard",
                                    "--config", str(config_path.resolve()), "--run-id", folder.name,
                                    *(["--recover-only"] if recover else [])], cwd=ROOT,
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                   close_fds=True, start_new_session=True)
    return process.pid


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("recovery", "observe"):
        raise SystemExit("Use recovery or observe followed by its action/options")
    mode = sys.argv.pop(1)
    if mode == "recovery":
        recovery.Guardian = Guardian
        recovery.spawn = spawn_guardian
        recovery.main()
    elif len(sys.argv) > 1 and sys.argv[1] == "start":
        import argparse

        parser = argparse.ArgumentParser()
        parser.add_argument("action")
        parser.add_argument("--config", type=Path, required=True)
        parser.add_argument("--seconds", type=int, default=3600)
        args = parser.parse_args()
        if not 30 <= args.seconds <= 7200:
            parser.error("Observer duration must be 30..7200 seconds")
        config = observe.ObserverConfig(**recovery.read_private(args.config))
        config.state_file.parent.mkdir(parents=True, exist_ok=True)
        with recovery.ownership(config.state_file.with_suffix(".lock")):
            pass
        config.state_file.with_suffix(".stop").unlink(missing_ok=True)
        with config.state_file.with_suffix(".log").open("ab") as log:
            process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "observe", "run",
                                        "--config", str(args.config.resolve()), "--seconds", str(args.seconds)],
                                       cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                       close_fds=True, start_new_session=True)
        print(json.dumps({"launcher_pid": process.pid, "state_file": str(config.state_file)}))
    else:
        observe.Observer = Observer
        observe.main()


if __name__ == "__main__":
    main()

"""Install the frozen demo in a fresh owned namespace on the recorded EC2 server.

Images are imported/pulled by exact recorded digests before this command. It
preserves existing Secrets on resume and gates application startup on migration.
Private fixture/controller credentials stay on the operator host and in scoped
Kubernetes Secrets; stdout contains only phases and public readiness facts.
"""

import argparse
import hashlib
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--expected-instance", required=True)
    args = parser.parse_args()
    if os.geteuid() != 0 or Path("/var/lib/cloud/data/instance-id").read_text().strip() != args.expected_instance:
        raise ValueError("Run as root on the recorded fresh infrastructure VM")
    os.umask(0o077)
    repository = args.repository.resolve()
    private = repository / "artifacts/cloud"
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    kube = ["/usr/local/bin/k3s", "kubectl", "--kubeconfig", "/etc/rancher/k3s/k3s.yaml"]

    def run(*command, input=None, check=True):
        result = subprocess.run(command, input=input, capture_output=True, text=True)
        with (private / "installation.private.log").open("a") as log:
            log.write(json.dumps(list(command)) + "\n" + result.stdout + result.stderr + "\n")
        if check and result.returncode:
            raise RuntimeError("Deployment command failed; inspect private installation log")
        return result

    def k(*command, **kwargs):
        return run(*kube, *command, **kwargs)

    def get(kind, name, namespace=True):
        return json.loads(k(*(["-n", "timesheet-lab"] if namespace else []), "get", kind, name, "-o", "json").stdout)

    def save(path, data):
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        path.chmod(0o600)

    manifest_bytes = (args.bundle / "manifest.json").read_bytes()
    if hashlib.sha256(manifest_bytes).hexdigest() != "5861a01aed5e84ee958fa91eb83a4e270bffff6b11a2550481aaae74b5c8467c":
        raise ValueError("Unexpected frozen release manifest")
    manifest = json.loads(manifest_bytes)
    checksums = json.loads((args.bundle / "checksums.json").read_text())
    for name, expected in checksums.items():
        if name == "images.tar":
            continue  # split OCI transport; images are checked by root digest below
        path = (args.bundle / name).resolve()
        if not path.is_relative_to(args.bundle.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Release metadata checksum mismatch")
    image_rows = run("/usr/local/bin/k3s", "ctr", "-n", "k8s.io", "images", "ls").stdout.splitlines()[1:]
    images = {row.split()[0]: row.split()[2] for row in image_rows if len(row.split()) >= 3}
    for component in manifest["images"].values():
        reference = "docker.io/" + component["reference"]
        if images.get(reference) != component["id"]:
            raise ValueError("Node image root digest differs from frozen release")

    print("Phase: foundation", flush=True)
    existing = k("get", "namespace", "timesheet-lab", "-o", "json", check=False)
    if existing.returncode == 0:
        annotations = json.loads(existing.stdout)["metadata"].get("annotations", {})
        if annotations.get("org.timesheet.release") != manifest["release"]:
            raise ValueError("Existing namespace is not owned by this release")
    elif "NotFound" not in existing.stderr:
        raise RuntimeError("Cannot establish namespace ownership")
    foundation = json.loads((args.plan / "foundation.json").read_text())
    run(sys.executable, str(repository / "tools/build_demo_dashboard.py"),
        "--platform", "kubernetes", "--output", str(private / "cloud-demo-dashboard.json"))
    for item in foundation["items"]:
        if item["kind"] != "ConfigMap":
            continue
        if item["metadata"]["name"] == "prometheus-config":
            config = item["data"]["prometheus.yml"]
            anchor = "  - job_name: lab-pods\n"
            if config.count(anchor) != 1:
                raise ValueError("Unexpected frozen Prometheus discovery configuration")
            item["data"]["prometheus.yml"] = config.replace(anchor, anchor + "    honor_labels: true\n", 1)
        elif item["metadata"]["name"] == "grafana-dashboard":
            item["data"]["demo.json"] = (private / "cloud-demo-dashboard.json").read_text()
    k("apply", "-f", "-", input=json.dumps(foundation))
    k("annotate", "namespace/timesheet-lab", "org.timesheet.release=" + manifest["release"], "--overwrite")
    found = k("-n", "timesheet-lab", "get", "secret/lab-secrets", "-o", "json", check=False)
    if found.returncode:
        if "NotFound" not in found.stderr:
            raise RuntimeError("Cannot inspect existing credentials")
        database, broker = secrets.token_hex(32), secrets.token_hex(32)
        data = {"POSTGRES_PASSWORD": database, "RABBITMQ_PASSWORD": broker,
                "JWT_SECRET": secrets.token_hex(48), "GRAFANA_PASSWORD": secrets.token_hex(32),
                "DATABASE_URL": f"postgresql+psycopg://lab:{database}@postgres:5432/timesheet",
                "AMQP_URL": f"amqp://lab:{broker}@rabbitmq:5672/%2F",
                "RABBITMQ_MANAGEMENT_URL": f"http://lab:{broker}@rabbitmq.timesheet-lab.svc.cluster.local:15672/"}
        k("create", "-f", "-", input=json.dumps({"apiVersion": "v1", "kind": "Secret", "type": "Opaque",
          "metadata": {"name": "lab-secrets", "namespace": "timesheet-lab"}, "stringData": data}))
    print("Phase: stateful readiness", flush=True)
    stateful = json.loads((args.plan / "stateful.json").read_text())
    broker = next(item for item in stateful["items"]
                  if item["kind"] == "StatefulSet" and item["metadata"]["name"] == "rabbitmq")
    # Preserve the signed-off image identity; record this deployment correction
    # separately from the immutable release bundle and application source.
    broker["spec"]["template"]["spec"]["containers"][0]["readinessProbe"]["timeoutSeconds"] = 5
    k("apply", "-f", "-", input=json.dumps(stateful))
    for name in ("postgres", "rabbitmq"):
        k("-n", "timesheet-lab", "rollout", "status", "statefulset/" + name, "--timeout=300s")
    print("Phase: migration", flush=True)
    migration = json.loads((args.plan / "migration.json").read_text())["items"][0]
    job = migration["metadata"]["name"]
    k("apply", "-f", str(args.plan / "migration.json"))
    k("-n", "timesheet-lab", "wait", "--for=condition=complete", "job/" + job, "--timeout=300s")
    print("Phase: application readiness", flush=True)
    k("apply", "-f", str(args.plan / "application.json"))
    for name in ("api", "publisher", "worker", "frontend", "grafana", "prometheus", "kube-state-metrics"):
        k("-n", "timesheet-lab", "rollout", "status", "deployment/" + name, "--timeout=300s")

    for name, service, port, target in (("frontend", "frontend", 18080, 80), ("grafana", "grafana", 13000, 3000),
                                         ("prometheus", "prometheus", 19090, 9090), ("controller", "demo-controller", 19010, 9010)):
        unit = f"""[Unit]
Description=Private timesheet {name} operator forward
After=k3s.service
Requires=k3s.service
[Service]
ExecStart=/usr/local/bin/k3s kubectl --kubeconfig /etc/rancher/k3s/k3s.yaml -n timesheet-lab port-forward service/{service} {port}:{target} --address=127.0.0.1
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
"""
        Path(f"/etc/systemd/system/timesheet-forward-{name}.service").write_text(unit)
    run("systemctl", "daemon-reload")
    run("systemctl", "enable", "--now", *[f"timesheet-forward-{name}.service" for name in ("frontend", "grafana", "prometheus", "controller")])
    time.sleep(3)
    print("Phase: API-only bot fixture seeding", flush=True)
    stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
    environment = dict(os.environ, PYTHONPATH=str(repository / "backend/src"))
    result = subprocess.run(["/opt/timesheet/operator-venv/bin/python", "-m", "timesheet_lab.demo.data_cli", "seed",
                             "--base-url", "http://127.0.0.1:18080/api", "--namespace", "release_demo",
                             "--state-file", "artifacts/cloud/fixture.json", "--output", f"artifacts/cloud/seed-{stamp}.json"],
                            cwd=repository, env=environment, capture_output=True, text=True)
    (private / f"seed-{stamp}.private.log").write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError("Fixture seeding failed; preserve private checkpoint and retry")
    for name in ("operator.token", "publisher.token"):
        path = private / name
        if not path.exists():
            path.write_text(secrets.token_hex(32))
            path.chmod(0o600)
    found = k("-n", "timesheet-lab", "get", "secret/demo-control-secrets", check=False)
    if found.returncode:
        if "NotFound" not in found.stderr:
            raise RuntimeError("Cannot inspect controller credentials")
        k("create", "-f", "-", input=json.dumps({"apiVersion": "v1", "kind": "Secret", "type": "Opaque",
          "metadata": {"name": "demo-control-secrets", "namespace": "timesheet-lab"}, "stringData": {
          "fixture-json": (private / "fixture.json").read_text(), "operator-token": (private / "operator.token").read_text(),
          "publisher-token": (private / "publisher.token").read_text()}}))
    print("Phase: controller activation", flush=True)
    k("apply", "-f", str(args.plan / "demo.json"))
    for name in ("demo-controller", "publisher"):
        k("-n", "timesheet-lab", "rollout", "status", "deployment/" + name, "--timeout=300s")
    import base64
    password = get("secret", "lab-secrets")["data"]["GRAFANA_PASSWORD"]
    (private / "grafana-admin.password").write_bytes(base64.b64decode(password))
    scope = {"project": "timesheet-cloud-demo", "instance_id": args.expected_instance,
             "namespace": "timesheet-lab", "namespace_uid": get("namespace", "timesheet-lab", namespace=False)["metadata"]["uid"],
             "workloads": {}}
    for name, kind in {"api": "deployment", "publisher": "deployment", "worker": "deployment",
                       "rabbitmq": "statefulset", "postgres": "statefulset"}.items():
        workload = get(kind, name)
        scope["workloads"][name] = {"uid": workload["metadata"]["uid"],
            "images": [c["image"] for c in workload["spec"]["template"]["spec"]["containers"]]}
    path = private / "cluster-scope.json"
    if path.exists() and json.loads(path.read_text()) != scope:
        raise ValueError("Operator scope changed; inspect before replacing trusted UIDs")
    save(path, scope)
    config = {"project": scope["project"], "control_url": "http://127.0.0.1:19010", "api_url": "http://127.0.0.1:18080/api",
              "operator_token_file": str(private / "operator.token"), "fixture_file": str(private / "fixture.json"),
              "run_directory": str(repository / "artifacts/cloud/recovery")}
    save(private / "recovery.json", config)
    save(private / "observer-config.json", {**config, "grafana_url": "http://127.0.0.1:13000",
         "grafana_token_file": str(private / "grafana-observer.token"), "state_file": str(private / "observer-state.json"), "interval_seconds": 2})
    save(private / "installed-release.json", {"release": manifest["release"], "source_revision": manifest["source_revision"],
                                             "installed_at": time.time(), "scope_file": str(path),
                                             "deployment_overrides": {"rabbitmq_readiness_timeout_seconds": 5,
                                                                      "prometheus_honor_exporter_labels": True,
                                                                      "dashboard_platform": "kubernetes"}})
    print(json.dumps({"installed": True, "release": manifest["release"], "source_revision": manifest["source_revision"]}))


if __name__ == "__main__":
    main()

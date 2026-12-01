"""Initialize the isolated lab namespace without exposing generated credentials.

Run as root on the infrastructure node after image imports and role labels are
verified. An existing Secret is reused: password rotation requires deliberate
database/broker coordination and cannot be done by replacing Kubernetes values.
"""

import json
import secrets
import subprocess
import sys
from pathlib import Path

KUBECTL = ["/usr/local/bin/k3s", "kubectl"]


def run(*arguments: str) -> None:
    subprocess.run([*KUBECTL, *arguments], check=True)


def main() -> None:
    repository = Path(sys.argv[1]).resolve()
    run("apply", "-f", str(repository / "infra/k8s/base/namespace.yaml"))
    exists = subprocess.run(
        [*KUBECTL, "-n", "timesheet-lab", "get", "secret", "lab-secrets"],
        capture_output=True, text=True,
    )
    if exists.returncode != 0:
        # Refuse to interpret an authorization/connectivity error as absence.
        if "NotFound" not in exists.stderr:
            raise RuntimeError("Cannot inspect lab Secret; refusing initialization")
        database_password = secrets.token_hex(32)
        broker_password = secrets.token_hex(32)
        secret = {
            "apiVersion": "v1", "kind": "Secret", "type": "Opaque",
            "metadata": {"name": "lab-secrets", "namespace": "timesheet-lab"},
            "stringData": {
                "POSTGRES_PASSWORD": database_password,
                "RABBITMQ_PASSWORD": broker_password,
                "JWT_SECRET": secrets.token_hex(48),
                "GRAFANA_PASSWORD": secrets.token_hex(32),
                "DATABASE_URL": f"postgresql+psycopg://lab:{database_password}@postgres:5432/timesheet",
                "AMQP_URL": f"amqp://lab:{broker_password}@rabbitmq:5672/%2F",
                "RABBITMQ_MANAGEMENT_URL": f"http://lab:{broker_password}@rabbitmq.timesheet-lab.svc.cluster.local:15672/",
            },
        }
        created = subprocess.run(
            [*KUBECTL, "create", "-f", "-"], input=json.dumps(secret),
            capture_output=True, text=True,
        )
        # CalledProcessError must never include Secret stdin or generated values.
        if created.returncode != 0:
            raise RuntimeError("Secret creation failed; inspect cluster state privately")
        print("Independent application credentials created without writing a secret file.")
    else:
        print("Existing application credentials preserved.")
    run("apply", "-k", str(repository / "infra/k8s/overlays/ec2-static-one"))
    for name in ("postgres", "rabbitmq"):
        run("-n", "timesheet-lab", "rollout", "status", f"statefulset/{name}", "--timeout=300s")
    run("-n", "timesheet-lab", "wait", "--for=condition=complete", "job/migrate-v1", "--timeout=300s")
    for name in ("api", "publisher", "worker", "frontend", "prometheus", "grafana", "kube-state-metrics"):
        run("-n", "timesheet-lab", "rollout", "status", f"deployment/{name}", "--timeout=300s")
    run("-n", "timesheet-lab", "get", "pods", "-o", "wide")
    run("-n", "timesheet-lab", "get", "pvc")


if __name__ == "__main__":
    main()

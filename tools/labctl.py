"""Operator-only, explicit mutations for this lab; no shell interpolation or user API access.

Run with the backend environment from repository root. Scale workers to zero before
accepting the export to target, arm its pending task, then restore workers. Outage
restoration uses finally; inspect state after interruption or operator host failure.
"""

import argparse
import json
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from timesheet_lab.shared.db import Session
from timesheet_lab.shared.models import ExportTask

ROOT = Path(__file__).resolve().parents[1]


def marker(event, **fields):
    payload = {"at": datetime.now(UTC).isoformat(), "event": event, **fields}
    folder = ROOT / "artifacts"
    folder.mkdir(exist_ok=True)
    with (folder / "operator-events.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(payload) + "\n")
    print(json.dumps(payload), flush=True)


def execute(command):
    subprocess.run(command, cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=["compose", "kubernetes"], default="compose")
    commands = parser.add_subparsers(dest="command", required=True)
    scale = commands.add_parser("scale")
    scale.add_argument("replicas", type=int, choices=[0, 1, 2])
    outage = commands.add_parser("broker-outage")
    outage.add_argument("--seconds", type=int, choices=range(1, 121), default=20)
    crash = commands.add_parser("arm-crash")
    crash.add_argument("task_id", type=UUID)
    args = parser.parse_args()
    compose = [
        "docker",
        "compose",
        "--env-file",
        str(ROOT / ".env"),
        "-f",
        str(ROOT / "infra/compose.yaml"),
    ]
    kube = ["kubectl", "-n", "timesheet-lab"]
    if args.command == "arm-crash":
        with Session() as session:
            task = session.get(ExportTask, args.task_id)
            if task is None or task.status != "pending":
                parser.error("Target must be a pending task; pause consumers before acceptance")
            task.crash_after_commit = True
            session.commit()
        marker("crash_armed", task_id=str(args.task_id))
    elif args.command == "scale":
        if args.target == "kubernetes":
            # Autoscaler must be disabled for manual experiments; never let two
            # controllers silently compete over the replica field.
            result = subprocess.run(
                kube + ["get", "scaledobject", "export-workers", "-o", "name"],
                capture_output=True,
                check=False,
            )
            if result.returncode == 0:
                parser.error("Remove/pause the ScaledObject before manual scaling")
            execute(kube + ["scale", "deployment/worker", f"--replicas={args.replicas}"])
        else:
            execute(
                compose
                + [
                    "up",
                    "-d",
                    "--no-deps",
                    "--scale",
                    f"worker={args.replicas}",
                    "worker",
                ]
            )
        marker("workers_scaled", target=args.target, replicas=args.replicas)
    else:
        marker("broker_outage_requested", target=args.target, seconds=args.seconds)
        try:
            if args.target == "compose":
                execute(compose + ["stop", "rabbitmq"])
            else:
                execute(kube + ["scale", "statefulset/rabbitmq", "--replicas=0"])
                execute(kube + ["wait", "--for=delete", "pod/rabbitmq-0", "--timeout=60s"])
            marker("broker_stopped")
            time.sleep(args.seconds)
        finally:
            if args.target == "compose":
                execute(compose + ["start", "rabbitmq"])
            else:
                execute(kube + ["scale", "statefulset/rabbitmq", "--replicas=1"])
            marker("broker_restore_requested")


if __name__ == "__main__":
    main()

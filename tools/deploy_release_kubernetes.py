"""Prepare ordered Kubernetes release stages without contacting a cluster.

Gate 7 validates these artifacts and command ordering. Gate 9 must verify node
imports, storage, network policy, Secrets and rollout behavior on the real cluster.
Run each recorded phase deliberately; this tool never applies resources itself.
"""

import argparse
import copy
import json
import re
from pathlib import Path

try:
    from deploy import validate_bundle
except ImportError:
    from deploy_release import validate_bundle


def stages(documents, demo=False):
    result = {name: [] for name in ("foundation", "stateful", "migration", "application", "demo")}
    for original in documents:
        doc = copy.deepcopy(original)
        kind, name = doc["kind"], doc["metadata"]["name"]
        phase = "foundation"
        if kind == "StatefulSet":
            phase = "stateful"
        elif kind == "Job":
            phase = "migration"
        elif kind == "Deployment":
            phase = "demo" if name == "demo-controller" else "application"
            if name == "publisher" and not demo:
                container = doc["spec"]["template"]["spec"]["containers"][0]
                container.pop("env", None)
                container.pop("volumeMounts", None)
                doc["spec"]["template"]["spec"].pop("volumes", None)
        elif kind in ("ScaledObject", "TriggerAuthentication"):
            phase = "demo"
        result[phase].append(doc)
    return result


def prepare(bundle, destination, overlay):
    manifest = validate_bundle(bundle)
    if destination.exists():
        raise ValueError("Use a new plan directory; prior rollout evidence is retained")
    destination.mkdir(parents=True)
    source = json.loads((bundle / "kubernetes" / f"{overlay}.json").read_text())["items"]
    core, demo = stages(source), stages(source, demo=True)
    for phase, documents in core.items():
        if phase == "demo":
            # Activation reapplies publisher config after the private fixture Secret exists.
            documents = demo[phase] + [
                d for d in demo["application"] if d["metadata"]["name"] == "publisher"
            ]
        (destination / f"{phase}.json").write_text(
            json.dumps({"apiVersion": "v1", "kind": "List", "items": documents}, indent=2) + "\n"
        )
    job = core["migration"][0]["metadata"]["name"]
    if not re.fullmatch(r"[a-z0-9-]+", job):
        raise ValueError("Invalid migration job identity")
    commands = {
        "release": manifest["release"],
        "source_revision": manifest["source_revision"],
        "execution": "planned; not executed by prepare",
        "prerequisites": [
            "Pinned K3s/KEDA bootstrapped; both role-labeled nodes Ready; enough headroom",
            "Import images.tar into k3s ctr -n k8s.io on BOTH nodes and verify exact image IDs",
            "Fresh namespace or proven ownership; preserve existing PVCs and Secrets",
            "Create lab-secrets privately using source infra/aws/deploy-application.py credential contract only",
            "For update: idle controller, close admissions, drain accepted work, stop application roles",
            "For update: verified private pg_dump backup and same schema head; retain old bundle",
        ],
        "core_install_or_quiesced_update": [
            ["kubectl", "apply", "-f", "foundation.json"],
            ["kubectl", "-n", "timesheet-lab", "get", "secret", "lab-secrets"],
            ["kubectl", "apply", "-f", "stateful.json"],
            *[
                [
                    "kubectl",
                    "-n",
                    "timesheet-lab",
                    "rollout",
                    "status",
                    f"statefulset/{name}",
                    "--timeout=300s",
                ]
                for name in ("postgres", "rabbitmq")
            ],
            ["kubectl", "apply", "-f", "migration.json"],
            [
                "kubectl",
                "-n",
                "timesheet-lab",
                "wait",
                "--for=condition=complete",
                f"job/{job}",
                "--timeout=300s",
            ],
            ["kubectl", "apply", "-f", "application.json"],
            *[
                [
                    "kubectl",
                    "-n",
                    "timesheet-lab",
                    "rollout",
                    "status",
                    f"deployment/{name}",
                    "--timeout=300s",
                ]
                for name in (
                    "api",
                    "publisher",
                    "worker",
                    "frontend",
                    "prometheus",
                    "grafana",
                    "kube-state-metrics",
                )
            ],
        ],
        "activate_after_api_fixture_seeding": [
            ["kubectl", "-n", "timesheet-lab", "get", "secret", "demo-control-secrets"],
            ["kubectl", "apply", "-f", "demo.json"],
            [
                "kubectl",
                "-n",
                "timesheet-lab",
                "rollout",
                "status",
                "deployment/demo-controller",
                "--timeout=300s",
            ],
            [
                "kubectl",
                "-n",
                "timesheet-lab",
                "rollout",
                "status",
                "deployment/publisher",
                "--timeout=300s",
            ],
        ],
        "failure": "Stop at the first failed command. Retain failed Job/journal. Never start apps after failed migration.",
    }
    (destination / "commands.json").write_text(json.dumps(commands, indent=2) + "\n")
    return commands


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--overlay",
        choices=("demo-static-one", "demo-static-two", "demo-static-four", "demo-autoscale"),
        default="demo-static-one",
    )
    args = parser.parse_args()
    plan = prepare(args.bundle.resolve(), args.output.resolve(), args.overlay)
    print(json.dumps({"prepared": True, "release": plan["release"], "executed": False}))


if __name__ == "__main__":
    main()

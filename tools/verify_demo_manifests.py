"""Offline native Kubernetes/KEDA schema, placement, resource and policy checks.

Use PyYAML 6.0.3 and jsonschema 4.25.1. Schema inputs are the pinned Kubernetes
v1.36.6 OpenAPI and checksum-verified KEDA 2.21.1 chart retained under artifacts.
This renders files only; it never contacts a cluster or executes bootstrap code.
"""

import argparse
import copy
import hashlib
import json
import subprocess
import tarfile
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[1]
KEDA_SHA256 = "76b45621e48e18c9872cdc0c46295e4cbac1236fd379d06bca38ef91d8fb883e"
KUBERNETES_SHA256 = "dcede2063da1d7ad62ecb5af8adb6d7fabd0b52385a7fa0048afb491dac90450"


def normalize(value):
    if isinstance(value, list):
        return [normalize(v) for v in value]
    if not isinstance(value, dict):
        return value
    result = {key: normalize(item) for key, item in value.items()}
    if result.get("format") == "int-or-string" or result.get("x-kubernetes-int-or-string"):
        result["type"] = ["integer", "string"]
    if "properties" in result and "additionalProperties" not in result:
        if not result.get("x-kubernetes-preserve-unknown-fields"):
            result["additionalProperties"] = False
    return result


def validators(folder):
    native_bytes = (folder / "kubernetes-openapi.json").read_bytes()
    assert hashlib.sha256(native_bytes).hexdigest() == KUBERNETES_SHA256
    native = json.loads(native_bytes)
    definitions = normalize(native["definitions"])
    result = {}
    for name, definition in definitions.items():
        for gvk in definition.get("x-kubernetes-group-version-kind", []):
            version = (gvk["group"] + "/" if gvk["group"] else "") + gvk["version"]
            result[version, gvk["kind"]] = jsonschema.Draft4Validator(
                {"definitions": definitions, "$ref": "#/definitions/" + name}
            )
    chart = folder / "keda-2.21.1.tgz"
    assert hashlib.sha256(chart.read_bytes()).hexdigest() == KEDA_SHA256
    with tarfile.open(chart) as archive:
        for name in ("scaledobjects", "triggerauthentications"):
            content = archive.extractfile(f"keda/templates/crds/crd-{name}.yaml").read().decode()
            # Helm wraps generated CRDs and templates only their metadata. The
            # generated spec remains YAML; validate with that exact schema.
            spec_text = content.split("\nspec:", 1)[1].rsplit("\n{{- end", 1)[0]
            spec = yaml.safe_load("spec:" + spec_text)["spec"]
            for version in spec["versions"]:
                result[spec["group"] + "/" + version["name"], spec["names"]["kind"]] = (
                    jsonschema.Draft4Validator(normalize(version["schema"]["openAPIV3Schema"]))
                )
    return result


def render(path):
    response = subprocess.run(
        ["kubectl", "kustomize", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    values = [v for v in yaml.safe_load_all(response.stdout) if v]
    identities = [
        (v["kind"], v["metadata"].get("namespace"), v["metadata"]["name"]) for v in values
    ]
    assert len(identities) == len(set(identities)), f"Duplicate resource in {path}"
    return values


def selected(selector, labels):
    if any(labels.get(k) != v for k, v in selector.get("matchLabels", {}).items()):
        return False
    for expression in selector.get("matchExpressions", []):
        key, op = expression["key"], expression["operator"]
        found, values = labels.get(key), expression.get("values", [])
        if op == "In" and found not in values or op == "NotIn" and found in values:
            return False
        if op == "Exists" and key not in labels or op == "DoesNotExist" and key in labels:
            return False
    return True


def allows_ingress(documents, target, source, port, namespace="timesheet-lab"):
    policies = [
        d["spec"]
        for d in documents
        if d["kind"] == "NetworkPolicy"
        and "Ingress" in d["spec"].get("policyTypes", ["Ingress"])
        and selected(d["spec"]["podSelector"], {"app": target})
    ]
    if not policies:
        return True
    for policy in policies:
        for rule in policy.get("ingress", []):
            if rule.get("ports") and not any(p.get("port") == port for p in rule["ports"]):
                continue
            if "from" not in rule:
                return True
            for peer in rule["from"]:
                if "ipBlock" in peer:
                    raise ValueError("IP peers require an explicit address for this static check")
                ns = peer.get("namespaceSelector")
                if ns is None and namespace != "timesheet-lab":
                    continue
                if ns is not None and not selected(ns, {"kubernetes.io/metadata.name": namespace}):
                    continue
                if selected(peer.get("podSelector", {}), {"app": source}):
                    return True
    return False


def quantity(value, resource):
    value = str(value)
    if resource == "cpu":
        return float(value[:-1]) if value.endswith("m") else float(value) * 1000
    for unit, multiplier in (
        ("Gi", 1024**3),
        ("Mi", 1024**2),
        ("Ki", 1024),
        ("G", 10**9),
        ("M", 10**6),
    ):
        if value.endswith(unit):
            return float(value[: -len(unit)]) * multiplier
    return float(value)


def demo_invariants(documents, mode):
    workloads = {
        d["metadata"]["name"]: d
        for d in documents
        if d["kind"] in ("Deployment", "StatefulSet", "Job")
    }
    controller = workloads["demo-controller"]["spec"]
    pod = controller["template"]["spec"]
    assert controller["strategy"]["type"] == "Recreate" and not pod["automountServiceAccountToken"]
    assert not pod.get("hostNetwork")
    assert "envFrom" not in pod["containers"][0]
    assert not any(v.get("hostPath") for v in pod["volumes"])
    publisher = workloads["publisher"]["spec"]["template"]["spec"]
    assert publisher["volumes"][0]["secret"]["items"] == [
        {"key": "publisher-token", "path": "publisher.token"}
    ]
    assert {v["name"] for v in publisher["containers"][0]["env"]} == {
        "DEMO_CONTROL_URL",
        "DEMO_PUBLISHER_TOKEN_FILE",
    }
    worker = workloads["worker"]["spec"]
    assert worker["template"]["spec"]["terminationGracePeriodSeconds"] == 60
    scalers = [d for d in documents if d["kind"] == "ScaledObject"]
    if mode == "autoscale":
        assert len(scalers) == 1
        scaling = scalers[0]["spec"]
        assert (scaling["minReplicaCount"], scaling["maxReplicaCount"]) == (1, 4)
        assert scaling["pollingInterval"] == 5
        assert scaling["advanced"]["horizontalPodAutoscalerConfig"]["behavior"]["scaleUp"][
            "policies"
        ] == [{"type": "Pods", "value": 1, "periodSeconds": 15}]
        trigger = scaling["triggers"][0]["metadata"]
        assert trigger == {
            "protocol": "http",
            "queueName": "exports",
            "mode": "QueueLength",
            "value": "5",
            "excludeUnacknowledged": "false",
        }
        assert (
            scaling["advanced"]["horizontalPodAutoscalerConfig"]["behavior"]["scaleDown"][
                "stabilizationWindowSeconds"
            ]
            == 60
        )
        maximum = 4
    else:
        assert not scalers
        maximum = {"static-one": 1, "static-two": 2, "static-four": 4}[mode]
        assert worker["replicas"] == maximum
    expected = [
        ("api", "demo-controller", 8000, True, "timesheet-lab"),
        ("demo-controller", "publisher", 9010, True, "timesheet-lab"),
        ("demo-controller", "prometheus", 9010, True, "timesheet-lab"),
        ("demo-controller", "frontend", 9010, False, "timesheet-lab"),
        ("demo-controller", "api", 9010, False, "timesheet-lab"),
        ("postgres", "demo-controller", 5432, False, "timesheet-lab"),
        ("rabbitmq", "demo-controller", 5672, False, "timesheet-lab"),
        ("rabbitmq", "worker", 5672, True, "timesheet-lab"),
        ("rabbitmq", "keda-operator", 15672, True, "keda"),
    ]
    for target, source, port, allowed, namespace in expected:
        assert allows_ingress(documents, target, source, port, namespace) == allowed, (
            target,
            source,
            port,
        )
    budgets = {}
    for name, workload in workloads.items():
        pod = workload["spec"]["template"]["spec"]
        role = "compute" if name == "worker" else "infrastructure"
        assert pod["nodeSelector"] == {"lab-role": role}
        assert not pod.get("hostNetwork")
        count = maximum if name == "worker" else workload["spec"].get("replicas", 1)
        entry = budgets.setdefault(
            role,
            {
                "cpu_request_millis": 0,
                "cpu_limit_millis": 0,
                "memory_request_bytes": 0,
                "memory_limit_bytes": 0,
            },
        )
        for container in pod["containers"]:
            resources = container["resources"]
            for kind in ("requests", "limits"):
                for resource in ("cpu", "memory"):
                    number = quantity(resources[kind][resource], resource)
                    key = f"{resource}_{'request' if kind == 'requests' else 'limit'}_{'millis' if resource == 'cpu' else 'bytes'}"
                    entry[key] += count * number
    return {
        "resource_budgets": budgets,
        "network_paths_checked": len(expected),
        "worker": copy.deepcopy(worker["template"]["spec"]["containers"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schemas", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    checks = validators(args.schemas)
    paths = [ROOT / "infra/k8s/base", ROOT / "infra/monitoring"]
    paths += sorted(p.parent for p in (ROOT / "infra/k8s/overlays").glob("*/kustomization.yaml"))
    with tarfile.open(args.schemas / "keda-2.21.1.tgz") as archive:
        values = yaml.safe_load(archive.extractfile("keda/values.yaml").read())
    report, workers = (
        {
            "passed": False,
            "schema_pins": {
                "kubernetes_v1.36.6_sha256": KUBERNETES_SHA256,
                "keda_2.21.1_sha256": KEDA_SHA256,
            },
            "keda_chart_defaults": {
                "resources": values["resources"],
                "replicas": {
                    key: values[key]["replicaCount"]
                    for key in ("operator", "metricsServer", "webhooks")
                },
            },
            "overlays": {},
        },
        [],
    )
    for path in paths:
        documents = render(path)
        for document in documents:
            key = document["apiVersion"], document["kind"]
            assert key in checks, f"Missing pinned schema: {key}"
            errors = list(checks[key].iter_errors(document))
            if errors:
                error = errors[0]
                raise ValueError(
                    f"{path.name}/{document['metadata']['name']} {list(error.path)}: {error.message}"
                )
        item = {"resources_validated": len(documents)}
        if path.name.startswith("demo-") and path.name != "demo-common":
            item.update(demo_invariants(documents, path.name.removeprefix("demo-")))
            workers.append(item.pop("worker"))
        report["overlays"][path.relative_to(ROOT).as_posix()] = item
    assert workers and all(value == workers[0] for value in workers), (
        "Worker settings drift between conditions"
    )
    report["passed"] = True
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"passed": True, "overlays": len(paths), "output": str(args.output)}))


if __name__ == "__main__":
    main()

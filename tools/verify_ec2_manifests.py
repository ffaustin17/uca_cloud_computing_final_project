"""Render EC2 overlays and verify experiment/isolation boundaries without a cluster.

These checks catch placement drift and accidental autoscaler participation in fixed
trials. They do not establish live NetworkPolicy enforcement or node capacity.
Run with PyYAML available (the pinned cfn-lint environment includes it).
"""

import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def render(path: str) -> list[dict]:
    output = subprocess.run(
        ["kubectl", "kustomize", str(ROOT / path)],
        check=True, capture_output=True, text=True,
    ).stdout
    documents = [item for item in yaml.safe_load_all(output) if item]
    identities = [(d["kind"], d["metadata"].get("namespace"), d["metadata"]["name"])
                  for d in documents]
    assert len(identities) == len(set(identities)), f"Duplicate resources in {path}"
    return documents


def main() -> None:
    for path in ("base", "overlays/static-two", "overlays/autoscale", "overlays/two-vm"):
        render("infra/k8s/" + path)
    render("infra/monitoring")
    original_scaler = subprocess.run(
        ["git", "show", "HEAD:infra/k8s/overlays/autoscale/scaled-object.yaml"],
        cwd=ROOT, capture_output=True, text=True,
    )
    # The compatibility comparison runs before the relocation commit. Later runs
    # still verify every rendered overlay and all architecture assertions below.
    if original_scaler.returncode == 0:
        assert list(yaml.safe_load_all(original_scaler.stdout)) == list(yaml.safe_load_all(
            (ROOT / "infra/k8s/scaling/scaled-object.yaml").read_text(encoding="utf-8")))
    worker_settings = []
    for mode, replicas in (("static-one", 1), ("static-two", 2), ("autoscale", 1)):
        documents = render("infra/k8s/overlays/ec2-" + mode)
        scaling = [d for d in documents if d["kind"] in ("ScaledObject", "HorizontalPodAutoscaler")]
        assert len(scaling) == (1 if mode == "autoscale" else 0), mode
        for document in documents:
            kind = document["kind"]
            if kind not in ("Deployment", "StatefulSet", "Job"):
                continue
            name = document["metadata"]["name"]
            pod = document["spec"]["template"]["spec"]
            role = "compute" if name == "worker" else "infrastructure"
            assert pod["nodeSelector"] == {"lab-role": role}, (mode, name)
            assert not pod.get("hostNetwork"), (mode, name)
            if name == "worker":
                assert document["spec"]["replicas"] == replicas
                worker_settings.append(pod["containers"])
        policy = next(d for d in documents if d["metadata"]["name"] == "block-cloud-metadata-egress")
        assert policy["spec"]["podSelector"] == {}
        assert policy["spec"]["policyTypes"] == ["Egress"]
        exceptions = policy["spec"]["egress"][0]["to"][0]["ipBlock"]["except"]
        assert "169.254.169.254/32" in exceptions
    assert all(value == worker_settings[0] for value in worker_settings), "Worker limits/images drift"
    print("PASS: existing overlays render; EC2 placement, fixed/scaled modes, equal workers and metadata policy verified.")


if __name__ == "__main__":
    main()

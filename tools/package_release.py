"""Build a transferable linux/amd64 release from a clean, committed Git tree.

Requires Docker Compose, buildx, kubectl and PyYAML 6.0.3 on the packaging host.
Deployment uses only Python's standard library and Docker Compose.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from datetime import UTC, datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
INFRA_IMAGES = {
    "postgres": "postgres:17.7-alpine",
    "rabbitmq": "rabbitmq:4.2.1-management-alpine",
    "prometheus": "prom/prometheus:v3.2.1",
    "grafana": "grafana/grafana:11.6.0",
    "kube-state-metrics": "registry.k8s.io/kube-state-metrics/kube-state-metrics:v2.15.0",
}


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, encoding="utf-8", **kwargs)


def output(*args, **kwargs):
    return run(*args, capture_output=True, **kwargs).stdout.strip()


def sha256(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def json_file(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,47}", args.version):
        parser.error("Version must be 1..48 lowercase letters/digits/dots/hyphens")
    if output("git", "status", "--porcelain", cwd=ROOT):
        parser.error("Commit reviewed changes before packaging; tracked source must be clean")
    revision = output("git", "rev-parse", "HEAD", cwd=ROOT)
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    bundle = folder / "bundle"
    bundle.mkdir()
    source = folder / "build-source"
    source.mkdir()
    archive = bundle / "source.tar"
    run("git", "archive", "--format=tar", f"--output={archive}", revision, cwd=ROOT)
    with tarfile.open(archive) as handle:
        # Git controls the members; extraction still rejects links and unsafe paths.
        for member in handle.getmembers():
            if not (member.isfile() or member.isdir()):
                raise ValueError("Release source cannot contain links or special files")
        handle.extractall(source, filter="data")
    shutil.copyfile(source / "tools/deploy_release.py", bundle / "deploy.py")
    shutil.copyfile(source / "tools/deploy_release_kubernetes.py", bundle / "deploy-kubernetes.py")
    shutil.copyfile(source / "docs/RELEASE.md", bundle / "README.md")
    shutil.copytree(source / "infra/monitoring", bundle / "monitoring")
    images = {}
    for component in ("backend", "frontend"):
        tag = f"timesheet-release/{component}:{args.version}-{revision[:12]}"
        if subprocess.run(["docker", "image", "inspect", tag], capture_output=True).returncode == 0:
            raise ValueError(f"Immutable release tag already exists: {tag}")
        run(
            "docker",
            "buildx",
            "build",
            "--platform=linux/amd64",
            "--load",
            "--provenance=false",
            "--build-arg",
            f"RELEASE_VERSION={args.version}",
            "--build-arg",
            f"SOURCE_REVISION={revision}",
            "--tag",
            tag,
            str(source / component),
        )
        images[component] = {"reference": tag}
    for component, tag in INFRA_IMAGES.items():
        inspected = subprocess.run(["docker", "image", "inspect", tag], capture_output=True)
        if inspected.returncode != 0:
            run("docker", "pull", "--platform=linux/amd64", tag)
        item = json.loads(output("docker", "image", "inspect", tag))[0]
        reference = f"timesheet-release/{component}:sha-{item['Id'].split(':')[1][:16]}"
        run("docker", "tag", tag, reference)
        images[component] = {"reference": reference, "upstream": tag}
    for component, image in images.items():
        info = json.loads(output("docker", "image", "inspect", image["reference"]))[0]
        if (info["Os"], info["Architecture"]) != ("linux", "amd64"):
            raise ValueError(f"Wrong platform: {component}")
        image.update(
            id=info["Id"], platform="linux/amd64", repo_digests=info.get("RepoDigests", [])
        )
    run(
        "docker",
        "image",
        "save",
        "--output",
        str(bundle / "images.tar"),
        *(item["reference"] for item in images.values()),
    )
    environment = {
        **os.environ,
        "WORK_MODEL": "none",
        "WORK_ITERATIONS": "0",
        "WORK_DELAY_SECONDS": "0",
        "WORK_BASE_SECONDS": "1",
        "WORK_SECONDS_PER_ROW": "0.02",
        "WORK_MAX_SECONDS": "18",
        "PUBLISH_INTERVAL_SECONDS": "1",
        "PUBLISH_BATCH_SIZE": "100",
        "JWT_SECRET": "RELEASE_PLACEHOLDER",
        "DEMO_FIXTURE_FILE": str(folder / "private/fixture.json"),
        "DEMO_OPERATOR_TOKEN_FILE": str(folder / "private/operator.token"),
        "DEMO_PUBLISHER_TOKEN_FILE": str(folder / "private/publisher.token"),
        "DEMO_GRAFANA_ADMIN_FILE": str(folder / "private/grafana.token"),
    }
    template = json.loads(
        output(
            "docker",
            "compose",
            "-f",
            str(source / "infra/compose.yaml"),
            "-f",
            str(source / "infra/compose.demo.yaml"),
            "-f",
            str(source / "infra/compose.monitoring.yaml"),
            "config",
            "--format",
            "json",
            env=environment,
        )
    )
    # Replace machine-specific bind paths. Credentials are generated only at install time.
    for service in template["services"].values():
        service.pop("build", None)
        service.get("depends_on", {}).pop("migrate", None)
        for mount in service.get("volumes", []):
            if mount["type"] == "bind":
                mount["source"] = (
                    "@BUNDLE@/monitoring/"
                    + Path(mount["source"]).relative_to(source / "infra/monitoring").as_posix()
                )
    for name, item in template.get("secrets", {}).items():
        item["file"] = "@PRIVATE@/" + Path(item["file"]).name
    for section in ("volumes", "networks"):
        for item in template.get(section, {}).values():
            item.pop("name", None)
    template.pop("name", None)
    json_file(bundle / "compose-template.json", template)
    k8s = bundle / "kubernetes"
    k8s.mkdir()
    for overlay in ("demo-static-one", "demo-static-two", "demo-static-four", "demo-autoscale"):
        documents = list(
            yaml.safe_load_all(
                output("kubectl", "kustomize", str(source / "infra/k8s/overlays" / overlay))
            )
        )
        for doc in documents:
            spec = doc.get("spec", {})
            pod = spec.get("template", {}).get("spec", {})
            for container in pod.get("containers", []):
                for name, image in images.items():
                    if container["image"].split("@")[0] in (
                        f"timesheet-lab/{name}:0.1.0",
                        image.get("upstream"),
                    ):
                        container["image"] = image["reference"]
                        container["imagePullPolicy"] = "Never"
            if doc["kind"] == "Job":
                doc["metadata"]["name"] = "migrate-" + revision[:12] + "-" + args.version[:20]
                doc["spec"]["backoffLimit"] = 0
        json_file(k8s / f"{overlay}.json", {"apiVersion": "v1", "kind": "List", "items": documents})
    # The schema head is obtained from the actual built image, not a hardcoded assumption.
    schema = output(
        "docker", "run", "--rm", images["backend"]["reference"], "alembic", "heads"
    ).split()[0]
    manifest = {
        "format": 1,
        "release": args.version,
        "source_revision": revision,
        "built_at": datetime.now(UTC).isoformat(),
        "schema_revision": schema,
        "images": images,
        "configuration": "compose-v1/demo-one-to-four-v1",
        "build_tools": {
            "python": sys.version.split()[0],
            "pyyaml": yaml.__version__,
            "docker": output(
                "docker", "version", "--format", "{{.Client.Version}}/{{.Server.Version}}"
            ),
            "buildx": output("docker", "buildx", "version"),
            "kubectl": json.loads(output("kubectl", "version", "--client", "-o", "json"))[
                "clientVersion"
            ]["gitVersion"],
        },
        "prerequisites": {
            "python": ">=3.12",
            "docker": "27.4.0 or compatible",
            "compose": output("docker", "compose", "version", "--short"),
            "kubernetes_planned": "K3s v1.36.6+k3s1; KEDA 2.21.1; Helm 3.22.1",
            "keda": "Pinned chart/images remain node-bootstrap prerequisites; not in images.tar",
        },
        "source_pins": {
            name: sha256(source / name)
            for name in (
                "backend/uv.lock",
                "frontend/package-lock.json",
                "backend/Dockerfile",
                "frontend/Dockerfile",
                "infra/aws/bootstrap-node.sh",
                "infra/aws/install-keda.sh",
            )
        },
    }
    json_file(bundle / "manifest.json", manifest)
    json_file(
        bundle / "checksums.json",
        {
            p.relative_to(bundle).as_posix(): sha256(p)
            for p in sorted(bundle.rglob("*"))
            if p.is_file()
        },
    )
    print(
        json.dumps(
            {
                "bundle": str(bundle),
                "release": args.version,
                "source_revision": revision,
                "manifest_sha256": sha256(bundle / "manifest.json"),
            }
        )
    )


if __name__ == "__main__":
    main()

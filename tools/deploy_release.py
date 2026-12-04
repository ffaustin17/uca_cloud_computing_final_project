"""Install/verify/update a checksummed local release with a private deployment journal.

Portable Python standard library only. No checkout, application JWT or demo control
command is granted infrastructure authority. Updates require idle application data
and the same Alembic head; backups are retained and never restored automatically.
"""

import argparse
import copy
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path


def sha256(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def save(path, value):
    """Atomically replace private state; a failed rollout leaves its previous pointer intact."""
    save_text(path, json.dumps(value, indent=2, sort_keys=True) + "\n")


def save_text(path, content):
    """A process interruption never leaves a partially written secret at its final path."""
    temporary = path.with_suffix(".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


@contextmanager
def lock(folder):
    """The OS releases this lock on process death; interrupted journals remain resumable."""
    with (folder / ".deploy.lock").open("a+b") as handle:
        handle.seek(0)
        handle.write(b"0")
        handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def validate_bundle(folder):
    inventory = json.loads((folder / "checksums.json").read_text(encoding="utf-8"))
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    if actual != set(inventory) | {"checksums.json"}:
        raise ValueError("Bundle inventory differs; keep private files outside the release")
    for name, expected in inventory.items():
        unresolved = folder / name
        path = unresolved.resolve()
        if not path.is_relative_to(folder.resolve()) or unresolved.is_symlink():
            raise ValueError("Unsafe bundle inventory path")
        if sha256(path) != expected:
            raise ValueError(f"Release checksum mismatch: {name}")
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["format"] != 1:
        raise ValueError("Unsupported release format")
    return manifest


class Deployment:
    def __init__(self, folder, bundle):
        self.folder, self.bundle = folder.resolve(), bundle.resolve()
        self.manifest = validate_bundle(self.bundle)
        self.state_path = self.folder / "deployment.json"
        self.state = json.loads(self.state_path.read_text()) if self.state_path.exists() else None

    def command(self, *arguments, input=None):
        result = subprocess.run(
            arguments, input=input, capture_output=True, text=True, encoding="utf-8"
        )
        # Raw output can include application values. It stays in the private directory.
        with (self.folder / "commands.private.log").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(list(arguments)) + "\n" + result.stdout + result.stderr + "\n")
        if result.returncode:
            raise RuntimeError(f"Command failed ({arguments[0]}); inspect private deployment log")
        return result.stdout.strip()

    def compose(self, *arguments, **kwargs):
        return self.command(
            "docker",
            "compose",
            "--project-name",
            self.state["project"],
            "--file",
            str(self.folder / "compose.private.json"),
            *arguments,
            **kwargs,
        )

    def checkpoint(self, phase):
        self.state["phase"] = phase
        self.state["updated_at"] = datetime.now(UTC).isoformat()
        save(self.state_path, self.state)
        print(f"Deployment phase: {phase}", flush=True)

    def assert_owned(self):
        """Fail closed before touching any pre-existing project containers or volumes."""
        project = self.state["project"]
        for kind, list_args, label in (
            ("container", ("ps", "-aq"), "com.docker.compose.project"),
            ("volume", ("volume", "ls", "-q"), "com.docker.compose.project"),
            ("network", ("network", "ls", "-q"), "com.docker.compose.project"),
        ):
            found = self.command(
                "docker", *list_args, "--filter", f"label={label}={project}"
            ).split()
            for identity in found:
                key = ".Config.Labels" if kind == "container" else ".Labels"
                owner = self.command(
                    "docker",
                    kind,
                    "inspect",
                    "--format",
                    "{{index " + key + ' "org.timesheet.deployment"}}',
                    identity,
                )
                if owner != self.state["owner"]:
                    raise ValueError("Project contains resources owned by another deployment")

    def secrets_fingerprint(self):
        names = ("credentials.private.json", "operator.token", "publisher.token", "grafana.token")
        return hashlib.sha256("".join(sha256(self.folder / p) for p in names).encode()).hexdigest()

    def initialize(self, project, port_base):
        if not re.fullmatch(r"timesheet-release-[a-z0-9-]{1,35}", project):
            raise ValueError("Use a unique project beginning timesheet-release-")
        if not 1024 <= port_base <= 65527:
            raise ValueError("Port base must be 1024..65527 (eight loopback ports)")
        if any(
            (self.folder / name).exists()
            for name in (
                "credentials.private.json",
                "operator.token",
                "publisher.token",
                "grafana.token",
            )
        ):
            raise ValueError("Private files exist without a journal; inspect before initialization")
        self.state = {
            "format": 1,
            "project": project,
            "owner": secrets.token_hex(16),
            "port_base": port_base,
            "active": None,
            "pending": None,
            "demo_enabled": False,
        }
        self.assert_owned()
        self.checkpoint("initializing")
        self.complete_initialization()

    def complete_initialization(self):
        """Resume only the recorded initial secret creation; existing values are preserved."""
        if not (self.folder / "credentials.private.json").exists():
            credentials = {key: secrets.token_hex(32) for key in ("database", "broker", "jwt")}
            save(self.folder / "credentials.private.json", credentials)
        for name in ("operator", "publisher", "grafana"):
            path = self.folder / f"{name}.token"
            if path.exists():
                continue
            save_text(path, secrets.token_hex(32))
            if os.name != "nt":
                # Compose mounts file secrets with host modes. Parent remains operator-only.
                path.chmod(0o444)
        self.state["secrets_sha256"] = self.secrets_fingerprint()
        self.checkpoint("initialized")

    def render(self):
        template = (self.bundle / "compose-template.json").read_text(encoding="utf-8")
        template = template.replace("@BUNDLE@", self.bundle.as_posix()).replace(
            "@PRIVATE@", self.folder.as_posix()
        )
        config = json.loads(template)
        credentials = json.loads((self.folder / "credentials.private.json").read_text())
        images = self.manifest["images"]
        base = self.state["port_base"]
        ports = {
            "postgres": [(0, 5432)],
            "rabbitmq": [(1, 5672), (2, 15672)],
            "api": [(3, 8000)],
            "frontend": [(4, 80)],
            "demo-controller": [(5, 9010)],
            "grafana": [(6, 3000)],
            "prometheus": [(7, 9090)],
        }
        for name, service in config["services"].items():
            component = name if name in images else "backend"
            service["image"] = images[component]["reference"]
            service["pull_policy"] = "never"
            service.setdefault("labels", {})["org.timesheet.deployment"] = self.state["owner"]
            if name in ("migrate", "api", "publisher", "worker"):
                service.setdefault("environment", {}).update(
                    {
                        "DATABASE_URL": f"postgresql+psycopg://lab:{credentials['database']}@postgres:5432/timesheet",
                        "AMQP_URL": f"amqp://lab:{credentials['broker']}@rabbitmq:5672/%2F",
                        "JWT_SECRET": credentials["jwt"],
                    }
                )
            if name in ports:
                service["ports"] = [
                    f"127.0.0.1:{base + offset}:{target}" for offset, target in ports[name]
                ]
        config["services"]["postgres"]["environment"]["POSTGRES_PASSWORD"] = credentials["database"]
        config["services"]["rabbitmq"]["environment"]["RABBITMQ_DEFAULT_PASS"] = credentials[
            "broker"
        ]
        if not self.state["demo_enabled"]:
            publisher = config["services"]["publisher"]
            publisher["environment"].pop("DEMO_CONTROL_URL", None)
            publisher["environment"].pop("DEMO_PUBLISHER_TOKEN_FILE", None)
            publisher.pop("secrets", None)
        config["services"]["migrate"]["profiles"] = ["tools"]
        config["services"]["demo-controller"]["profiles"] = ["demo"]
        seed = copy.deepcopy(config["services"]["api"])
        for key in ("ports", "healthcheck", "depends_on", "restart"):
            seed.pop(key, None)
        seed["profiles"] = ["tools"]
        seed["environment"] = {}
        seed["working_dir"] = "/work"
        fixture_directory = self.folder / "artifacts"
        fixture_directory.mkdir(exist_ok=True, mode=0o700)
        seed["volumes"] = [
            {"type": "bind", "source": fixture_directory.as_posix(), "target": "/work/artifacts"}
        ]
        if os.name != "nt":
            seed["user"] = f"{os.getuid()}:{os.getgid()}"
        config["services"]["seed"] = seed
        for section in ("volumes", "networks"):
            for item in config.get(section, {}).values():
                item.setdefault("labels", {})["org.timesheet.deployment"] = self.state["owner"]
        save(self.folder / "compose.private.json", config)

    def load_images(self):
        for image in self.manifest["images"].values():
            existing = subprocess.run(
                ["docker", "image", "inspect", "--format", "{{.Id}}", image["reference"]],
                capture_output=True,
                text=True,
            )
            if existing.returncode == 0 and existing.stdout.strip() != image["id"]:
                raise ValueError("Existing immutable image alias has different content")
        self.command("docker", "image", "load", "--input", str(self.bundle / "images.tar"))
        for image in self.manifest["images"].values():
            identity = self.command(
                "docker", "image", "inspect", "--format", "{{.Id}}", image["reference"]
            )
            if identity != image["id"]:
                raise ValueError("Loaded image identity differs from manifest")

    def snapshot(self):
        value = self.compose(
            "run",
            "--rm",
            "--no-deps",
            "-T",
            "migrate",
            "python",
            "-m",
            "timesheet_lab.demo.operator_db",
            input='{"action":"release_snapshot"}',
        )
        return json.loads(value.splitlines()[-1])

    def backup(self):
        name = "database-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f") + ".dump"
        path = self.folder / name
        with path.open("xb") as handle:
            result = subprocess.run(
                [
                    "docker",
                    "compose",
                    "-p",
                    self.state["project"],
                    "-f",
                    str(self.folder / "compose.private.json"),
                    "exec",
                    "-T",
                    "postgres",
                    "pg_dump",
                    "-U",
                    "lab",
                    "-d",
                    "timesheet",
                    "-Fc",
                ],
                stdout=handle,
                stderr=subprocess.PIPE,
            )
        if result.returncode or path.stat().st_size == 0:
            raise RuntimeError("Database backup failed; application remains quiesced")
        self.state["backup"] = {"file": name, "sha256": sha256(path)}

    def verify(self):
        self.assert_owned()
        if self.secrets_fingerprint() != self.state["secrets_sha256"]:
            raise ValueError("Private credentials changed; coordinate rotation separately")
        expected = {key: self.manifest[key] for key in ("release", "source_revision")}
        base = self.state["port_base"]
        for port, route in ((base + 3, "/version"), (base + 4, "/version.json")):
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{route}", timeout=10) as response:
                if json.load(response) != expected:
                    raise ValueError("HTTP deployed version differs from release")
        for port, route in (
            (base + 3, "/health/ready"),
            (base + 6, "/api/health"),
            (base + 7, "/-/ready"),
        ):
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{route}", timeout=10) as response:
                if response.status != 200:
                    raise ValueError("Release HTTP service is not ready")
        services = [
            "postgres",
            "rabbitmq",
            "api",
            "publisher",
            "worker",
            "frontend",
            "grafana",
            "prometheus",
        ]
        if self.state["demo_enabled"]:
            services.append("demo-controller")
        for service in services:
            ids = self.compose("ps", "-q", service).split()
            if not ids:
                raise ValueError(f"Service has no running container: {service}")
            component = service if service in self.manifest["images"] else "backend"
            for identity in ids:
                raw = self.command(
                    "docker", "inspect", "--format", "{{json .State}}|{{.Image}}", identity
                )
                state, image = raw.rsplit("|", 1)
                state = json.loads(state)
                if (
                    not state["Running"]
                    or state.get("Health", {}).get("Status", "healthy") != "healthy"
                ):
                    raise ValueError(f"Service is not healthy: {service}")
                if image != self.manifest["images"][component]["id"]:
                    raise ValueError(f"Container image differs: {service}")
                if service == "demo-controller":
                    environment = json.loads(
                        self.command(
                            "docker", "inspect", "--format", "{{json .Config.Env}}", identity
                        )
                    )
                    if any(
                        value.startswith(("DATABASE_URL=", "AMQP_URL=", "JWT_SECRET="))
                        for value in environment
                    ):
                        raise ValueError("API-only controller received backend credentials")
        snapshot = self.snapshot()
        if snapshot["schema_revision"] != self.manifest["schema_revision"]:
            raise ValueError("Installed database schema differs from release")
        return {
            **expected,
            "images_match": True,
            "credentials_preserved": True,
            "controller_api_only": self.state["demo_enabled"],
            "database": snapshot,
            "project": self.state["project"],
        }

    def stop(self):
        """Include opt-in controllers and verify actual project state before reporting success."""
        self.assert_owned()
        self.compose("--profile", "*", "stop", "--timeout", "65")
        running = self.command(
            "docker",
            "ps",
            "-q",
            "--filter",
            f"label=com.docker.compose.project={self.state['project']}",
        )
        if running:
            raise RuntimeError("Owned containers remain running; shutdown is incomplete")
        return {"stopped": True, "volumes_retained": True}

    def rollout(self, action, resume=False):
        target = {
            "bundle": str(self.bundle),
            "manifest_sha256": sha256(self.bundle / "manifest.json"),
            **{
                key: self.manifest[key] for key in ("release", "source_revision", "schema_revision")
            },
        }
        if self.state["pending"]:
            if (
                not resume
                or self.state["pending"] != target
                or self.state.get("pending_action", action) != action
            ):
                raise ValueError("Interrupted rollout: resume using the identical target bundle")
        elif action == "update":
            if not self.state["active"]:
                raise ValueError("No verified installation; resume install instead")
            if self.state["active"]["schema_revision"] != target["schema_revision"]:
                raise ValueError(
                    "Schema-changing update requires a reviewed migration/restore procedure"
                )
            request = urllib.request.Request(
                f"http://127.0.0.1:{self.state['port_base'] + 5}/v1/status",
                headers={
                    "Authorization": "Bearer "
                    + (self.folder / "operator.token").read_text().strip()
                },
            )
            with urllib.request.urlopen(request, timeout=10) as response:
                control = json.load(response)
            session = control["session"]
            if (
                control["fault_active"]
                or control["operation"]
                or (
                    session
                    and (session["desired"] == "run" or session["counts"]["unresolved_requests"])
                )
            ):
                raise ValueError("Finish/drain presenter scenarios before updating")
            self.state.pop("before", None)
        self.assert_owned()
        if self.secrets_fingerprint() != self.state["secrets_sha256"]:
            raise ValueError("Credentials changed")
        self.state["pending"] = target
        self.state["pending_action"] = action
        self.checkpoint("preparing-" + action)
        if action == "update" and "before" not in self.state:
            # Stop admissions first. Publisher/workers remain available to finish accepted work.
            self.compose("stop", "frontend", "api")
            deadline = time.monotonic() + 180
            while True:
                before = self.snapshot()
                if not before["unfinished"] and not before["unpublished"]:
                    break
                if time.monotonic() >= deadline:
                    raise ValueError(
                        "Drain timed out; restore previous app and resolve work before update"
                    )
                time.sleep(2)
            self.compose("stop", "demo-controller", "publisher", "worker")
            self.state["before"] = self.snapshot()
            self.backup()
            self.checkpoint("backed-up")
        self.checkpoint("loading-images")
        self.load_images()
        self.render()
        self.checkpoint("starting-stateful-services")
        self.compose("up", "-d", "--wait", "--wait-timeout", "180", "postgres", "rabbitmq")
        self.checkpoint("migrating")
        self.compose(
            "run",
            "--rm",
            "--no-deps",
            "-T",
            "migrate",
            "alembic",
            "upgrade",
            self.manifest["schema_revision"],
        )
        self.checkpoint("starting-application")
        self.compose(
            "up",
            "-d",
            "--wait",
            "--wait-timeout",
            "180",
            "api",
            "publisher",
            "worker",
            "frontend",
            "prometheus",
            "grafana",
        )
        if not self.state["demo_enabled"]:
            self.checkpoint("seeding-fixtures")
            stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
            self.compose(
                "run",
                "--rm",
                "--no-deps",
                "-T",
                "seed",
                "python",
                "-m",
                "timesheet_lab.demo.data_cli",
                "seed",
                "--base-url",
                "http://api:8000",
                "--namespace",
                "release_demo",
                "--state-file",
                "artifacts/fixture.json",
                "--output",
                f"artifacts/seed-{stamp}.json",
            )
            self.state["demo_enabled"] = True
            # Compose secrets refer to this stable private path; the seeder owns artifacts/.
            (self.folder / "fixture.json").write_bytes(
                (self.folder / "artifacts/fixture.json").read_bytes()
            )
            if os.name != "nt":
                (self.folder / "fixture.json").chmod(0o444)
            self.checkpoint("activating-demo")
            self.render()
        self.compose("up", "-d", "--wait", "--wait-timeout", "180", "demo-controller", "publisher")
        self.checkpoint("verifying")
        result = self.verify()
        if (
            action == "update"
            and result["database"]["data_sha256"] != self.state["before"]["data_sha256"]
        ):
            raise ValueError(
                "Application data changed during update; verified release pointer unchanged"
            )
        self.state["previous"] = self.state["active"]
        self.state["active"], self.state["pending"] = target, None
        self.state.pop("pending_action", None)
        self.state["verification"] = result
        self.checkpoint("verified")
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "update", "verify", "status", "stop"))
    parser.add_argument("--bundle", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--deployment", type=Path, required=True)
    parser.add_argument("--project")
    parser.add_argument("--port-base", type=int, default=48120)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    folder, bundle = args.deployment.resolve(), args.bundle.resolve()
    if folder.is_relative_to(bundle) or bundle.is_relative_to(folder):
        parser.error("Keep the private deployment directory separate from the release bundle")
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    with lock(folder):
        deployment = Deployment(folder, bundle)
        if args.action == "install" and deployment.state is None:
            if not args.project:
                parser.error("Initial install requires --project")
            deployment.initialize(args.project, args.port_base)
        elif deployment.state is None:
            parser.error("No private deployment journal")
        elif args.action == "install" and (deployment.state["active"] or not args.resume):
            parser.error("Existing deployment: use update or install --resume")
        if args.action == "install" and deployment.state.get("phase") == "initializing":
            deployment.complete_initialization()
        if args.action in ("install", "update"):
            result = deployment.rollout(args.action, args.resume)
        elif args.action == "verify":
            result = deployment.verify()
        elif args.action == "stop":
            result = deployment.stop()
        else:
            result = {
                key: deployment.state.get(key) for key in ("project", "phase", "active", "pending")
            }
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print(f"Deployment stopped: {error}", file=sys.stderr)
        raise SystemExit(1) from None

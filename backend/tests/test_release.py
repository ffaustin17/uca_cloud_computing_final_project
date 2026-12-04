"""Release integrity and rollout failure boundaries; integration uses real PostgreSQL."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def module(name):
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
        result = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(result)
        return result
    finally:
        sys.path.pop(0)


def bundle(tmp_path):
    release = module("deploy_release")
    folder = tmp_path / "bundle"
    folder.mkdir()
    release.save(
        folder / "manifest.json",
        {
            "format": 1,
            "release": "test-r1",
            "source_revision": "a" * 40,
            "schema_revision": "0001",
            "images": {},
        },
    )
    release.save(
        folder / "checksums.json", {"manifest.json": release.sha256(folder / "manifest.json")}
    )
    return release, folder


def test_inventory_rejects_corruption_extra_files_and_traversal(tmp_path):
    release, folder = bundle(tmp_path)
    assert release.validate_bundle(folder)["release"] == "test-r1"
    (folder / "credentials.json").write_text("private")
    with pytest.raises(ValueError, match="inventory differs"):
        release.validate_bundle(folder)
    (folder / "credentials.json").unlink()
    (folder / "manifest.json").write_text("corrupted")
    with pytest.raises(ValueError, match="checksum mismatch"):
        release.validate_bundle(folder)
    release.save(folder / "checksums.json", {"../outside": "0" * 64})
    with pytest.raises(ValueError):
        release.validate_bundle(folder)


def test_initialization_refuses_project_collision_before_creating_credentials(
    tmp_path, monkeypatch
):
    release, folder = bundle(tmp_path)
    private = tmp_path / "private"
    private.mkdir()
    deployment = release.Deployment(private, folder)
    monkeypatch.setattr(
        deployment,
        "command",
        lambda *args, **kw: "foreign" if "inspect" in args else "existing-resource",
    )
    with pytest.raises(ValueError, match="another deployment"):
        deployment.initialize("timesheet-release-collision", 48120)
    assert not (private / "credentials.private.json").exists()


def test_migration_failure_retains_target_without_starting_apps_then_resumes(tmp_path, monkeypatch):
    release, folder = bundle(tmp_path)
    private = tmp_path / "private"
    private.mkdir()
    deployment = release.Deployment(private, folder)
    deployment.state = {
        "active": None,
        "pending": None,
        "demo_enabled": True,
        "secrets_sha256": "same",
    }
    calls = []
    monkeypatch.setattr(deployment, "assert_owned", lambda: None)
    monkeypatch.setattr(deployment, "secrets_fingerprint", lambda: "same")
    monkeypatch.setattr(deployment, "load_images", lambda: None)
    monkeypatch.setattr(deployment, "render", lambda: None)

    def compose(*args, **kwargs):
        calls.append(args)
        if "alembic" in args:
            raise RuntimeError("deliberate migration failure")

    monkeypatch.setattr(deployment, "compose", compose)
    with pytest.raises(RuntimeError, match="migration failure"):
        deployment.rollout("install")
    saved = json.loads((private / "deployment.json").read_text())
    assert saved["phase"] == "migrating" and saved["active"] is None
    assert saved["pending"]["release"] == "test-r1"
    assert not any("api" in call for call in calls)
    with pytest.raises(ValueError, match="Interrupted rollout"):
        deployment.rollout("install")
    monkeypatch.setattr(deployment, "compose", lambda *args, **kwargs: calls.append(args))
    monkeypatch.setattr(deployment, "verify", lambda: {"database": {"data_sha256": "data"}})
    deployment.rollout("install", resume=True)
    assert deployment.state["active"]["release"] == "test-r1"
    assert deployment.state["pending"] is None


def test_schema_changing_update_rejected_before_mutation(tmp_path):
    release, folder = bundle(tmp_path)
    private = tmp_path / "private"
    private.mkdir()
    deployment = release.Deployment(private, folder)
    deployment.state = {"pending": None, "active": {"schema_revision": "other"}}
    with pytest.raises(ValueError, match="Schema-changing"):
        deployment.rollout("update")
    assert not (private / "deployment.json").exists()


def test_stop_includes_all_profiles_and_checks_actual_running_state(tmp_path, monkeypatch):
    release, folder = bundle(tmp_path)
    private = tmp_path / "private"
    private.mkdir()
    deployment = release.Deployment(private, folder)
    deployment.state = {"project": "timesheet-release-gate7-stop"}
    calls = []
    monkeypatch.setattr(deployment, "assert_owned", lambda: None)
    monkeypatch.setattr(deployment, "compose", lambda *args: calls.append(args))
    monkeypatch.setattr(deployment, "command", lambda *args: "still-running-controller")
    with pytest.raises(RuntimeError, match="shutdown is incomplete"):
        deployment.stop()
    assert calls == [("--profile", "*", "stop", "--timeout", "65")]
    monkeypatch.setattr(deployment, "command", lambda *args: "")
    assert deployment.stop() == {"stopped": True, "volumes_retained": True}


def test_interrupted_initial_secret_creation_resumes_without_rotation(tmp_path, monkeypatch):
    release, folder = bundle(tmp_path)
    private = tmp_path / "private"
    private.mkdir()
    deployment = release.Deployment(private, folder)
    monkeypatch.setattr(deployment, "assert_owned", lambda: None)
    original = release.save_text

    def interrupted(path, content):
        if path.name == "publisher.token":
            raise OSError("injected interruption")
        original(path, content)

    monkeypatch.setattr(release, "save_text", interrupted)
    with pytest.raises(OSError, match="injected"):
        deployment.initialize("timesheet-release-new", 48120)
    credentials = (private / "credentials.private.json").read_bytes()
    operator = (private / "operator.token").read_bytes()
    assert json.loads((private / "deployment.json").read_text())["phase"] == "initializing"
    monkeypatch.setattr(release, "save_text", original)
    deployment.complete_initialization()
    assert (private / "credentials.private.json").read_bytes() == credentials
    assert (private / "operator.token").read_bytes() == operator
    assert deployment.state["phase"] == "initialized"


def test_kubernetes_migration_gate_and_delayed_publisher_control(tmp_path):
    release, folder = bundle(tmp_path)
    kubernetes = module("deploy_release_kubernetes")
    destination = folder / "kubernetes"
    destination.mkdir()
    docs = [
        {"kind": "Job", "metadata": {"name": "migrate-test"}, "spec": {}},
        *[
            {
                "kind": "Deployment",
                "metadata": {"name": name},
                "spec": {
                    "template": {
                        "spec": {
                            "containers": [
                                {
                                    "name": name,
                                    "env": [{"name": "DEMO_CONTROL_URL"}],
                                    "volumeMounts": [],
                                }
                            ],
                            "volumes": [],
                        }
                    }
                },
            }
            for name in ("api", "publisher", "demo-controller")
        ],
    ]
    release.save(destination / "demo-static-one.json", {"items": docs})
    release.save(
        folder / "checksums.json",
        {
            p.relative_to(folder).as_posix(): release.sha256(p)
            for p in folder.rglob("*")
            if p.is_file() and p.name != "checksums.json"
        },
    )
    plan = kubernetes.prepare(folder, tmp_path / "plan", "demo-static-one")
    commands = plan["core_install_or_quiesced_update"]
    wait = next(i for i, call in enumerate(commands) if "job/migrate-test" in call)
    app = next(i for i, call in enumerate(commands) if "application.json" in call)
    assert wait < app
    application = json.loads((tmp_path / "plan/application.json").read_text())["items"]
    assert all(d["metadata"]["name"] != "demo-controller" for d in application)
    pub = next(d for d in application if d["metadata"]["name"] == "publisher")
    assert "env" not in pub["spec"]["template"]["spec"]["containers"][0]
    activation = json.loads((tmp_path / "plan/demo.json").read_text())["items"]
    assert {d["metadata"]["name"] for d in activation} == {"demo-controller", "publisher"}


def test_controller_and_api_only_seeder_receive_no_backend_credentials(tmp_path):
    release, folder = bundle(tmp_path)
    private = tmp_path / "private"
    private.mkdir()
    release.save(
        folder / "compose-template.json",
        {
            "services": {
                name: {"environment": {}}
                for name in (
                    "api",
                    "publisher",
                    "worker",
                    "migrate",
                    "demo-controller",
                    "postgres",
                    "rabbitmq",
                )
            },
            "networks": {"default": {}},
            "volumes": {},
        },
    )
    release.save(
        folder / "checksums.json",
        {
            p.name: release.sha256(p)
            for p in folder.iterdir()
            if p.is_file() and p.name != "checksums.json"
        },
    )
    deployment = release.Deployment(private, folder)
    deployment.manifest["images"] = {
        name: {"reference": name} for name in ("backend", "postgres", "rabbitmq")
    }
    deployment.state = {"port_base": 48120, "owner": "test-owner", "demo_enabled": False}
    release.save(
        private / "credentials.private.json",
        {"database": "db-private", "broker": "mq-private", "jwt": "jwt-private"},
    )
    deployment.render()
    services = json.loads((private / "compose.private.json").read_text())["services"]
    for name in ("api", "publisher", "worker", "migrate"):
        assert "DATABASE_URL" in services[name]["environment"]
    for name in ("demo-controller", "seed"):
        assert not set(services[name]["environment"]) & {"DATABASE_URL", "AMQP_URL", "JWT_SECRET"}
    assert services["seed"]["volumes"] == [
        {"type": "bind", "source": (private / "artifacts").as_posix(), "target": "/work/artifacts"}
    ]


@pytest.mark.integration
def test_release_fingerprint_covers_data_without_exposing_values(client):
    from timesheet_lab.demo.operator_db import execute

    first = execute({"action": "release_snapshot"})
    response = client.post(
        "/auth/signup",
        json={
            "username": "releaseuser",
            "email": "release@example.com",
            "password": "private-test-password",
        },
    )
    assert response.status_code == 201
    second = execute({"action": "release_snapshot"})
    assert first["data_sha256"] != second["data_sha256"]
    assert second["counts"]["users"] == 1 and second["schema_revision"] == "0001"
    assert execute({"action": "release_snapshot"}) == second
    assert "private-test-password" not in json.dumps(second)
    assert client.get("/version").json() == {"release": "development", "source_revision": "unknown"}

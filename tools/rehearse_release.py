"""Real, narrowly scoped Gate 7 acceptance against newly owned release projects.

Private state records bearer tokens for preservation checks. Evidence contains
only counts/hashes/identities. No action accepts historical lab project names.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import httpx
from deploy_release import Deployment, lock, save
from timesheet_lab.demo.data_cli import authenticate, verify_exports
from timesheet_lab.demo.fixtures import build_persona


def control(deployment):
    token = (deployment.folder / "operator.token").read_text().strip()
    response = httpx.get(
        f"http://127.0.0.1:{deployment.state['port_base'] + 5}/v1/status",
        headers={"Authorization": "Bearer " + token},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def volumes(deployment):
    return sorted(
        deployment.command(
            "docker",
            "volume",
            "ls",
            "-q",
            "--filter",
            f"label=com.docker.compose.project={deployment.state['project']}",
        ).split()
    )


def capture(deployment, state_file):
    if state_file.exists():
        raise ValueError("Use a fresh private acceptance state")
    fixtures = json.loads((deployment.folder / "artifacts/fixture.json").read_text())
    state = {"results": [], "headers": {}}
    with httpx.Client(
        base_url=f"http://127.0.0.1:{deployment.state['port_base'] + 3}", timeout=30
    ) as client:
        for key, credentials in fixtures["personas"].items():
            verify_exports(
                client,
                build_persona(key, fixtures["seed"]),
                credentials,
                ["month"],
                state["results"],
                lambda: save(state_file, state),
            )
            authenticate(client, credentials)
            state["headers"][key] = client.headers["Authorization"]
    state["database"] = deployment.snapshot()
    state["secrets_sha256"] = deployment.secrets_fingerprint()
    state["volumes"] = volumes(deployment)
    state["controller_id"] = control(deployment)["controller_id"]
    save(state_file, state)
    return check(deployment, state_file)


def check(deployment, state_file):
    state = json.loads(state_file.read_text())
    verification = deployment.verify()
    assert verification["database"]["data_sha256"] == state["database"]["data_sha256"]
    assert deployment.secrets_fingerprint() == state["secrets_sha256"]
    assert volumes(deployment) == state["volumes"]
    assert control(deployment)["controller_id"] == state["controller_id"]
    checked = 0
    base = f"http://127.0.0.1:{deployment.state['port_base'] + 3}"
    with httpx.Client(base_url=base, timeout=15) as client:
        for item in state["results"]:
            authorization = state["headers"][item["persona"]]
            client.headers["Authorization"] = authorization
            assert client.get("/auth/me").status_code == 200
            for task in item["tasks"]:
                route = f"/exports/{item['request_id']}/files/{task['task_id']}"
                response = client.get(route)
                assert response.status_code == 200
                assert hashlib.sha256(response.content).hexdigest() == task["sha256"]
                other = next(
                    value for key, value in state["headers"].items() if key != item["persona"]
                )
                assert client.get(route, headers={"Authorization": other}).status_code == 404
                checked += 1
    return {
        "passed": True,
        "release": verification["release"],
        "verified_files": checked,
        "old_jwts_valid": True,
        "owner_isolation": True,
        "data_unchanged": True,
        "credentials_preserved": True,
        "volumes_preserved": True,
        "controller_preserved": True,
        "data_sha256": state["database"]["data_sha256"],
    }


def migration_failure(deployment):
    """Inject/repair an unknown Alembic head only in this disposable Gate 7 database."""
    active = deployment.state["active"]
    before = deployment.snapshot()
    assert (
        before["schema_revision"] == "0001"
        and not before["unfinished"]
        and not before["unpublished"]
    )
    deployment.compose(
        "exec",
        "-T",
        "postgres",
        "psql",
        "-U",
        "lab",
        "-d",
        "timesheet",
        "-v",
        "ON_ERROR_STOP=1",
        "-c",
        "UPDATE alembic_version SET version_num='gate7_missing'",
    )
    try:
        result = subprocess.run(
            [
                sys.executable,
                str(deployment.bundle / "deploy.py"),
                "update",
                "--deployment",
                str(deployment.folder),
            ],
            capture_output=True,
            text=True,
        )
        (deployment.folder / "migration-failure.private.log").write_text(
            result.stdout + result.stderr
        )
        assert result.returncode != 0
        saved = json.loads(deployment.state_path.read_text())
        assert (
            saved["active"] == active
            and saved["pending"]["release"] == deployment.manifest["release"]
        )
        assert saved["phase"] == "migrating"
        assert deployment.snapshot()["data_sha256"] == before["data_sha256"]
        for service in ("api", "frontend", "publisher", "worker", "demo-controller"):
            assert not deployment.compose("ps", "-q", service)
        return {
            "passed": True,
            "injection": "unknown Alembic revision in disposable Gate 7 database",
            "active_pointer_preserved": True,
            "data_preserved": True,
            "application_stayed_stopped": True,
            "explicit_resume_required": True,
        }
    finally:
        deployment.compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "lab",
            "-d",
            "timesheet",
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
            "UPDATE alembic_version SET version_num='0001'",
        )


def restore_backup(deployment):
    backup = deployment.state["backup"]
    path = deployment.folder / backup["file"]
    from deploy_release import sha256

    assert sha256(path) == backup["sha256"]
    deployment.compose("exec", "-T", "postgres", "createdb", "-U", "lab", "gate7_restore_test")
    with path.open("rb") as handle:
        restored = subprocess.run(
            [
                "docker",
                "compose",
                "-p",
                deployment.state["project"],
                "-f",
                str(deployment.folder / "compose.private.json"),
                "exec",
                "-T",
                "postgres",
                "pg_restore",
                "--exit-on-error",
                "-U",
                "lab",
                "-d",
                "gate7_restore_test",
            ],
            stdin=handle,
            capture_output=True,
        )
    assert restored.returncode == 0
    script = (
        "import json; from sqlalchemy import create_engine; from sqlalchemy.engine import make_url; "
        "from sqlalchemy.orm import sessionmaker; from timesheet_lab.demo import operator_db as db; "
        "from timesheet_lab.shared.config import settings; "
        "db.Session=sessionmaker(create_engine(make_url(settings.database_url).set(database='gate7_restore_test'))); "
        "print(json.dumps(db.execute({'action':'release_snapshot'})))"
    )
    restored = json.loads(deployment.compose("exec", "-T", "api", "python", "-c", script))
    assert restored == deployment.snapshot()
    return {
        "passed": True,
        "restored_database": "gate7_restore_test",
        "backup_sha256": backup["sha256"],
        "data_sha256": restored["data_sha256"],
        "schema_revision": restored["schema_revision"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("capture", "check", "migration-failure", "restore-backup")
    )
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--deployment", required=True, type=Path)
    parser.add_argument("--private-state", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new evidence file")
    deployment = Deployment(args.deployment, args.bundle)
    if not deployment.state or not deployment.state["project"].startswith(
        "timesheet-release-gate7-"
    ):
        parser.error("Acceptance is restricted to new timesheet-release-gate7-* projects")
    deployment.assert_owned()
    # The fault runs the actual CLI, which takes its own deployment lock.
    if args.action == "migration-failure":
        result = migration_failure(deployment)
    else:
        with lock(deployment.folder):
            result = {
                "capture": lambda: capture(deployment, args.private_state),
                "check": lambda: check(deployment, args.private_state),
                "restore-backup": lambda: restore_backup(deployment),
            }[args.action]()
    save(args.output, result)
    print(json.dumps(result))


if __name__ == "__main__":
    main()

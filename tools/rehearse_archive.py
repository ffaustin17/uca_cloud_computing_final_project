"""Verify archive/restore consistency using a private copy of a known release backup.

No source database/container is started or changed. The owned disposable copy
receives a concurrent write after snapshot export; the restored dump must match
the earlier snapshot, including all persisted CSV checksums.
"""

import argparse
import hashlib
import json
import os
import secrets
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

from archive_postgres import Snapshot, capture
from deploy_release import validate_bundle


def main():
    repository = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-bundle", type=Path, required=True)
    parser.add_argument("--source-deployment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    if not root.is_relative_to(repository / "artifacts"):
        parser.error("Keep private rehearsal outputs under ignored artifacts/")
    root.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    folder = root / ("restore-check-" + stamp)
    folder.mkdir(mode=0o700)
    container = "timesheet-gate8-restore-" + stamp
    volume = container + "-data"
    manifest = validate_bundle(args.release_bundle.resolve())
    baseline_folder = args.source_deployment.resolve()
    state = json.loads((baseline_folder / "deployment.json").read_text())
    dump = (baseline_folder / state["backup"]["file"]).resolve()
    assert dump.is_relative_to(baseline_folder.resolve())
    with dump.open("rb") as handle:
        assert hashlib.file_digest(handle, "sha256").hexdigest() == state["backup"]["sha256"]
    password = secrets.token_hex(32)
    environment = folder / "postgres.private.env"
    descriptor = os.open(environment, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as handle:
        handle.write(
            "POSTGRES_USER=lab\nPOSTGRES_DB=gate8_test\nPOSTGRES_PASSWORD=" + password + "\n"
        )
    log = (folder / "commands.private.log").open("w")

    def run(*args, **kwargs):
        return subprocess.run(args, check=True, stdout=log, stderr=log, **kwargs)

    prefix = ["docker", "exec", "-i", container]

    def restore(database, path):
        with path.open("rb") as handle:
            run(
                *prefix,
                "pg_restore",
                "--exit-on-error",
                "--no-owner",
                "--no-privileges",
                "-U",
                "lab",
                "-d",
                database,
                stdin=handle,
            )

    report = {"passed": False, "remote_evidence": False, "container": container, "volume": volume}
    started = False
    try:
        run("docker", "volume", "create", "--label", "org.timesheet.gate8=restore-check", volume)
        run(
            "docker",
            "run",
            "-d",
            "--name",
            container,
            "--label",
            "org.timesheet.gate8=restore-check",
            "--pull",
            "never",
            "--env-file",
            str(environment),
            "--cpus",
            "0.5",
            "--memory",
            "512m",
            "--mount",
            f"type=volume,source={volume},target=/var/lib/postgresql/data",
            manifest["images"]["postgres"]["reference"],
        )
        started = True
        deadline = time.monotonic() + 60
        while subprocess.run(
            [*prefix, "pg_isready", "-U", "lab", "-d", "gate8_test"], stdout=log, stderr=log
        ).returncode:
            if time.monotonic() > deadline:
                raise TimeoutError("Postgres readiness")
            time.sleep(1)
        restore("gate8_test", dump)
        original_dump = Snapshot.dump

        def concurrent_write(self, path):
            run(
                *prefix,
                "psql",
                "-X",
                "-v",
                "ON_ERROR_STOP=1",
                "-U",
                "lab",
                "-d",
                "gate8_test",
                "-c",
                "UPDATE jobs SET name='gate8_write_after_exported_snapshot' WHERE id=(SELECT id FROM jobs ORDER BY id LIMIT 1)",
            )
            original_dump(self, path)

        Snapshot.dump = concurrent_write
        try:
            captured = capture(prefix, "gate8_test", folder / "captured")
        finally:
            Snapshot.dump = original_dump
        assert (
            captured["snapshot"]["data_sha256"] == state["verification"]["database"]["data_sha256"]
        )
        with Snapshot(prefix, "gate8_test", log) as session:
            changed = session.fingerprint()
        assert changed["data_sha256"] != captured["snapshot"]["data_sha256"]
        run(*prefix, "createdb", "-U", "lab", "gate8_restore_test")
        restore("gate8_restore_test", folder / "captured/database.dump")
        with Snapshot(prefix, "gate8_restore_test", log) as session:
            restored = session.fingerprint()
        assert restored == captured["snapshot"]
        report.update(
            passed=True,
            source_is_local_gate7_copy=True,
            consistent_snapshot_despite_concurrent_write=True,
            restored_exactly=True,
            valid_result_checksums=restored["counts"]["export_results"],
            data_sha256=restored["data_sha256"],
            schema_revision=restored["schema_revision"],
            dump_sha256=captured["dump"]["sha256"],
        )
    finally:
        if started:
            run("docker", "stop", "--time", "15", container)
            report["container_stopped"] = True
            report["volume_retained"] = True
        log.close()
        (folder / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()

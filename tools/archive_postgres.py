"""Capture one PostgreSQL MVCC snapshot and a matching private custom-format dump.

Run on the old infrastructure node with Kubernetes operator authority. This
tool never changes workloads, Secrets or data. The Docker transport is restricted
to owned disposable Gate 8 verification containers. Starting/stopping EC2 and
exporting remote evidence are separate, scoped operator actions.
"""

import argparse
import hashlib
import json
import os
import queue
import re
import subprocess
import threading
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

TABLES = (
    "export_requests",
    "export_results",
    "export_tasks",
    "jobs",
    "outbox_messages",
    "time_entries",
    "users",
)


def write_private(path, value):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write("\n")


class Snapshot:
    """Keep the exporting transaction open until pg_dump imports its snapshot."""

    def __init__(self, prefix, database, errors):
        if database != "timesheet" and not re.fullmatch(r"[a-z][a-z0-9_]*_test", database):
            raise ValueError("Use timesheet or a disposable database ending in _test")
        self.prefix, self.database, self.errors = prefix, database, errors

    def __enter__(self):
        self.process = subprocess.Popen(
            [
                *self.prefix,
                "psql",
                "-X",
                "-qAt",
                "-v",
                "ON_ERROR_STOP=1",
                "-U",
                "lab",
                "-d",
                self.database,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.errors,
            text=True,
            encoding="utf-8",
        )
        self.lines = queue.Queue()

        def read():
            for line in self.process.stdout:
                self.lines.put(line.rstrip("\r\n"))
            self.lines.put(None)

        self.reader = threading.Thread(target=read, daemon=True)
        self.reader.start()
        try:
            self.query(
                "BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL TIME ZONE 'UTC'; "
                "SET LOCAL bytea_output='hex'; SET LOCAL DateStyle='ISO, MDY'; "
                "SET LOCAL statement_timeout='30s'; SET LOCAL lock_timeout='3s'; "
                "SET LOCAL idle_in_transaction_session_timeout='300s'"
            )
            self.identity = self.query("SELECT pg_export_snapshot()")[0]
            if not re.fullmatch(r"[0-9A-Fa-f-]+", self.identity):
                raise ValueError("Unexpected PostgreSQL snapshot identity")
            return self
        except BaseException:
            self.close()
            raise

    def query(self, sql):
        marker = "gate8_" + uuid4().hex
        self.process.stdin.write(sql + ";\nSELECT '" + marker + "';\n")
        self.process.stdin.flush()
        values = []
        while True:
            try:
                value = self.lines.get(timeout=35)
            except queue.Empty:
                raise TimeoutError("PostgreSQL snapshot query timed out") from None
            if value is None:
                raise RuntimeError("Snapshot transaction ended; inspect private error log")
            if value == marker:
                return values
            values.append(value)

    def fingerprint(self):
        tables = self.query(
            "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname='public' ORDER BY tablename"
        )
        if tables != sorted([*TABLES, "alembic_version"]):
            raise ValueError(
                "Unexpected schema tables; refusing an incomplete preservation fingerprint"
            )
        digest, counts, unfinished, unpublished, armed = hashlib.sha256(), {}, 0, 0, 0
        checksums_valid = True
        for table in TABLES:
            rows = sorted(self.query(f'SELECT row_to_json(t)::text FROM "{table}" t'))
            counts[table] = len(rows)
            digest.update(json.dumps([table, rows], separators=(",", ":")).encode())
            if table in ("export_results", "export_tasks", "outbox_messages"):
                for line in rows:
                    row = json.loads(line)
                    if table == "export_results":
                        checksums_valid &= (
                            hashlib.sha256(bytes.fromhex(row["content"][2:])).hexdigest()
                            == row["checksum"]
                        )
                    elif table == "export_tasks":
                        unfinished += row["status"] in ("pending", "processing")
                        armed += bool(row["crash_after_commit"])
                    else:
                        unpublished += row["published_at"] is None
        return {
            "schema_revision": self.query("SELECT version_num FROM alembic_version")[0],
            "server_version": self.query("SHOW server_version")[0],
            "counts": counts,
            "data_sha256": digest.hexdigest(),
            "checksums_valid": checksums_valid,
            "unfinished": unfinished,
            "unpublished": unpublished,
            "armed": armed,
        }

    def dump(self, path):
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            result = subprocess.run(
                [
                    *self.prefix,
                    "pg_dump",
                    "-U",
                    "lab",
                    "-d",
                    self.database,
                    "--format=custom",
                    "--no-owner",
                    "--no-privileges",
                    f"--snapshot={self.identity}",
                ],
                stdin=subprocess.DEVNULL,
                stdout=handle,
                stderr=self.errors,
                timeout=240,
            )
        if result.returncode or path.stat().st_size == 0:
            raise RuntimeError("pg_dump failed; incomplete output is retained privately")

    def close(self):
        if self.process.poll() is None:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=8)
        self.reader.join(timeout=2)
        self.process.stdout.close()

    def __exit__(self, *_):
        # EOF closes the read-only connection, releasing the snapshot and locks.
        self.close()


def capture(prefix, database, folder):
    folder.mkdir(parents=True, mode=0o700, exist_ok=False)
    with (folder / "postgres.private.log").open("w", encoding="utf-8") as errors:
        with Snapshot(prefix, database, errors) as snapshot:
            before = snapshot.fingerprint()
            if not before["checksums_valid"]:
                raise ValueError("Stored CSV checksum failure; retain source for investigation")
            path = folder / "database.dump"
            snapshot.dump(path)
            with path.open("rb") as handle:
                checksum = hashlib.file_digest(handle, "sha256").hexdigest()
            manifest = {
                "format": 1,
                "captured_at": datetime.now(UTC).isoformat(),
                "snapshot": before,
                "database": database,
                "dump": {"file": path.name, "sha256": checksum, "bytes": path.stat().st_size},
                "method": "read-only exported repeatable-read snapshot shared with pg_dump",
            }
            write_private(folder / "manifest.json", manifest)
            return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", choices=("kubernetes", "docker"), default="kubernetes")
    parser.add_argument("--expected-instance-id")
    parser.add_argument("--container")
    parser.add_argument("--database", default="timesheet")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.transport == "kubernetes":
        if not args.expected_instance_id or not re.fullmatch(
            r"i-[0-9a-f]{17}", args.expected_instance_id
        ):
            parser.error("Kubernetes capture requires the recorded infrastructure instance ID")
        actual = Path("/var/lib/cloud/data/instance-id").read_text().strip()
        if actual != args.expected_instance_id:
            parser.error("Infrastructure instance identity differs")
        prefix = [
            "/usr/local/bin/k3s",
            "kubectl",
            "-n",
            "timesheet-lab",
            "exec",
            "-i",
            "postgres-0",
            "--",
        ]
    else:
        if not args.container or not re.fullmatch(r"timesheet-gate8-[a-z0-9-]+", args.container):
            parser.error("Docker capture is restricted to disposable timesheet-gate8-* containers")
        owner = subprocess.check_output(
            [
                "docker",
                "inspect",
                "--format",
                '{{index .Config.Labels "org.timesheet.gate8"}}',
                args.container,
            ],
            text=True,
        ).strip()
        if owner != "restore-check":
            parser.error("Container is outside the owned Gate 8 restore check")
        prefix = ["docker", "exec", "-i", args.container]
    manifest = capture(prefix, args.database, args.output.resolve())
    print(
        json.dumps(
            {
                "captured": True,
                "dump_sha256": manifest["dump"]["sha256"],
                "database": manifest["snapshot"],
            }
        )
    )


if __name__ == "__main__":
    main()

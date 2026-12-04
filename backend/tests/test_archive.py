"""Archive traversal/integrity and read-only PostgreSQL snapshot failure boundaries."""

import hashlib
import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def archive(path, names, link=False):
    with tarfile.open(path, "w") as output:
        for name in names:
            member = tarfile.TarInfo(name)
            member.size = 1
            if link:
                member.type = tarfile.SYMTYPE
                member.linkname = "outside"
                member.size = 0
            output.addfile(member, None if link else io.BytesIO(b"x"))


@pytest.mark.parametrize(
    "names,link",
    [
        (["../outside"], False),
        (["/absolute"], False),
        (["C:/drive"], False),
        (["a\\outside"], False),
        (["link"], True),
        (["A", "a"], False),
        (["a", "a/child"], False),
    ],
)
def test_unsafe_archive_rejected_before_extraction(tmp_path, names, link):
    tool = module("verify_archive")
    path, output = tmp_path / "test.tar", tmp_path / "extracted"
    archive(path, names, link)
    with pytest.raises(ValueError):
        tool.extract_archive(path, output, hashlib.sha256(path.read_bytes()).hexdigest())
    assert not output.exists()


def test_checksum_mismatch_and_size_limit_fail_before_extraction(tmp_path):
    tool = module("verify_archive")
    path = tmp_path / "test.tar"
    archive(path, ["evidence/result.json"])
    with pytest.raises(ValueError, match="independently recorded"):
        tool.extract_archive(path, tmp_path / "out", "0" * 64)
    assert not (tmp_path / "out").exists()
    with pytest.raises(ValueError, match="size limit"):
        tool.inspect_archive(path, maximum_bytes=0)


def test_regular_archive_hashes_and_extracts_to_fresh_directory(tmp_path):
    tool = module("verify_archive")
    path, output = tmp_path / "test.tar", tmp_path / "out"
    archive(path, ["evidence/result.json"])
    report = tool.extract_archive(path, output, hashlib.sha256(path.read_bytes()).hexdigest())
    assert report["expected_checksum_verified"]
    assert report["files"]["evidence/result.json"]["sha256"] == hashlib.sha256(b"x").hexdigest()
    assert (output / "evidence/result.json").read_bytes() == b"x"


def test_fingerprint_detects_invalid_stored_csv_without_returning_row_content():
    tool = module("archive_postgres")
    snapshot = object.__new__(tool.Snapshot)

    def query(sql):
        if "pg_catalog.pg_tables" in sql:
            return sorted([*tool.TABLES, "alembic_version"])
        if '"export_results"' in sql:
            return [json.dumps({"content": "\\x616263", "checksum": "incorrect"})]
        if "version_num" in sql:
            return ["0001"]
        if "server_version" in sql:
            return ["17.7"]
        return []

    snapshot.query = query
    result = snapshot.fingerprint()
    assert result["checksums_valid"] is False
    assert "incorrect" not in json.dumps(result) and "616263" not in json.dumps(result)


def test_failed_dump_never_produces_an_accepted_manifest(tmp_path, monkeypatch):
    tool = module("archive_postgres")

    class FailedSnapshot:
        def __init__(self, *_):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def fingerprint(self):
            return {"checksums_valid": True}

        def dump(self, _):
            raise RuntimeError("injected dump failure")

    monkeypatch.setattr(tool, "Snapshot", FailedSnapshot)
    with pytest.raises(RuntimeError, match="injected"):
        tool.capture([], "gate8_test", tmp_path / "capture")
    assert not (tmp_path / "capture/manifest.json").exists()

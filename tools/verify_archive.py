"""Inspect a private evidence tar and optionally extract it after checksum/path checks."""

import argparse
import hashlib
import json
import re
import tarfile
from pathlib import Path, PurePosixPath


def inspect_archive(path, expected_sha256=None, maximum_bytes=1_073_741_824):
    with path.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    if expected_sha256 is not None:
        if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256):
            raise ValueError("Expected SHA-256 must contain 64 hexadecimal characters")
        if checksum != expected_sha256.lower():
            raise ValueError("Archive differs from the independently recorded SHA-256")
    files, identities, total = {}, set(), 0
    with tarfile.open(path) as archive:
        for member in archive:
            name = PurePosixPath(member.name)
            if (
                name.is_absolute()
                or ".." in name.parts
                or "\\" in member.name
                or ":" in member.name
                or not member.name
                or not (member.isfile() or member.isdir())
            ):
                raise ValueError("Archive contains an unsafe path, link or special file")
            identity = name.as_posix().casefold()
            if identity in identities:
                raise ValueError("Archive contains duplicate or case-colliding paths")
            identities.add(identity)
            if len(identities) > 20_000:
                raise ValueError("Archive exceeds the member limit")
            total += member.size
            if total > maximum_bytes:
                raise ValueError("Archive exceeds the uncompressed size limit")
            if member.isfile():
                with archive.extractfile(member) as stream:
                    files[name.as_posix()] = {
                        "bytes": member.size,
                        "sha256": hashlib.file_digest(stream, "sha256").hexdigest(),
                    }
        # Reject file-as-directory conflicts before creating any extraction output.
        regular = {name.casefold() for name in files}
        for name in identities:
            if any(parent.as_posix() in regular for parent in PurePosixPath(name).parents):
                raise ValueError("Archive uses a regular file as a directory")
    return {
        "format": 1,
        "archive_sha256": checksum,
        "expected_checksum_verified": expected_sha256 is not None,
        "members": len(identities),
        "uncompressed_bytes": total,
        "files": files,
    }


def extract_archive(path, output, expected_sha256):
    report = inspect_archive(path, expected_sha256)
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    with tarfile.open(path) as archive:
        archive.extractall(output, filter="data")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--expected-sha256")
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new inventory output file")
    if args.extract and not args.expected_sha256:
        parser.error("Extraction requires an independently recorded SHA-256")
    report = (
        extract_archive(args.archive, args.extract, args.expected_sha256)
        if args.extract
        else inspect_archive(args.archive, args.expected_sha256)
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(
        json.dumps(
            {
                "verified": True,
                "expected_checksum_verified": report["expected_checksum_verified"],
                "members": report["members"],
                "archive_sha256": report["archive_sha256"],
            }
        )
    )


if __name__ == "__main__":
    main()

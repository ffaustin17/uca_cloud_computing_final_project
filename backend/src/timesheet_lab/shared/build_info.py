"""Immutable image identity, baked during a release build rather than set at runtime."""

import json
from pathlib import Path


def build_info():
    path = Path(__file__).resolve().parents[3] / "build-info.json"
    if not path.exists():
        return {"release": "development", "source_revision": "unknown"}
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    print(json.dumps(build_info(), sort_keys=True))

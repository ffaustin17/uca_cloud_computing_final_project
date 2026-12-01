"""Regenerate the checked-in OpenAPI contract, or verify that it is current."""

import argparse
import json
from pathlib import Path

from timesheet_lab.api.main import app

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
path = Path(__file__).resolve().parents[1] / "docs/api/openapi.json"
content = json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"
if args.check:
    if not path.exists() or path.read_text(encoding="utf-8") != content:
        raise SystemExit("OpenAPI snapshot is stale; run tools/generate_openapi.py")
    print("OpenAPI snapshot is current")
else:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

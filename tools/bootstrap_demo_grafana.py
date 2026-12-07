"""Create a local Grafana observer service credential without printing its value."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
from timesheet_lab.demo.data_cli import save_private


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:43000")
    parser.add_argument("--password-file", type=Path, required=True)
    parser.add_argument("--token-file", type=Path, required=True)
    parser.add_argument("--refresh-invalid", action="store_true",
                        help="Replace a rejected token after disposable Grafana storage is recreated")
    args = parser.parse_args()
    url = urlsplit(args.url)
    if (
        url.hostname not in ("localhost", "127.0.0.1", "::1")
        or url.username
        or url.query
        or url.fragment
    ):
        parser.error("Use a credential-free local Grafana address")
    root = Path(__file__).resolve().parents[1]
    target = args.token_file.resolve()
    if not target.is_relative_to(root / "artifacts"):
        parser.error("Token files must stay under ignored artifacts")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        with httpx.Client(
            base_url=args.url,
            headers={"Authorization": "Bearer " + target.read_text(encoding="utf-8").strip()},
            timeout=5,
        ) as client:
            response = client.get("/api/dashboards/uid/timesheet-demo")
            if response.status_code != 401 or not args.refresh_invalid:
                response.raise_for_status()
                print(json.dumps({"credential_reused": True, "token_file": str(target)}))
                return
    password = args.password_file.read_text(encoding="utf-8").strip()
    with httpx.Client(base_url=args.url, auth=("admin", password), timeout=5) as client:
        client.get("/api/dashboards/uid/timesheet-demo").raise_for_status()
        response = client.get(
            "/api/serviceaccounts/search", params={"query": "timesheet-demo-observer"}
        )
        response.raise_for_status()
        matches = [
            row
            for row in response.json()["serviceAccounts"]
            if row["name"] == "timesheet-demo-observer"
        ]
        if matches:
            identity = matches[0]["id"]
        else:
            response = client.post(
                "/api/serviceaccounts", json={"name": "timesheet-demo-observer", "role": "Editor"}
            )
            response.raise_for_status()
            identity = response.json()["id"]
        response = client.post(
            f"/api/serviceaccounts/{identity}/tokens",
            json={"name": "local-observer-" + str(uuid4())},
        )
        response.raise_for_status()
        # A private JSON checkpoint is atomically created first, then converted to
        # a raw credential file expected by the observer; never echo the response.
        temporary = target.with_suffix(".private-json")
        save_private(temporary, {"token": response.json()["key"]})
        try:
            target.write_text(
                json.loads(temporary.read_text(encoding="utf-8"))["token"], encoding="utf-8"
            )
        finally:
            temporary.unlink(missing_ok=True)
    print(
        json.dumps(
            {
                "service_account_id": identity,
                "token_file": str(target),
                "dashboard_uid": "timesheet-demo",
            }
        )
    )


if __name__ == "__main__":
    main()

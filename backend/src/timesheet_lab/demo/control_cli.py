"""Thin, reconnectable operator client; credentials stay in files and headers."""

import argparse
import json
import time
from pathlib import Path
from uuid import uuid4

import httpx

from .data_cli import save_private


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=[
            "status",
            "window",
            "start",
            "set",
            "pause",
            "resume",
            "drain",
            "stop",
            "publisher",
            "export",
        ],
    )
    parser.add_argument("--url", default="http://127.0.0.1:49010")
    parser.add_argument("--token-file", required=True, type=Path)
    parser.add_argument("--profile", choices=["normal", "busy", "burst"])
    parser.add_argument("--interval-seconds", type=float)
    parser.add_argument("--personas", nargs="+", choices=["alice", "bob", "charlie"])
    parser.add_argument("--separate-requests", type=int)
    parser.add_argument("--duration-seconds", type=float)
    parser.add_argument("--max-requests", type=int)
    parser.add_argument("--max-outstanding-tasks", type=int)
    parser.add_argument("--batch-size", type=int)
    parser.add_argument("--publisher-paused", choices=["true", "false"])
    parser.add_argument("--lease-seconds", type=float)
    parser.add_argument("--defaults", action="store_true")
    parser.add_argument("--wait-seconds", type=float, default=20)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    credential = args.token_file.read_text(encoding="utf-8").strip()
    if len(credential) < 32:
        parser.error("Control credential file is invalid")

    def checked(response):
        if response.is_error:
            # Report only our bounded service errors, never headers/request bodies.
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = None
            message = detail if isinstance(detail, str) else "Control request rejected"
            raise RuntimeError(f"HTTP {response.status_code}: {message}")
        return response.json()

    try:
        with httpx.Client(
            base_url=args.url, headers={"Authorization": "Bearer " + credential}, timeout=10
        ) as client:
            if args.action == "export":
                if not args.output or args.output.exists():
                    parser.error("Export requires a new --output file")
                data = checked(client.get("/v1/evidence"))
                save_private(args.output, data)
                print(json.dumps({"evidence_file": str(args.output.resolve())}))
                return
            status = checked(client.get("/v1/status"))
            if args.action == "status":
                print(json.dumps(status, indent=2))
                return
            operation = {"set": "traffic", "pause": "traffic", "resume": "traffic"}.get(
                args.action, args.action
            )
            fields = {
                "window": ["duration_seconds"],
                "start": [
                    "profile",
                    "interval_seconds",
                    "personas",
                    "separate_requests",
                    "duration_seconds",
                    "max_requests",
                    "max_outstanding_tasks",
                ],
                "traffic": ["profile", "interval_seconds", "personas", "separate_requests"],
                "publisher": ["interval_seconds", "batch_size", "lease_seconds"],
            }.get(operation, [])
            payload = {
                ("active_personas" if key == "personas" else key): getattr(args, key)
                for key in fields
                if getattr(args, key) is not None
            }
            if args.action in ("pause", "resume"):
                payload["paused"] = args.action == "pause"
            if operation == "publisher":
                if args.publisher_paused is not None:
                    payload["paused"] = args.publisher_paused == "true"
                if args.defaults:
                    payload["reset"] = True
            payload.update(command_id=str(uuid4()), expected_revision=status["revision"])
            # A lost control acknowledgement may be retried with exactly the same ID/body.
            # This never retries an application export POST.
            for attempt in range(2):
                try:
                    ack = checked(client.post("/v1/" + operation, json=payload))
                    break
                except httpx.TransportError:
                    if attempt:
                        raise
            deadline = time.monotonic() + args.wait_seconds
            while True:
                ack = checked(client.get("/v1/commands/" + ack["command_id"]))
                if ack["application_state"] != "pending" or time.monotonic() >= deadline:
                    break
                time.sleep(0.25)
            print(json.dumps(ack, indent=2))
            if ack["application_state"] not in ("applied", "observed"):
                raise RuntimeError("Command is saved but not confirmed applied; inspect status")
    except (httpx.HTTPError, RuntimeError) as exc:
        if isinstance(exc, httpx.HTTPError):
            raise SystemExit(
                "Control channel unavailable; reconnect and inspect status before changing traffic"
            ) from None
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()

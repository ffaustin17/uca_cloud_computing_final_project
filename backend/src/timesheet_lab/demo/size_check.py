"""Verify a small export can finish while another consumer handles a larger one.

Run with two real consumers configured for the calibrated rows-v1 model. This
uses ordinary fixture-user HTTP access; worker counts are set by the operator,
and this check neither scales infrastructure nor claims KEDA behavior.
"""

import argparse
import json
import time
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

import httpx

from timesheet_lab.shared.workload import RowWorkModel

from .data_cli import authenticate, request, validate_csv
from .fixtures import PERIODS, VERSION, build_persona, expected_rows, fingerprint


def check_sizes(state, evidence, checkpoint, timeout=90):
    if state["version"] != VERSION:
        raise ValueError("Fixture version differs")
    model = RowWorkModel()
    evidence["model"] = {
        "name": "rows-v1",
        "base_seconds": 1,
        "seconds_per_row": 0.02,
        "maximum_seconds": 18,
    }
    evidence["environment"] = (
        "Two operator-configured real consumers; modeled service time, not autoscaling or CPU throughput"
    )
    with ExitStack() as stack:
        clients, people = {}, {}
        for key in ("alice", "bob"):
            people[key] = build_persona(key, state["seed"])
            if fingerprint(people[key]) != state["personas"][key]["fingerprint"]:
                raise ValueError("Fixture fingerprint differs")
            clients[key] = stack.enter_context(httpx.Client(base_url=state["base_url"], timeout=30))
            authenticate(clients[key], state["personas"][key])

        def submit(key, period):
            first, last = PERIODS[period]
            accepted = request(
                clients[key],
                "POST",
                "/exports",
                json={
                    "job_ids": list(state["personas"][key]["jobs"].values()),
                    "start_date": first.isoformat(),
                    "end_date": last.isoformat(),
                    "output_mode": "consolidated",
                },
            ).json()
            keys = [job.key for job in people[key].jobs]
            count = len(expected_rows(people[key], keys, first, last))
            evidence[key] = {
                "request_id": accepted["id"],
                "period": period,
                "created_at": accepted["created_at"],
                "rows": count,
                "expected_modeled_wait_seconds": model.duration(count),
            }
            checkpoint()
            return accepted["id"]

        def status(key, identity):
            result = request(clients[key], "GET", f"/exports/{identity}").json()
            if result["status"] == "failed":
                raise RuntimeError("Size-check export failed")
            return result

        long_id = submit("alice", "year")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            result = status("alice", long_id)
            if any(task["status"] == "processing" for task in result["tasks"]):
                break
            if result["status"] == "completed":
                raise AssertionError(
                    "Large export finished before processing could be observed; check model settings"
                )
            time.sleep(0.1)
        else:
            raise TimeoutError("Large task did not begin processing")
        short_id = submit("bob", "month")
        short = None
        while time.monotonic() < deadline:
            short = status("bob", short_id)
            if short["status"] == "completed":
                break
            time.sleep(0.1)
        else:
            raise TimeoutError("Small task did not complete")
        still_long = status("alice", long_id)
        if not any(task["status"] == "processing" for task in still_long["tasks"]):
            raise AssertionError("Expected large task still processing when small task completed")
        evidence["small_completed_while_large_processing"] = True
        checkpoint()
        while time.monotonic() < deadline:
            large = status("alice", long_id)
            if large["status"] == "completed":
                break
            time.sleep(0.1)
        else:
            raise TimeoutError("Large task did not complete")
        for key, result in (("alice", large), ("bob", short)):
            if len(result["tasks"]) != 1:
                raise AssertionError("Consolidated request should have exactly one task")
            task = result["tasks"][0]
            response = request(clients[key], "GET", f"/exports/{result['id']}/files/{task['id']}")
            checked = validate_csv(
                response.content,
                people[key],
                [job.key for job in people[key].jobs],
                *PERIODS[evidence[key]["period"]],
            )
            if checked["sha256"] != task["checksum"]:
                raise AssertionError("Size-check checksum differs")
            elapsed = (
                datetime.fromisoformat(task["completed_at"])
                - datetime.fromisoformat(result["created_at"])
            ).total_seconds()
            if elapsed < evidence[key]["expected_modeled_wait_seconds"]:
                raise AssertionError("Configured modeled wait was not observed")
            evidence[key].update(
                {
                    **checked,
                    "completed_at": task["completed_at"],
                    "acceptance_to_commit_seconds": elapsed,
                }
            )
        if not datetime.fromisoformat(evidence["bob"]["completed_at"]) < datetime.fromisoformat(
            evidence["alice"]["completed_at"]
        ):
            raise AssertionError("Small task should complete first")
    evidence["passed"] = True
    checkpoint()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.state_file.is_file():
        parser.error("Seed an existing private fixture state file before the size check")
    artifacts = (Path.cwd() / "artifacts").resolve()
    if not args.output.resolve().is_relative_to(artifacts) or args.output.exists():
        parser.error("Use a fresh output file under ignored artifacts/ from repository root")
    evidence = {"passed": False}

    def checkpoint():
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    try:
        check_sizes(json.loads(args.state_file.read_text(encoding="utf-8")), evidence, checkpoint)
    except Exception as exc:
        evidence["error_type"] = type(exc).__name__
        raise
    finally:
        checkpoint()
    print(json.dumps(evidence))


if __name__ == "__main__":
    main()

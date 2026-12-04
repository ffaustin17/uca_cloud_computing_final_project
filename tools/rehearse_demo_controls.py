"""Rehearse presenter controls, interruption and graceful Compose scale-in.

This is an acceptance harness for the ordinary PowerShell/HTTP controls. Manual
capacity decisions are recorded separately from traffic; Kubernetes/KEDA is absent.
"""

import argparse
import json
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

import httpx
from timesheet_lab.demo.data_cli import read_private, save_private
from timesheet_lab.demo.recovery import ROOT, ownership
from timesheet_lab.demo.rehearsal import QUERIES, Lab, RehearsalConfig, wait


def powershell(lab, action, **parameters):
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        raise RuntimeError("PowerShell is required for the presenter-command rehearsal")
    command = [
        shell,
        "-NoProfile",
        "-File",
        str(ROOT / "tools/demo-session.ps1"),
        "-Action",
        action,
        "-Url",
        lab.config.control_url,
        "-TokenFile",
        str(lab.config.operator_token_file),
    ]
    for key, value in parameters.items():
        command.append("-" + key)
        if value is not True:
            command.append(str(value))
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=40)
    if result.returncode:
        save_private(
            lab.output / "failed-command-private.json",
            {
                "action": action,
                "parameters": parameters,
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            },
        )
        raise RuntimeError("Presenter command failed; inspect Status before retrying")
    ack = json.loads(result.stdout)
    lab.event(
        "presenter_command_acknowledged", action=action, parameters=parameters, acknowledgement=ack
    )
    return ack


def outstanding(lab):
    return lab.scalar(
        'sum(rabbitmq_detailed_queue_messages_ready{queue="exports"} + rabbitmq_detailed_queue_messages_unacked{queue="exports"})'
    )


def completed(lab):
    state = lab.control.get()["session"]
    if state["state"] == "Failed":
        raise RuntimeError("Controller retained a failed session")
    return state["state"] == "Completed"


def observe(lab, seconds, phase):
    lab.event("observation_interval_started", phase=phase, seconds=seconds)
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if lab.control.get()["session"]["state"] == "Failed":
            raise RuntimeError("Controller failed during presenter observation")
        time.sleep(min(1, max(0, deadline - time.monotonic())))


def traffic(lab):
    lab.scale(1)
    powershell(
        lab,
        "Start",
        Profile="normal",
        DurationSeconds=600,
        MaxRequests=250,
        MaxOutstandingTasks=200,
    )
    observe(lab, 25, "normal-one")
    powershell(lab, "Set", Profile="burst")
    wait(lambda: (outstanding(lab) or 0) >= 6, 40)
    lab.scale(2)
    observe(lab, 18, "burst-two")
    wait(lambda: (outstanding(lab) or 0) >= 12, 40)
    lab.scale(4)
    observe(lab, 20, "burst-four")
    powershell(lab, "Set", Profile="normal")
    wait(lambda: (queued := outstanding(lab)) is not None and queued <= 8, 90)
    lab.scale(2)
    observe(lab, 20, "normal-two")
    powershell(lab, "Set", Profile="burst")
    observe(lab, 18, "second-burst-two")
    lab.scale(4)
    observe(lab, 12, "second-burst-four")
    powershell(lab, "Set", Profile="normal")
    wait(lambda: outstanding(lab) == 0, 90)
    powershell(lab, "Drain")
    wait(lambda: completed(lab), 120)
    lab.scale(1)


def interruption(lab):
    # The command exits before subsequent requests; the controller owns traffic.
    powershell(lab, "Start", Profile="burst", DurationSeconds=120, MaxRequests=30)
    powershell(lab, "Publisher", PublisherPaused="true", LeaseSeconds=120)
    wait(lambda: lab.control.get()["session"]["counts"]["accepted_requests"] >= 6, 40)
    powershell(lab, "Pause")
    before = lab.control.get("evidence")
    save_private(lab.output / "before-restart.json", before)
    identities = [row["request_id"] for row in before["session"]["requests"]]
    assert identities and all(
        row["state"] in ("accepted", "completed") for row in before["session"]["requests"]
    )
    state = lab.sql("inspect", request_ids=identities)
    assert state["scoped_unpublished"] > 0
    container = lab.inventory("demo-controller")[0]
    started_before = lab.docker.call(
        "inspect", "--format", "{{.State.StartedAt}}", container["id"]
    ).strip()
    last_sequence = before["events"][-1]["sequence"]
    lab.event("controller_restart_requested", accepted_request_ids=identities)
    response = subprocess.run(
        [*lab.compose, "restart", "demo-controller"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=45,
    )
    if response.returncode:
        raise RuntimeError("Local controller restart failed")

    def restarted():
        try:
            current = lab.control.get("evidence")
        except httpx.HTTPError:
            return False
        return (
            current
            if any(
                event["kind"] == "controller_restarted"
                and event["sequence"] > last_sequence
                and event.get("session_id") == before["session"]["id"]
                for event in current["events"]
            )
            else False
        )

    current = wait(restarted, 30)
    started_after = lab.docker.call(
        "inspect", "--format", "{{.State.StartedAt}}", container["id"]
    ).strip()
    assert started_after != started_before
    assert current["controller_id"] == before["controller_id"]
    assert current["session"]["id"] == before["session"]["id"]
    assert current["session"]["state"] == "Paused"
    time.sleep(5)
    paused = lab.control.get("evidence")
    assert [r["request_id"] for r in paused["session"]["requests"]] == identities
    assert not any(r["state"] == "uncertain" for r in paused["session"]["requests"])
    save_private(lab.output / "after-restart-paused.json", paused)
    save_private(
        lab.output / "process-restart.json",
        {
            "container_id": container["id"],
            "started_before": started_before,
            "started_after": started_after,
        },
    )
    powershell(lab, "Publisher", Defaults=True)
    powershell(lab, "Resume")
    wait(
        lambda: lab.control.get()["session"]["counts"]["accepted_requests"] >= len(identities) + 6,
        40,
    )
    # The admission bound may already have initiated drain; both outcomes retain
    # the same accepted IDs and verify every artifact without export POST replay.
    if lab.control.get()["session"]["desired"] != "drain":
        powershell(lab, "Drain")
    wait(lambda: completed(lab), 180)


def publisher(lab):
    powershell(lab, "Start", Profile="burst", DurationSeconds=120, MaxRequests=40)
    powershell(lab, "Publisher", PublisherPaused="true", LeaseSeconds=120)
    wait(lambda: lab.control.get()["session"]["counts"]["accepted_requests"] >= 8, 40)
    powershell(lab, "Pause")
    evidence = lab.control.get("evidence")
    identities = [r["request_id"] for r in evidence["session"]["requests"]]
    backlog = lab.sql("inspect", request_ids=identities)
    assert backlog["scoped_unpublished"] >= 6
    changed = time.time()
    ack = powershell(
        lab, "Publisher", PublisherPaused="false", IntervalSeconds=3, BatchSize=2, LeaseSeconds=120
    )
    cycles, observations = {}, []

    def paced():
        state = lab.control.get()["publisher_observation"]
        if state and state.get("cycle_at", 0) >= changed and state["last_cycle_sent"]:
            assert state["applied_revision"] == ack["desired_revision"]
            assert state["batch_size"] == 2 and state["interval_seconds"] == 3
            assert 1 <= state["last_cycle_sent"] <= 2
            cycles[state["cycle_sequence"]] = state
            observations.append(lab.sql("inspect", request_ids=identities))
        return len(cycles) >= 3

    wait(paced, 35)
    save_private(
        lab.output / "publisher-paced.json",
        {"paused_backlog": backlog, "cycles": list(cycles.values()), "observations": observations},
    )
    powershell(lab, "Publisher", Defaults=True)
    powershell(lab, "Drain")
    wait(lambda: completed(lab), 180)


def graceful(lab):
    lab.scale(4)
    logs, followers = {}, []
    original = lab.inventory("worker")
    try:
        for worker in original:
            path = lab.output / (worker["id"] + ".worker-private.log")
            stream = path.open("w", encoding="utf-8")
            follower = subprocess.Popen(
                [
                    "docker",
                    "logs",
                    "--follow",
                    "--timestamps",
                    "--since",
                    str(int(time.time())),
                    worker["id"],
                ],
                stdout=stream,
                stderr=stream,
            )
            logs[worker["id"]] = path
            followers.append((follower, stream))
        lab.control.change(
            "start",
            profile="burst",
            initial_sequence=5,
            interval_seconds=0.6,
            max_requests=9,
            duration_seconds=90,
            max_outstanding_tasks=100,
        )
        wait(lambda: (lab.scalar('sum(lab_worker_busy{app="worker"})') or 0) >= 3, 30)
        requested = time.time()
        lab.scale(1)
        wait(lambda: completed(lab), 120)
        final = lab.control.get("evidence")
        save_private(lab.output / "graceful-controller.json", final)
        target_ids = {v["task_id"] for r in final["session"]["requests"] for v in r["verified"]}
        removed = {w["id"] for w in original} - {w["id"] for w in lab.inventory("worker")}
        # Removed containers close their log streams. Wait for those readers to
        # finish before inspecting the last ACK, rather than racing file output.
        for process, stream in followers:
            if process.args[-1] in removed:
                process.wait(timeout=10)
                stream.flush()
        events = [
            json.loads(line)
            for line in lab.docker.call(
                "events",
                "--since",
                str(int(requested)),
                "--until",
                str(int(time.time()) + 1),
                "--filter",
                "type=container",
                "--filter",
                "label=com.docker.compose.project=" + lab.config.project,
                "--filter",
                "label=com.docker.compose.service=worker",
                "--format",
                "{{json .}}",
            ).splitlines()
        ]
        proof = []
        for identity in removed:
            termination = [
                e
                for e in events
                if e["Actor"]["ID"] == identity
                and e["Action"] == "kill"
                and e["Actor"]["Attributes"].get("signal") == "15"
            ]
            exits = [e for e in events if e["Actor"]["ID"] == identity and e["Action"] == "die"]
            assert termination and exits and exits[-1]["Actor"]["Attributes"]["exitCode"] == "0"
            signaled = termination[0]["timeNano"] / 1e9
            acknowledgements = []
            for line in logs[identity].read_text(encoding="utf-8").splitlines():
                try:
                    stamp, raw = line.split(" ", 1)
                    event = json.loads(raw)
                except ValueError:
                    continue
                if event.get("task_id") in target_ids and event.get("event") == "task_ack_sent":
                    at = datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
                    if at > signaled:
                        acknowledgements.append(
                            {"at": at, "task_id": event["task_id"], "duplicate": event["duplicate"]}
                        )
            proof.append(
                {
                    "container_id": identity,
                    "sigterm_at": signaled,
                    "exit_code": "0",
                    "acks_after_sigterm": acknowledgements,
                }
            )
        save_private(
            lab.output / "graceful-proof.json", {"events": events, "removed_consumers": proof}
        )
        assert sum(bool(p["acks_after_sigterm"]) for p in proof) >= 2
        lab.event(
            "graceful_inflight_drain_verified",
            removed=len(removed),
            consumers_acknowledged_after_sigterm=sum(bool(p["acks_after_sigterm"]) for p in proof),
        )
    finally:
        for process, stream in followers:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)
            stream.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["traffic", "publisher", "interruption", "graceful"])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = RehearsalConfig(**read_private(args.config))
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "artifacts") or output.exists():
        parser.error("Use a fresh evidence directory under ignored artifacts")
    output.mkdir(parents=True)
    lab = Lab(config, output)
    report = {"passed": False, "action": args.action, "started_at": time.time()}
    try:
        with ownership(config.run_directory / (config.project + ".lock")):
            lab.docker.baseline()
            wait(lab.idle)
            try:
                {
                    "traffic": traffic,
                    "publisher": publisher,
                    "interruption": interruption,
                    "graceful": graceful,
                }[args.action](lab)
                evidence = lab.control.get("evidence")
                save_private(output / "controller-evidence.json", evidence)
                requests = evidence["session"]["requests"]
                db = lab.sql("inspect", request_ids=[r["request_id"] for r in requests])
                save_private(output / "database.json", db)
                verified = sum(len(r["verified"]) for r in requests)
                assert len(db["results"]) == verified == len(db["tasks"])
                assert all(r["checksum_valid"] for r in db["results"])
                assert db["global_unfinished"] == db["global_unpublished"] == 0
                report.update(passed=True, requests=len(requests), verified_tasks=verified)
                end = time.time()
                raw = {}
                for name, expression in QUERIES.items():
                    response = lab.prometheus.get(
                        "/api/v1/query_range",
                        params={
                            "query": expression,
                            "start": report["started_at"],
                            "end": end,
                            "step": 2,
                        },
                    )
                    response.raise_for_status()
                    raw[name] = response.json()
                    assert raw[name]["status"] == "success"
                save_private(
                    output / "metrics-raw.json",
                    {"start": report["started_at"], "end": end, "queries": raw},
                )
                subprocess.run(
                    [
                        "node",
                        str(ROOT / "tools/capture_demo_dashboard.mjs"),
                        "--mode",
                        "dashboard",
                        "--name",
                        args.action,
                        "--output",
                        str(output),
                        "--from",
                        str(round(evidence["session"]["started_at"] * 1000)),
                        "--grafana",
                        config.grafana_url,
                        "--grafana-password-file",
                        str(args.config.parent / "grafana-admin.password"),
                    ],
                    cwd=ROOT,
                    check=True,
                    timeout=60,
                )
            finally:
                current = lab.control.get()
                if current["session"] and current["session"]["state"] not in (
                    "Completed",
                    "Failed",
                ):
                    lab.control.change("drain")
                    wait(lab.idle, 300)
                lab.scale(1)
                report["cleanup_verified"] = bool(lab.idle())
    except Exception as exc:
        report.update(passed=False, error_type=type(exc).__name__)
        raise
    finally:
        report["finished_at"] = time.time()
        save_private(output / "summary.json", report)
        lab.close()
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()

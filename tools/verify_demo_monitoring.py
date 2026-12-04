"""Exercise real local recovery graphs and audit provisioned queries/annotations."""

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import httpx
from timesheet_lab.demo.data_cli import read_private, save_private
from timesheet_lab.demo.observe import ObserverConfig
from timesheet_lab.demo.recovery import ROOT, Control


def wait(check, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if value := check():
            return value
        time.sleep(0.5)
    raise TimeoutError("Monitoring acceptance checkpoint timed out")


def panels(items):
    for panel in items:
        yield panel
        yield from panels(panel.get("panels", []))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["queries", "recovery", "traffic"])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--scenario", choices=["publisher", "broker", "worker"])
    parser.add_argument("--prometheus", default="http://127.0.0.1:49090")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = ObserverConfig(**read_private(args.config))
    args.output.mkdir(parents=True, exist_ok=True)
    control = Control(config, None)
    samples = []

    def query(expr):
        response = httpx.get(args.prometheus + "/api/v1/query", params={"query": expr}, timeout=10)
        response.raise_for_status()
        value = response.json()
        assert value["status"] == "success", expr
        samples.append({"at": time.time(), "query": expr, "response": value})
        return value["data"]["result"]

    def scalar(expr):
        values = query(expr)
        return float(values[0]["value"][1]) if values else None

    def capture(name, since):
        subprocess.run(
            [
                "node",
                str(ROOT / "tools/capture_demo_dashboard.mjs"),
                "--mode",
                "dashboard",
                "--name",
                name,
                "--output",
                str(args.output),
                "--from",
                str(round((since - 5) * 1000)),
                "--grafana-password-file",
                str(args.config.parent / "grafana-admin.password"),
            ],
            cwd=ROOT,
            check=True,
        )

    started = time.time()
    evidence = {"started_at": started, "action": args.action}
    try:
        if args.action == "recovery":
            if not args.scenario:
                parser.error("Recovery requires --scenario")
            recovery_config = args.config.parent / "recovery.json"
            ack = json.loads(
                subprocess.check_output(
                    [
                        sys.executable,
                        "-m",
                        "timesheet_lab.demo.recovery",
                        "start",
                        "--config",
                        str(recovery_config),
                        "--scenario",
                        args.scenario,
                        "--hold-seconds",
                        "90",
                    ],
                    cwd=ROOT,
                    text=True,
                )
            )
            folder = Path(ack["evidence_directory"])
            evidence["run_id"] = folder.name
            try:
                if args.scenario in ("publisher", "broker"):
                    wait(
                        lambda: (
                            scalar('max(lab_demo_observed{kind="accepted_requests"})') == 8
                            and (scalar('max(lab_demo_observed{kind="outbox_pending"})') or 0) > 0
                        ),
                        45,
                    )
                    assert (
                        scalar(
                            f'max(up{{job="{args.scenario if args.scenario == "publisher" else "rabbitmq"}"}})'
                        )
                        == 0
                    )
                    assert scalar('max(lab_demo_observed{kind="api_ready"})') == 1
                    if args.scenario == "broker":
                        assert (
                            query('rabbitmq_detailed_queue_messages_ready{queue="exports"}') == []
                        )
                else:
                    wait(
                        lambda: (
                            (scalar('max(lab_demo_observed{kind="duplicate_acks"})') or 0) >= 1
                            and scalar('max(lab_demo_observed{kind="accepted_tasks"})') == 10
                        ),
                        45,
                    )
                age = scalar('time() - max(lab_demo_source_timestamp_seconds{source="database"})')
                assert age is not None and age <= 10
                evidence["peak_state"] = read_private(folder / "state.json")
                capture(args.scenario + "-observed", started)
            finally:
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "timesheet_lab.demo.recovery",
                        "restore",
                        "--config",
                        str(recovery_config),
                        "--run-id",
                        folder.name,
                    ],
                    cwd=ROOT,
                    check=True,
                )
                wait(
                    lambda: (
                        read_private(folder / "state.json")["stage"]
                        in ("Completed", "Failed", "CleanupFailed")
                    ),
                    300,
                )
            final = read_private(folder / "state.json")
            assert final.get("passed") and final.get("cleanup_verified"), final["stage"]
            wait(
                lambda: (
                    scalar('max(lab_demo_observed{kind="completed_tasks"})')
                    == final["verified_tasks"]
                ),
                20,
            )
            evidence["final_state"] = final
            capture(args.scenario + "-completed", started)
        elif args.action == "traffic":
            control.change("start", profile="normal", duration_seconds=120, max_requests=15)
            time.sleep(4)
            control.change("traffic", profile="burst")
            time.sleep(8)
            control.change("traffic", profile="normal")
            time.sleep(2)
            control.change("drain")
            wait(lambda: control.get()["session"]["state"] in ("Completed", "Failed"), 180)
            assert control.get()["session"]["state"] == "Completed"
            capture("normal-burst-normal", started)
            evidence["session"] = control.get("evidence")["session"]
        else:
            dashboard = read_private(ROOT / "infra/monitoring/demo.json")
            for panel in panels(dashboard["panels"]):
                for target in panel.get("targets", []):
                    result = query(target["expr"])
                    if target["expr"].startswith("kube_"):
                        assert not result, "Compose must not fabricate Kubernetes metrics"
            assert scalar('max(lab_demo_observed{kind="historical_results"})') > scalar(
                'max(lab_demo_observed{kind="completed_tasks"})'
            )
            with httpx.Client(
                base_url=config.grafana_url,
                headers={
                    "Authorization": "Bearer " + config.grafana_token_file.read_text().strip()
                },
                timeout=10,
            ) as grafana:
                dashboard_response = grafana.get("/api/dashboards/uid/timesheet-demo")
                dashboard_response.raise_for_status()
                datasource = grafana.get("/api/datasources/uid/prometheus")
                datasource.raise_for_status()
                assert datasource.json()["jsonData"]["timeInterval"] == "2s"
                annotations = grafana.get(
                    "/api/annotations", params={"dashboardUID": "timesheet-demo", "limit": 1000}
                ).json()
            events = control.get("evidence")
            identities = {}
            checked = 0
            for annotation in annotations:
                for tag in annotation.get("tags", []):
                    if tag.startswith("lab-event-"):
                        identities[tag] = identities.get(tag, 0) + 1
            assert all(count == 1 for count in identities.values())
            for event in events["events"]:
                tag = (
                    "lab-event-"
                    + hashlib.sha256(
                        f"{events['controller_id']}:{event['sequence']}".encode()
                    ).hexdigest()
                )
                matching = [row for row in annotations if tag in row.get("tags", [])]
                if matching:
                    assert abs(matching[0]["time"] - round(event["at"] * 1000)) <= 1
                    checked += 1
            assert checked > 10
            evidence.update(
                annotation_count=checked,
                annotations=annotations,
                published_dashboard=dashboard_response.json(),
                datasource=datasource.json(),
            )
        evidence.update(passed=True, finished_at=time.time())
    finally:
        evidence["samples"] = samples
        save_private(args.output / "verification.json", evidence)
        control.close()
    print(json.dumps({"passed": True, "action": args.action, "output": str(args.output)}))


if __name__ == "__main__":
    main()

"""Generate the provisioned presentation dashboard from reviewed query definitions."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANELS = []
SOURCE = {"type": "prometheus", "uid": "prometheus"}


def panel(title, kind, pos, queries=(), unit="short", description=""):
    value = {
        "id": len(PANELS) + 1,
        "title": title,
        "type": kind,
        "gridPos": dict(zip(("x", "y", "w", "h"), pos)),
        "datasource": SOURCE,
        "description": description,
        "fieldConfig": {
            "defaults": {
                "unit": unit,
                "color": {"mode": "palette-classic"},
                "custom": {
                    "drawStyle": "line",
                    "lineInterpolation": "stepAfter",
                    "lineWidth": 2,
                    "fillOpacity": 8,
                    "spanNulls": False,
                    "showPoints": "never",
                },
            },
            "overrides": [],
        },
        "targets": [
            {
                "refId": chr(65 + i),
                "expr": expr,
                "legendFormat": legend,
                "datasource": SOURCE,
                "instant": kind == "stat",
                "range": kind != "stat",
            }
            for i, (expr, legend) in enumerate(queries)
        ],
        "options": {
            "legend": {"displayMode": "list", "placement": "bottom"},
            "tooltip": {"mode": "multi"},
        },
    }
    if kind == "stat":
        value["options"] = {
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "colorMode": "value",
            "graphMode": "none",
            "textMode": "auto",
            "justifyMode": "center",
        }
    PANELS.append(value)
    return value


def q(key):
    return f'max(lab_demo_observed{{kind="{key}"}})'


def text(title, pos, content):
    value = panel(title, "text", pos)
    value["options"] = {"mode": "markdown", "content": content}
    return value


def build():
    PANELS.clear()
    text(
        "Follow the export",
        (0, 0, 18, 3),
        "**Accepted → durable outbox → RabbitMQ → worker → committed result.**\n\nCounts follow the current UI window or bot run. Stage markers show observed transitions; graphs retain the surrounding timeline.",
    )
    phase = panel("Current stage", "stat", (18, 0, 6, 3), [("lab_demo_stage", "{{stage}}")])
    phase["options"]["textMode"] = "name"
    for index, (title, key) in enumerate(
        (
            ("Requests accepted", "accepted_requests"),
            ("Tasks accepted", "accepted_tasks"),
            ("Results committed", "completed_tasks"),
            ("Unpublished tasks", "outbox_pending"),
            ("p95 completion latency", "p95_latency_seconds"),
            ("Observer age", None),
        )
    ):
        panel(
            title,
            "stat",
            (index * 4, 3, 4, 4),
            [
                (
                    q(key)
                    if key
                    else "(time() - lab_demo_observation_timestamp_seconds) and (lab_demo_observation_timestamp_seconds > 0)",
                    title,
                )
            ],
            "s" if key in (None, "p95_latency_seconds") else "short",
            "Current-view database observations; unavailable values remain absent.",
        )
    panel(
        "Demand and durable progress",
        "timeseries",
        (0, 7, 8, 8),
        [
            (q("accepted_requests"), "Requests"),
            (q("accepted_tasks"), "Tasks accepted"),
            (q("completed_tasks"), "Results committed"),
        ],
    )
    outbox = panel(
        "Waiting for publication",
        "timeseries",
        (8, 7, 8, 8),
        [
            (q("outbox_pending"), "Unpublished tasks"),
            (q("oldest_outbox_seconds"), "Oldest intent age"),
        ],
    )
    outbox["fieldConfig"]["overrides"] = [
        {
            "matcher": {"id": "byName", "options": "Oldest intent age"},
            "properties": [
                {"id": "unit", "value": "s"},
                {"id": "custom.axisPlacement", "value": "right"},
            ],
        }
    ]
    panel(
        "RabbitMQ work queue",
        "timeseries",
        (16, 7, 8, 8),
        [
            ('sum(rabbitmq_detailed_queue_messages_ready{queue="exports",vhost="/"})', "Ready"),
            (
                'sum(rabbitmq_detailed_queue_messages_unacked{queue="exports",vhost="/"})',
                "Unacknowledged",
            ),
        ],
        description="Broker scrape gaps remain gaps during an outage.",
    )
    workers = panel(
        "Worker allocation and activity · Compose",
        "timeseries",
        (0, 15, 12, 8),
        [
            (q("running_workers"), "Running containers"),
            (
                'sum(rabbitmq_detailed_queue_consumers{queue="exports",vhost="/"})',
                "Connected consumers",
            ),
            ('sum(lab_worker_busy{app="worker"})', "Busy consumers"),
        ],
        description="Local allocation and consumer activity. Kubernetes capacity appears in the separate cloud row.",
    )
    workers["fieldConfig"]["defaults"].update(min=0, max=4)
    panel(
        "Worker CPU",
        "timeseries",
        (12, 15, 6, 8),
        [(q("cpu_cores"), "CPU cores")],
        "suffix: cores",
        "Docker CPU percent / 100; one core is 100%.",
    )
    panel(
        "Worker memory",
        "timeseries",
        (18, 15, 6, 8),
        [(q("memory_bytes"), "Working set")],
        "bytes",
        "Docker's observed container memory usage.",
    )
    panel(
        "Recovery evidence · current view",
        "timeseries",
        (0, 23, 8, 7),
        [
            (q("crash_deliveries"), "Crashes after commit"),
            (q("redeliveries"), "Redeliveries"),
            (q("duplicate_acks"), "Duplicate ACKs"),
        ],
        description="Scoped structured events survive brief process restarts; these count delivery events, while committed results count unique tasks.",
    )
    panel(
        "CSV rendering · last completion",
        "stat",
        (8, 23, 4, 4),
        [(q("last_render_seconds") + " and on() (" + q("completed_tasks") + " > 0)", "Rendering")],
        "s",
    )
    panel(
        "Modeled wait · last completion",
        "stat",
        (12, 23, 4, 4),
        [
            (
                q("last_modeled_wait_seconds") + " and on() (" + q("completed_tasks") + " > 0)",
                "Added wait",
            )
        ],
        "s",
    )
    panel(
        "Bot-verified files",
        "stat",
        (16, 23, 4, 4),
        [('lab_demo_session{kind="verified_tasks"}', "Verified files")],
        description="Independent fixture/download checks for bot runs; UI windows have no bot verifier.",
    )
    model = panel(
        "Observed work model", "stat", (20, 23, 4, 4), [("lab_demo_work_model", "{{model}}")]
    )
    model["options"]["textMode"] = "name"
    for i, (title, query) in enumerate(
        (
            ("Application ready", q("api_ready")),
            ("Publisher scrape", 'max(up{job="publisher"})'),
            ("Broker scrape", 'max(up{job="rabbitmq"})'),
            ("Controller scrape", 'max(up{job="demo-controller"})'),
        )
    ):
        value = panel(title, "stat", (8 + i * 4, 27, 4, 3), [(query, title)])
        value["fieldConfig"]["defaults"]["mappings"] = [
            {
                "type": "value",
                "options": {
                    "0": {"text": "Unavailable", "color": "red"},
                    "1": {"text": "Available", "color": "green"},
                },
            }
        ]
    text(
        "Reading this view",
        (0, 30, 18, 3),
        "**Processing model:** `rows-v1` adds bounded time after real CSV generation. Rendering and added wait are shown separately.\n\nA new **Window** or **Start** resets current-view counts; historical results stay in the database. Missing sources show unavailable data. Annotations preserve the actual event time.",
    )
    panel(
        "Historical saved results",
        "stat",
        (18, 30, 6, 3),
        [(q("historical_results"), "All retained results")],
        description="Global retained results, separate from the current view above.",
    )
    row = {
        "id": len(PANELS) + 1,
        "type": "row",
        "title": "Kubernetes capacity · AWS verification pending",
        "collapsed": True,
        "gridPos": {"x": 0, "y": 33, "w": 24, "h": 1},
        "panels": [],
    }
    PANELS.append(row)
    for i, (title, query) in enumerate(
        (
            (
                "Desired worker pods",
                'kube_deployment_spec_replicas{namespace="timesheet-lab",deployment="worker"}',
            ),
            (
                "Available worker pods",
                'kube_deployment_status_replicas_available{namespace="timesheet-lab",deployment="worker"}',
            ),
        )
    ):
        item = panel(
            title,
            "timeseries",
            (i * 12, 34, 12, 7),
            [(query, title)],
            description="Populated by kube-state-metrics after actual Kubernetes deployment. Unavailable in Compose.",
        )
        PANELS.pop()
        item["id"] = row["id"] + i + 1
        row["panels"].append(item)
    dashboard = {
        "uid": "timesheet-demo",
        "title": "Timesheet exports · Live demonstration",
        "schemaVersion": 40,
        "version": 1,
        "editable": False,
        "style": "dark",
        "timezone": "browser",
        "refresh": "2s",
        "time": {"from": "now-5m", "to": "now"},
        "tags": ["timesheet", "presentation"],
        "annotations": {
            "list": [
                {
                    "builtIn": 1,
                    "datasource": {"type": "grafana", "uid": "-- Grafana --"},
                    "enable": True,
                    "hide": False,
                    "iconColor": "rgba(92, 200, 240, 1)",
                    "name": "Observed stages",
                    "type": "dashboard",
                }
            ]
        },
        "panels": PANELS,
    }
    return dashboard


if __name__ == "__main__":
    (ROOT / "infra/monitoring/demo.json").write_text(
        json.dumps(build(), indent=2) + "\n", encoding="utf-8"
    )

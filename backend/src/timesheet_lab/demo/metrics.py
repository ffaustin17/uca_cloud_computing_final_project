"""Current-view gauges with explicit freshness; UUIDs remain outside metric labels."""

from prometheus_client import CollectorRegistry, Gauge, generate_latest


def render_metrics(store):
    registry = CollectorRegistry()
    data = store.snapshot()
    session, view, observed = data["session"], data.get("view"), data.get("telemetry")
    scope = Gauge("lab_demo_view", "Observation scope", ["mode"], registry=registry)
    scope.labels(view["kind"] if view else "none").set(1)
    start = Gauge("lab_demo_view_started_seconds", "Current view boundary", registry=registry)
    start.set(view["started_at"] if view else 0)
    stage = Gauge("lab_demo_stage", "Current presentation stage", ["stage"], registry=registry)
    phase = "No view"
    if view:
        phase = session["state"] if view["kind"] == "bots" and session else "UI window ready"
        if data.get("operation") and data["fault_active"]:
            phase = "Recovery observation"
        elif (
            view["kind"] == "ui"
            and observed
            and observed["database"]
            and abs(store.clock() - observed["database_at"]) <= 10
        ):
            db = observed["database"]
            if db["accepted_tasks"]:
                phase = (
                    "Export complete"
                    if db["completed_tasks"] == db["accepted_tasks"]
                    else "Generating export"
                )
    stage.labels(phase).set(1)
    counts = Gauge("lab_demo_session", "Bot journal observations", ["kind"], registry=registry)
    if session and view and view["id"] == session["id"]:
        for key, value in store.status()["session"]["counts"].items():
            counts.labels(key).set(value)
        for key, value in (
            ("missed_arrivals", session["missed_arrivals"]),
            ("observation_errors", session["observation_errors"]),
            ("desired_interval_seconds", session["traffic"]["interval_seconds"]),
        ):
            counts.labels(key).set(value)
    revision = Gauge(
        "lab_demo_revision",
        "Requested and applied configuration",
        ["actor", "kind"],
        registry=registry,
    )
    revision.labels("traffic", "desired").set(session["traffic_revision"] if session else 0)
    revision.labels("traffic", "applied").set(session["applied_revision"] if session else 0)
    revision.labels("publisher", "desired").set(data["publisher"]["revision"])
    publisher = data["publisher_observation"]
    revision.labels("publisher", "applied").set(publisher["applied_revision"] if publisher else 0)
    freshness = Gauge(
        "lab_demo_observation_timestamp_seconds",
        "Accepted independent observation time",
        registry=registry,
    )
    freshness.set(observed["observed_at"] if observed else 0)
    values = Gauge(
        "lab_demo_observed",
        "Current-view observations; absent values are unavailable",
        ["kind"],
        registry=registry,
    )
    source_time = Gauge(
        "lab_demo_source_timestamp_seconds",
        "Last successful source measurement",
        ["source"],
        registry=registry,
    )
    if (
        observed
        and store.clock() - observed["received_at"] <= 10
        and abs(store.clock() - observed["observed_at"]) <= 10
    ):
        for source in ("database", "docker", "logs", "api"):
            source_time.labels(source).set(observed[source + "_at"])
        if observed["database"] and abs(store.clock() - observed["database_at"]) <= 10:
            for key, value in observed["database"].items():
                if value is not None:
                    values.labels(key).set(value)
        for key in (
            "running_workers",
            "cpu_cores",
            "memory_bytes",
            "api_ready",
            "crash_deliveries",
            "redeliveries",
            "duplicate_acks",
            "last_render_seconds",
            "last_modeled_wait_seconds",
        ):
            source = (
                "docker"
                if key in ("running_workers", "cpu_cores", "memory_bytes")
                else "api"
                if key == "api_ready"
                else "logs"
            )
            if observed[key] is not None and abs(store.clock() - observed[source + "_at"]) <= 10:
                values.labels(key).set(observed[key])
        if observed["work_model"] and abs(store.clock() - observed["docker_at"]) <= 10:
            Gauge(
                "lab_demo_work_model", "Observed startup model", ["model"], registry=registry
            ).labels(observed["work_model"]).set(1)
    return generate_latest(registry)

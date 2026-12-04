"""Private operator plane: durable controls and API-only bot traffic, without cluster privileges."""

import asyncio
import hmac
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.responses import JSONResponse
from prometheus_client import CollectorRegistry, Gauge, generate_latest

from .control_models import (
    Command,
    OperatorEvent,
    PublisherChange,
    PublisherObservation,
    RecoveryClaim,
    RecoveryRelease,
    Start,
    Traffic,
)
from .control_state import ControlError, Store
from .engine import Engine


def token(path):
    value = Path(path).read_text(encoding="utf-8").strip()
    if len(value) < 32:
        raise ValueError("Control tokens require at least 32 characters")
    return value


def create_app(store, operator_token, publisher_token, engine=None):
    if len(operator_token) < 32 or len(publisher_token) < 32 or operator_token == publisher_token:
        raise ValueError("Use distinct operator and publisher tokens of at least 32 characters")

    @asynccontextmanager
    async def lifespan(app):
        task = asyncio.create_task(engine.run()) if engine else None
        app.state.actor_task = task
        try:
            yield
        finally:
            try:
                if task:
                    engine.halt.set()
                    await task
            finally:
                store.close()

    app = FastAPI(
        title="Private demonstration control", lifespan=lifespan, docs_url=None, redoc_url=None
    )

    def require(expected):
        def authenticate(authorization: str = Header(default="")):
            if not hmac.compare_digest(authorization.encode(), ("Bearer " + expected).encode()):
                raise HTTPException(401, "Invalid control credential")

        return authenticate

    operator = [Depends(require(operator_token))]
    publisher = [Depends(require(publisher_token))]

    @app.exception_handler(ControlError)
    async def control_error(request, exc):
        return JSONResponse({"detail": exc.message}, status_code=exc.status)

    @app.get("/healthz")
    def health():
        actor = getattr(app.state, "actor_task", None)
        if actor and actor.done():
            raise HTTPException(503, "Traffic actor stopped; inspect saved evidence")
        return {"alive": True}

    @app.get("/v1/status", dependencies=operator)
    def status():
        return store.status()

    @app.get("/v1/evidence", dependencies=operator)
    def evidence():
        data = store.snapshot()
        return {
            key: data[key] for key in ("version", "controller_id", "revision", "session", "events")
        }

    @app.get("/v1/commands/{command_id}", dependencies=operator)
    def command_status(command_id: str):
        return store.command_status(command_id)

    @app.get("/v1/publisher", dependencies=publisher)
    def settings():
        return store.publisher_payload()

    @app.post("/v1/publisher/observations", dependencies=publisher)
    def observe(body: PublisherObservation):
        store.observe_publisher(body.model_dump(mode="json"))
        return {"recorded": True}

    # Typed endpoints keep invalid/unbounded changes outside the durable command journal.
    @app.post("/v1/start", dependencies=operator, status_code=202)
    def start(body: Start):
        return store.command("start", body.model_dump(mode="json"))

    @app.post("/v1/traffic", dependencies=operator, status_code=202)
    def traffic(body: Traffic):
        return store.command("traffic", body.model_dump(mode="json"))

    @app.post("/v1/drain", dependencies=operator, status_code=202)
    def drain(body: Command):
        return store.command("drain", body.model_dump(mode="json"))

    @app.post("/v1/stop", dependencies=operator, status_code=202)
    def stop(body: Command):
        return store.command("stop", body.model_dump(mode="json"))

    @app.post("/v1/publisher", dependencies=operator, status_code=202)
    def change_publisher(body: PublisherChange):
        return store.command("publisher", body.model_dump(mode="json"))

    @app.post("/v1/operator-events", dependencies=operator, status_code=202)
    def operator_event(body: OperatorEvent):
        return store.command("operator_event", body.model_dump(mode="json"))

    @app.post("/v1/recovery/claim", dependencies=operator, status_code=202)
    def claim(body: RecoveryClaim):
        return store.command("recovery_claim", body.model_dump(mode="json"))

    @app.post("/v1/recovery/release", dependencies=operator, status_code=202)
    def release(body: RecoveryRelease):
        return store.command("recovery_release", body.model_dump(mode="json"))

    @app.get("/metrics")
    def metrics():
        # Internal scraping exposes only bounded labels/counters, never tokens or user IDs.
        registry = CollectorRegistry()
        counts = Gauge(
            "lab_demo_session", "Current session observations", ["kind"], registry=registry
        )
        summary = store.status()
        session = summary["session"]
        if session:
            for key, value in session["counts"].items():
                counts.labels(key).set(value)
            counts.labels("missed_arrivals").set(session["missed_arrivals"])
            counts.labels("observation_errors").set(session["observation_errors"])
            counts.labels("desired_interval_seconds").set(session["traffic"]["interval_seconds"])
        revision = Gauge(
            "lab_demo_revision",
            "Requested and applied configuration",
            ["actor", "kind"],
            registry=registry,
        )
        revision.labels("traffic", "desired").set(session["traffic_revision"] if session else 0)
        revision.labels("traffic", "applied").set(session["applied_revision"] if session else 0)
        revision.labels("publisher", "desired").set(summary["publisher"]["revision"])
        observation = summary["publisher_observation"]
        revision.labels("publisher", "applied").set(
            observation["applied_revision"] if observation else 0
        )
        return Response(generate_latest(registry), media_type="text/plain; version=0.0.4")

    return app


def run():
    store = Store(Path(os.environ["DEMO_STATE_FILE"]))
    try:
        fixtures = json.loads(Path(os.environ["DEMO_FIXTURE_FILE"]).read_text(encoding="utf-8"))
        engine = Engine(store, fixtures, os.environ["DEMO_API_URL"])
        app = create_app(
            store,
            token(os.environ["DEMO_OPERATOR_TOKEN_FILE"]),
            token(os.environ["DEMO_PUBLISHER_TOKEN_FILE"]),
            engine,
        )
        uvicorn.run(app, host="0.0.0.0", port=9010, access_log=False)
    finally:
        if not store.lock_file.closed:
            store.close()


if __name__ == "__main__":
    run()

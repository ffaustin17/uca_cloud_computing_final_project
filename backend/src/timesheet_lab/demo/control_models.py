"""Typed, bounded control messages; application JWTs are not control credentials."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

PersonaKey = Literal["alice", "bob", "charlie"]
PROFILES = {"normal": 30.0, "busy": 10.0, "burst": 3.0}


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Command(Message):
    command_id: UUID
    expected_revision: int = Field(ge=0)
    operation_id: UUID | None = None


class Start(Command):
    paused: bool = False
    initial_sequence: int | None = Field(default=None, ge=0, le=1000)
    profile: Literal["normal", "busy", "burst"] = "normal"
    interval_seconds: float | None = Field(default=None, ge=0.1, le=300)
    active_personas: list[PersonaKey] = Field(
        default_factory=lambda: ["alice", "bob", "charlie"], min_length=1, max_length=3
    )
    separate_requests: int = Field(default=5, ge=1, le=20)
    duration_seconds: float = Field(default=600, ge=5, le=1800)
    max_requests: int = Field(default=120, ge=1, le=500)
    max_outstanding_tasks: int = Field(default=100, ge=1, le=500)
    drain_timeout_seconds: float = Field(default=300, ge=10, le=900)

    @model_validator(mode="after")
    def distinct(self):
        if len(set(self.active_personas)) != len(self.active_personas):
            raise ValueError("Active personas must be distinct")
        return self


class Traffic(Command):
    profile: Literal["normal", "busy", "burst"] | None = None
    interval_seconds: float | None = Field(default=None, ge=0.1, le=300)
    active_personas: list[PersonaKey] | None = Field(default=None, min_length=1, max_length=3)
    separate_requests: int | None = Field(default=None, ge=1, le=20)
    paused: bool | None = None

    @model_validator(mode="after")
    def valid_change(self):
        if all(
            getattr(self, field) is None
            for field in (
                "profile",
                "interval_seconds",
                "active_personas",
                "separate_requests",
                "paused",
            )
        ):
            raise ValueError("Supply a traffic change")
        if self.active_personas and len(set(self.active_personas)) != len(self.active_personas):
            raise ValueError("Active personas must be distinct")
        return self


class PublisherChange(Command):
    interval_seconds: float | None = Field(default=None, ge=0.1, le=120)
    batch_size: int | None = Field(default=None, ge=1, le=1000)
    paused: bool | None = None
    lease_seconds: float = Field(default=300, ge=5, le=1800)
    reset: bool = False

    @model_validator(mode="after")
    def valid_change(self):
        changed = any(
            value is not None for value in (self.interval_seconds, self.batch_size, self.paused)
        )
        if changed == self.reset:
            raise ValueError("Supply settings or reset, exclusively")
        return self


class PublisherObservation(Message):
    publisher_id: UUID | None = None
    cycle_sequence: int = Field(default=0, ge=0)
    cycle_at: float = Field(default=0, ge=0)
    controller_id: UUID
    applied_revision: int = Field(ge=0)
    using_defaults: bool
    interval_seconds: float = Field(ge=0.1, le=120)
    batch_size: int = Field(ge=1, le=1000)
    paused: bool
    state: Literal["starting", "waiting", "publishing", "paused", "error"]
    last_cycle_sent: int = Field(ge=0, le=1000)
    db_ready: bool
    metrics_at: float = Field(ge=0)
    outbox_pending: int | None = Field(default=None, ge=0)
    unfinished_tasks: int | None = Field(default=None, ge=0)
    broker: Literal["unknown", "available", "unavailable"]
    broker_checked_at: float = Field(default=0, ge=0)


class OperatorEvent(Command):
    resource: Literal["publisher", "broker", "worker", "baseline"]
    observed_state: Literal["stopped", "restored", "fault_armed", "cleanup_failed"]


class RecoveryClaim(Command):
    operation_id: UUID
    scenario: Literal["publisher", "broker", "worker"]


class RecoveryRelease(Command):
    operation_id: UUID


class PresentationWindow(Command):
    duration_seconds: float = Field(default=600, ge=30, le=1800)


class DatabaseObservation(Message):
    accepted_requests: int = Field(ge=0)
    accepted_tasks: int = Field(ge=0)
    completed_tasks: int = Field(ge=0)
    failed_tasks: int = Field(ge=0)
    processing_tasks: int = Field(ge=0)
    outbox_pending: int = Field(ge=0)
    oldest_outbox_seconds: float = Field(ge=0)
    p95_latency_seconds: float | None = Field(default=None, ge=0)
    historical_results: int = Field(ge=0)


class TelemetryEvent(Message):
    event_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    kind: Literal[
        "ui_export_accepted",
        "task_committed",
        "worker_crashed",
        "task_redelivered",
        "duplicate_ack",
    ]
    at: float = Field(ge=0)


class TelemetryObservation(Message):
    view_id: UUID
    observer_id: UUID
    sequence: int = Field(ge=1)
    observed_at: float = Field(ge=0)
    database_at: float = Field(default=0, ge=0)
    docker_at: float = Field(default=0, ge=0)
    logs_at: float = Field(default=0, ge=0)
    api_at: float = Field(default=0, ge=0)
    database: DatabaseObservation | None = None
    running_workers: int | None = Field(default=None, ge=0, le=100)
    cpu_cores: float | None = Field(default=None, ge=0)
    memory_bytes: float | None = Field(default=None, ge=0)
    api_ready: bool | None = None
    crash_deliveries: int | None = Field(default=None, ge=0)
    redeliveries: int | None = Field(default=None, ge=0)
    duplicate_acks: int | None = Field(default=None, ge=0)
    last_render_seconds: float | None = Field(default=None, ge=0)
    last_modeled_wait_seconds: float | None = Field(default=None, ge=0)
    work_model: Literal["none", "rows-v1"] | None = None
    events: list[TelemetryEvent] = Field(default_factory=list, max_length=500)

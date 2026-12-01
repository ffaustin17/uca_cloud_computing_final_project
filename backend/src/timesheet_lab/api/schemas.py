"""Public HTTP contracts. Ownership fields are deliberately absent from input models."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Signup(Input):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    timezone: str = "America/Chicago"

    @field_validator("timezone")
    @classmethod
    def valid_timezone(cls, value):
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("Unknown IANA timezone") from exc
        return value


class Login(Input):
    username: str
    password: str


class JobInput(Input):
    name: str = Field(min_length=1, max_length=120)
    position: str = Field(default="", max_length=120)
    start_date: date | None = None
    description: str = Field(default="", max_length=2000)
    archived: bool = False

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value):
        return value.strip() if isinstance(value, str) else value


class EntryInput(Input):
    started_at: datetime
    ended_at: datetime
    notes: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def valid_interval(self):
        if self.started_at.utcoffset() is None or self.ended_at.utcoffset() is None:
            raise ValueError("Timestamps must include a UTC offset")
        if self.ended_at <= self.started_at:
            raise ValueError("End must be later than start")
        if self.started_at.microsecond or self.ended_at.microsecond:
            raise ValueError("Use whole-second timestamp precision")
        return self


class ExportInput(Input):
    job_ids: list[UUID] = Field(min_length=1, max_length=100)
    start_date: date
    end_date: date
    output_mode: Literal["separate", "consolidated"] = "separate"

    @model_validator(mode="after")
    def valid_selection(self):
        if self.end_date < self.start_date:
            raise ValueError("End date must not precede start date")
        if (self.end_date - self.start_date).days > 3660:
            raise ValueError("Export range is limited to ten years in this prototype")
        if len(set(self.job_ids)) != len(self.job_ids):
            raise ValueError("Select each job only once")
        if self.end_date == date.max:
            raise ValueError("End date must allow a following exclusive boundary")
        return self


class UserOutput(BaseModel):
    id: UUID
    username: str
    timezone: str


class SignupOutput(UserOutput):
    email: str


class TokenOutput(BaseModel):
    access_token: str
    token_type: str
    expires_in: int


class JobOutput(JobInput):
    id: UUID


class EntryOutput(EntryInput):
    id: UUID
    job_id: UUID


class SnapshotJobOutput(BaseModel):
    id: UUID
    name: str
    position: str


class TaskOutput(BaseModel):
    id: UUID
    job_id: UUID | None
    status: Literal["pending", "processing", "completed", "failed"]
    attempts: int
    completed_at: datetime | None
    error: str | None
    filename: str | None
    row_count: int | None
    checksum: str | None


class ExportOutput(BaseModel):
    id: UUID
    created_at: datetime
    output_mode: Literal["separate", "consolidated"]
    start_date: date
    end_date: date
    jobs: list[SnapshotJobOutput]
    status: Literal["processing", "completed", "failed"]
    completed: int
    total: int
    tasks: list[TaskOutput]

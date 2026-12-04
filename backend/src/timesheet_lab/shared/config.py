"""Environment configuration. Secrets are read at runtime, never embedded in images."""

import math
import os
from dataclasses import dataclass, field

from .workload import RowWorkModel


@dataclass(frozen=True)
class Settings:
    publish_interval_seconds: float = field(
        default_factory=lambda: float(os.getenv("PUBLISH_INTERVAL_SECONDS", "1"))
    )
    publish_batch_size: int = field(
        default_factory=lambda: int(os.getenv("PUBLISH_BATCH_SIZE", "100"))
    )
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL", "postgresql+psycopg://lab:lab@127.0.0.1:5432/timesheet"
        )
    )
    amqp_url: str = field(
        default_factory=lambda: os.getenv("AMQP_URL", "amqp://lab:lab@127.0.0.1:5672/%2F")
    )
    jwt_secret: str = field(default_factory=lambda: os.getenv("JWT_SECRET", ""))
    token_minutes: int = field(default_factory=lambda: int(os.getenv("TOKEN_MINUTES", "30")))
    queue: str = field(default_factory=lambda: os.getenv("EXPORT_QUEUE", "exports"))
    max_attempts: int = field(default_factory=lambda: int(os.getenv("MAX_ATTEMPTS", "3")))
    retry_seconds: float = field(default_factory=lambda: float(os.getenv("RETRY_SECONDS", "2")))
    work_iterations: int = field(default_factory=lambda: int(os.getenv("WORK_ITERATIONS", "0")))
    work_delay_seconds: float = field(
        default_factory=lambda: float(os.getenv("WORK_DELAY_SECONDS", "0"))
    )
    work_model: str = field(default_factory=lambda: os.getenv("WORK_MODEL", "none"))
    work_base_seconds: float = field(
        default_factory=lambda: float(os.getenv("WORK_BASE_SECONDS", "1"))
    )
    work_seconds_per_row: float = field(
        default_factory=lambda: float(os.getenv("WORK_SECONDS_PER_ROW", "0.02"))
    )
    work_max_seconds: float = field(
        default_factory=lambda: float(os.getenv("WORK_MAX_SECONDS", "18"))
    )

    def __post_init__(self):
        if (
            not math.isfinite(self.publish_interval_seconds)
            or not 0.1 <= self.publish_interval_seconds <= 120
            or not 1 <= self.publish_batch_size <= 1000
        ):
            raise ValueError(
                "Publisher interval/batch must be in 0.1..120 seconds and 1..1000 records"
            )
        if self.work_model not in ("none", "rows-v1"):
            raise ValueError("WORK_MODEL must be none or rows-v1")
        if self.work_model == "rows-v1":
            RowWorkModel(self.work_base_seconds, self.work_seconds_per_row, self.work_max_seconds)
            if self.work_delay_seconds != 0 or self.work_iterations != 0:
                raise ValueError("rows-v1 cannot be combined with legacy delay/iteration controls")

    def modeled_delay(self, rows: int) -> float:
        if self.work_model == "rows-v1":
            return RowWorkModel(
                self.work_base_seconds, self.work_seconds_per_row, self.work_max_seconds
            ).duration(rows)
        return self.work_delay_seconds


settings = Settings()

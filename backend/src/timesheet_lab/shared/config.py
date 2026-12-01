"""Environment configuration. Secrets are read at runtime, never embedded in images."""

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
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


settings = Settings()

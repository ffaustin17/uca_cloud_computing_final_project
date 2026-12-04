FROM ghcr.io/astral-sh/uv:0.11.2 AS uv
FROM python:3.13.1-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./
RUN uv sync --locked --no-dev && useradd --uid 10001 --create-home appuser \
    && mkdir -p /var/lib/timesheet-demo && chown 10001:10001 /var/lib/timesheet-demo
USER 10001
CMD ["timesheet-api"]

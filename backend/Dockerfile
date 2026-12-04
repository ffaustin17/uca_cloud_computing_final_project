FROM ghcr.io/astral-sh/uv:0.11.2 AS uv
FROM python:3.13.1-slim
ARG RELEASE_VERSION=development
ARG SOURCE_REVISION=unknown
LABEL org.opencontainers.image.version=$RELEASE_VERSION org.opencontainers.image.revision=$SOURCE_REVISION
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./
RUN RELEASE_VERSION="$RELEASE_VERSION" SOURCE_REVISION="$SOURCE_REVISION" python -c 'import json,os; json.dump({"release":os.environ["RELEASE_VERSION"],"source_revision":os.environ["SOURCE_REVISION"]},open("build-info.json","w"))'
RUN uv sync --locked --no-dev && useradd --uid 10001 --create-home appuser \
    && mkdir -p /var/lib/timesheet-demo && chown 10001:10001 /var/lib/timesheet-demo
USER 10001
CMD ["timesheet-api"]

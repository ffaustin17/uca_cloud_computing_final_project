# Shared backend

Python package `timesheet_lab` contains three independently deployed applications sharing persistence and deterministic export code. The API accepts durable work, the publisher transfers outbox intents to RabbitMQ, and workers persist CSVs before ACK. Processes share source/image, not memory or local result files.

## Navigation

- [Shared architecture](ARCHITECTURE.md)
- API: [README](src/timesheet_lab/api/README.md), [architecture](src/timesheet_lab/api/ARCHITECTURE.md), [HTTP contract](src/timesheet_lab/api/API.md)
- Publisher: [README](src/timesheet_lab/publisher/README.md), [architecture](src/timesheet_lab/publisher/ARCHITECTURE.md), [interfaces](src/timesheet_lab/publisher/API.md)
- Worker: [README](src/timesheet_lab/worker/README.md), [architecture](src/timesheet_lab/worker/ARCHITECTURE.md), [interfaces](src/timesheet_lab/worker/API.md)
- `shared/models.py`: ownership and uniqueness constraints; `shared/exports.py`: snapshot and CSV semantics.
- `migrations/`: versioned historical database DDL; `tests/`: correctness/recovery checks.
- `demo/`: seeded Alice/Bob/Charlie histories, resumable API preparation, independent CSV expectations, rendering calibration and a separate private controller process; see [demo data instructions](../docs/DEMO_DATA.md) and [live control commands](../docs/DEMO_CONTROLS.md) and [independent recovery scenarios](../docs/DEMO_RECOVERY.md) and [current-view monitoring](../docs/DEMO_MONITORING.md).

## Local Python setup

Requires Python 3.12-3.14, uv, and running PostgreSQL/RabbitMQ. From `backend/`:

```sh
uv sync --extra dev --locked
# Set DATABASE_URL, AMQP_URL and a random JWT_SECRET (at least 32 bytes).
uv run alembic upgrade head
uv run timesheet-api
# In separate terminals with the same environment:
uv run timesheet-publisher
uv run timesheet-worker
```

`uv.lock` pins dependency resolution. After intentional dependency changes run `uv lock`, review, and commit the lockfile. See root deployment instructions for the container route.

## Checks

The local operator acceptance harness in `demo/rehearsal.py` uses the ordinary controller for authenticated requests and CSV verification, and separate host Docker authority for explicitly manual worker allocation. [Rehearsal instructions](../docs/DEMO_REHEARSAL.md) describe frozen recipes, common observation windows, resource sample coverage and cleanup. It exposes no application endpoint or cluster privilege.

```sh
uv run ruff check .
uv run pytest -m 'not integration'
# TEST_DATABASE_URL must identify a disposable PostgreSQL database.
uv run pytest -m integration
```

Tests may reset the configured test database. They must never target the application or an unrelated database. Exact verified runs and remaining gaps belong in [progress](../docs/PROGRESS.md).

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| DATABASE_URL | localhost PostgreSQL demo database | SQLAlchemy Psycopg URL |
| AMQP_URL | localhost RabbitMQ demo account | AMQP 0-9-1 connection |
| JWT_SECRET | none; API refuses short/missing value | HS256 key shared across API replicas |
| TOKEN_MINUTES | 30 | Access token lifetime |
| EXPORT_QUEUE | exports | Durable classic work queue |
| PUBLISH_INTERVAL_SECONDS | 1 | Publisher wait after a cycle, 0.1..120 seconds |
| PUBLISH_BATCH_SIZE | 100 | Publisher eligible records per cycle, 1..1000 |
| DEMO_CONTROL_URL | unset | Optional private publisher settings/observation service |
| DEMO_PUBLISHER_TOKEN_FILE | unset | Publisher-scoped credential file for that service |
| MAX_ATTEMPTS | 3 | Persisted generation failure threshold |
| RETRY_SECONDS | 2 | Consumer dependency retry delay |
| WORK_ITERATIONS | 0 | Disclosed synthetic SHA-256 loop per new result |
| WORK_DELAY_SECONDS | 0 | Disclosed synthetic wait per new result |
| WORK_MODEL | none | rows-v1 enables a bounded wait based on actual output rows |
| WORK_BASE_SECONDS | 1 | Fixed overhead for rows-v1 |
| WORK_SECONDS_PER_ROW | 0.02 | Added seconds per actual task output row |
| WORK_MAX_SECONDS | 18 | rows-v1 cap; configuration permits at most 30 seconds |

Synthetic work defaults to zero and is operator-controlled. Generation errors consume attempts; an unavailable DB before attempt recording does not. Publisher retries remain durable and unbounded with capped backoff because accepted work must not be discarded during an outage.

WORK_MODEL=rows-v1 requires the legacy iteration/fixed-delay controls to remain zero. It waits after actual CSV generation, outside database locks, using min(maximum, base + row count * cost). Consolidated tasks count all selected rows; completed redeliveries skip generation and the wait. Model settings are startup configuration, fixed within a run. [Demo data and calibration](../docs/DEMO_DATA.md) documents measured rendering separately from modeled service time.

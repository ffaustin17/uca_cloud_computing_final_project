# Shared backend architecture

## Modules and dependencies

`api`, `publisher`, and `worker` depend on `shared`; shared code does not import applications. `scenarios` is an operator entry point, not an HTTP endpoint. All processes read runtime configuration. Each process creates its own connection pools and metrics registry.

| Module | Responsibility |
| --- | --- |
| `shared/config.py` | Environment settings |
| `shared/db.py` | Engine/session factories; callers commit |
| `shared/models.py` | Relational schema and constraints |
| `shared/exports.py` | Consistent input capture, interval clipping, deterministic CSV |
| `shared/broker.py` | AMQP connection/topology |
| `shared/observability.py` | Low-cardinality counters/histograms, JSON events |
| `demo/` | Operator-only deterministic fixtures, API reconciliation and independent CSV verification/calibration |
| `shared/workload.py` | Pure bounded row-based service-time model for disclosed experiments |

## Relational ownership

User -> Jobs -> TimeEntries. A composite foreign key `(job_id, user_id)` prevents cross-user entry assignment even if application validation is missed. User -> ExportRequests -> ExportTasks -> ExportResults. Results use `task_id` as primary key; outbox has one unique row per task. Snapshot data is JSONB inside its owning request (the conceptual ExportSnapshot is not a separate table).

## Transaction boundaries

1. API: separate REPEATABLE READ session captures job labels/entries and inserts request/tasks/outbox, then commits before 202.
2. Publisher: lock pending outbox row, publish with routing checks/confirms, then commit publication state. A crash can duplicate messages.
3. Worker: record attempt in short transaction; generate from copied snapshot outside locks; lock task again, check terminal state, commit result/completion. ACK happens afterward on the AMQP thread.

Snapshots are application-write-once; the demo does not grant end users direct SQL access. CPU work does not hold task-row locks. Duplicate processing may use resources twice but final persistence serializes. Initial database writes are owned by a single PostgreSQL instance; do not infer replication from multiple consumers.

## Time and CSV

Inclusive local dates become UTC half-open bounds; timezone-aware timestamps preserve overnight/DST behavior. Entries clip to the selected interval. Whole-second entry precision avoids rounding ambiguities. Snapshot order and CSV encoding/line endings are stable. User-originated formula-like text is escaped. No input is re-read from mutable jobs/entries during a retry.

## Navigation

See each application ARCHITECTURE/API file for its process lifecycle and contract, and root `docs/ARCHITECTURE.md` for VM/network/control-plane layers. Alembic history owns deployed schema evolution; modifying ORM models alone does not migrate a database.

# Shared backend architecture

Release images bake public version/source identity into `/app/build-info.json`.
The API exposes it through `/version`; the portable release verifier also checks
container image IDs and the database Alembic revision. Operator-only
`release_snapshot` hashes all application rows in one read-only repeatable-read
transaction for idle update preservation checks. It returns no row contents and
has no application HTTP route. See [release operations](../docs/RELEASE.md).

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
| `demo/` | Operator-only fixtures, API reconciliation/verification, persistent control journal, scoped HTTP interface and independent bot admission/observation actors |
| `shared/workload.py` | Pure bounded row-based service-time model for disclosed experiments |

## Relational ownership

Gate 5 adds `demo/observe.py`, a separate read-only host operator process. It samples scoped PostgreSQL snapshots through the existing API container, Docker resources and task-correlated logs, sends finite source-timestamped observations to the controller, and reconciles Grafana annotations. `demo/metrics.py` omits stale sources and keeps UUIDs outside metric labels. The controller itself gains no infrastructure or DB credentials. [Monitoring guide](../docs/DEMO_MONITORING.md) records the view boundaries and query meanings.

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

The optional demo controller runs from the same image as a separate process. It accesses the application through authenticated HTTP only; a persistent file owns control revisions/admission evidence. Publisher runtime code validates the shared typed control messages. Infrastructure faults remain outside this process. [Live controls](../docs/DEMO_CONTROLS.md) documents state/restart boundaries.

The local recovery guardian is a separate operator process in demo/recovery.py, detached from its short-lived command client. It journals exact Compose container IDs/deadlines, claims controller ownership, invokes constrained Docker actions and verifies scope-specific artifacts before release. demo/operator_db.py runs only through operator Docker exec for scoped DB inspection/one-shot flags. Application/controller JWTs cannot invoke it. [Recovery runbook](../docs/DEMO_RECOVERY.md) defines interruption and host-loss limits.

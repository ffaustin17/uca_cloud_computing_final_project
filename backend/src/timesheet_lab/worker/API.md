# Worker interfaces

## Inbound message API

Consumes the publisher's v1 `{version:1,task_id:UUID}` JSON messages from EXPORT_QUEUE (default `exports`). Manual ACK; prefetch 1. Delivery flags and processing attempts are distinct: broker redelivered does not detect every publisher-created duplicate.

| Condition | Outcome |
| --- | --- |
| Result newly committed | ACK after transaction commit |
| Existing completed task/result | ACK without overwrite; duplicate metric |
| Generation failure below MAX_ATTEMPTS | NACK/requeue after delay |
| Exhausted generation attempts | Persist failed state, NACK without requeue -> DLQ |
| Malformed version/UUID, missing/failed task | NACK without requeue -> DLQ |
| DB unavailable | Do not ACK; retry/reconnect with delay |
| One-shot crash flag after commit | Exit 86 before ACK; replacement deduplicates |

## Output and persistence API

Insert one `export_results` row per task (primary key), storing UTF-8 CSV bytes, filename, SHA-256, row_count. Update task status/completed_at and clear the crash flag atomically. Consumers never edit snapshot/job/entry data. A consolidated task has null job_id; separate tasks each select a snapshotted job. Empty output is a successful header-only CSV.

## Configuration/lifecycle

DATABASE_URL, AMQP_URL, EXPORT_QUEUE, MAX_ATTEMPTS (3), RETRY_SECONDS (2), WORK_ITERATIONS (0), WORK_DELAY_SECONDS (0). SHA-256 loops and sleeps are disclosed synthetic workload controls; held constant across comparison runs. The crash flag is changed only by operator SQL/tools, never a public API argument.

WORK_MODEL defaults to none. rows-v1 uses WORK_BASE_SECONDS (1), WORK_SECONDS_PER_ROW (0.02) and WORK_MAX_SECONDS (18) to add min(maximum, base + actual output rows * cost) seconds. Reject nonfinite/negative parameters, maximum above 30 seconds, and combinations with legacy delay/iteration controls. Settings are operator-only startup configuration. No API request selects a delay. Metrics lab_csv_render_seconds and lab_modeled_wait_seconds record actual rendering and observed wait separately. task_work_finished logs task ID, rows, model, rendering duration and requested/observed wait; result_committed remains the persistence event.

SIGTERM drains in-flight work; configure grace longer than the expected processing interval. Connection loss requeues unacked work after broker detection. The process reconnects about every two seconds plus connection time; observed recovery must be measured rather than inferred from those settings.

TCP 9002 `/metrics`: `lab_processing_seconds`, `lab_export_latency_seconds` (unique result commits), `lab_operations_total{role="worker",outcome="delivery|redelivery|duplicate|ack|retry|reject|malformed"}`, default process metrics. Logs: task_received, result_committed, task_failed, worker_dependency_unavailable, worker_reconnecting, injected_crash_after_commit and task_ack_sent. The crash event includes its task ID, and task_ack_sent includes the duplicate flag after the ACK call succeeds. Gate 4 correlates commit/crash/redelivery/duplicate ACK for the same task; an increased process restart count alone is insufficient. Task IDs belong in logs, not metric labels. Counters are per-process and reset on restart; result timestamps/counts in PostgreSQL are authoritative evidence.

`lab_worker_busy` is one while this process owns a valid delivery through its ACK/NACK decision and zero when idle. It resets with the process; short deliveries can fall between scrapes. Native RabbitMQ connected/unacknowledged counts and task-correlated logs complement this sampled gauge.

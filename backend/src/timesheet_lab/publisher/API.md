# Publisher interfaces

This process has a message/persistence API, not REST routes for end users.

## Outbound AMQP contract v1

```json
{"version":1,"task_id":"00000000-0000-0000-0000-000000000001"}
```

Exchange: default direct exchange (`""`); routing key: EXPORT_QUEUE (default `exports`). Properties: `content_type=application/json`, persistent delivery mode 2, `message_id=task_id`. Queue is durable classic with `exports.dead` direct dead-letter exchange and routing key `dead`. DLQ defaults to `exports.dead`. No credentials, tokens, CSV payloads, or live time-entry references travel in messages.

Consumer must resolve task/request/snapshot in PostgreSQL and tolerate repeated task IDs. Breaking schema changes require another message version. Publisher uses mandatory routing and waits for broker confirms before its DB publication update.

## Persistence contract

Select unpublished rows whose `next_attempt_at <= now`, oldest first, one lock at a time. Record attempts and last error type; capped backoff is at most 10 seconds plus 0-0.5 seconds jitter. Outer reconnect loop polls about once per second; connection establishment can add delay. Published rows are retained as evidence. A broker outage may delay outbox publication indefinitely without losing intent.

## Operations

Environment: DATABASE_URL, AMQP_URL, EXPORT_QUEUE. TCP 9001 serves `/metrics` using prometheus-client. `lab_outbox_pending` is refreshed each loop; during DB failure it is stale, not proof of zero backlog. `lab_operations_total{role="publisher",outcome="published|retry"}` counts process-local events. Structured events: task_published, publisher_unavailable. Process restart resets counters; use counter-rate functions and durable DB timestamps appropriately.

Additional DB-derived gauges: `lab_outbox_oldest_seconds` and `lab_tasks{status}` (pending/processing/completed/failed). They are refreshed by the publisher even while RabbitMQ is down, but remain stale if PostgreSQL is unavailable. These counts are global to the application database; scope run-specific evidence separately.

SIGTERM stops after the current bounded loop operation. No HTTP liveness endpoint beyond metrics; a live metrics server does not prove successful publication. Use error logs, backlog age and broker/DB availability together.

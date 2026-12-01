# Publisher architecture

`main.publish_batch` locks one eligible outbox row using FOR UPDATE SKIP LOCKED, increments its attempt count, sends a versioned message with `mandatory=True`, and records `published_at` after confirm. The transaction holds the row lock across a bounded broker call, not across the entire backlog.

`shared.broker.topology` declares durable classic work/dead-letter queues. `confirm_delivery` enables synchronous confirms. Routing errors and negative confirms raise; failed sends retain the row and persist capped exponential backoff with jitter. Connection failures before a row is selected are retried by the outer loop; no accepted task is discarded.

A crash after confirm and before database commit leaves the row pending. A duplicate with the same task ID is correct and required to avoid losing ambiguous work. Publisher confirmation does not mean a worker completed the CSV.

Navigation: DB schema in shared/models.py; AMQP configuration in shared/broker.py; receiving contract in sibling worker/API.md. Retry failures log exception type, not connection URLs/secrets.

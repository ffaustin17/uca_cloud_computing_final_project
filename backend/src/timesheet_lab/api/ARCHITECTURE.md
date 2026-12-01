# API architecture

`main.py` declares routes, transactions, and response assembly. `schemas.py` validates inputs and rejects unknown fields. `auth.py` verifies JWT algorithm/issuer/audience/expiry and loads the current user. Shared models/exports own persistence and CSV snapshot semantics.

The browser receives a short-lived bearer JWT; all protected reads/writes filter by its subject. Foreign resources return 404. A task download additionally verifies task membership in the owned request. Background processing does not use JWTs, so logout/expiration cannot orphan accepted work.

Export creation uses a dedicated REPEATABLE READ connection because the authentication session has already queried the database. The new transaction snapshots selected job labels and clipped entries, inserts a request plus one task/outbox per artifact, commits, and only then returns 202. No AMQP call can make the database transaction depend on broker uptime.

Completion is derived from task states. `failed` at request level means all tasks are terminal and at least one failed; successful files remain downloadable. Up to 100 recent requests are listed in the prototype. Jobs/entries currently have no pagination; use bounded demo datasets and record admission/snapshot cost for large inputs.

Navigation: HTTP shapes/status codes are in API.md; shared constraints in `../shared/models.py`; transaction/snapshot logic in `../shared/exports.py`; recovery is implemented in sibling publisher/worker packages.

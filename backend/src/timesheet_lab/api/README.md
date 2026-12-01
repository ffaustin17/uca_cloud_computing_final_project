# API application

Entry point: `timesheet-api` (Uvicorn, TCP 8000). Owns authentication, job management, per-job time entries, export acceptance, owned progress, and downloads. Does not connect to RabbitMQ.

- [Architecture/navigation](ARCHITECTURE.md)
- [HTTP contract](API.md)
- Interactive OpenAPI: `/docs`; alternative viewer: `/redoc`; machine contract: `/openapi.json`.

Run migrations before startup. Provide `DATABASE_URL` and random `JWT_SECRET` of at least 32 bytes; see backend README. One server process per pod keeps process metrics clear; Kubernetes handles replication.

`/health/live` tests the process. `/health/ready` tests DB reachability, deliberately not broker availability. `/metrics` is for internal monitoring, not an authenticated application operation. Keep operational endpoints private in remote deployments.

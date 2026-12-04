# HTTP API contract

Base URL is `/api` through the frontend proxy, or `http://localhost:8000` directly. JSON bodies use snake_case. UUIDs identify records; ISO dates and timezone-aware ISO timestamps identify time. Unknown input fields are rejected. OpenAPI is generated from the running application at `/openapi.json`.

## Authentication

Public `GET /version` returns `{release,source_revision}` baked into the image.
A development checkout reports `development` and `unknown`. This route exposes
no runtime configuration or credentials. The frontend serves the same identity
at `/version.json`.

| Method/path | Input / output |
| --- | --- |
| POST `/auth/signup` | `{username,email,password,timezone?}` -> 201 `{id,username,email,timezone}` |
| POST `/auth/login` | `{username,password}` -> `{access_token,token_type,expires_in}` |
| GET `/auth/me` | Bearer token -> `{id,username,timezone}` |

Usernames are case-insensitive ASCII identifiers (3-64 characters; letters/numbers/underscore/dot/hyphen). Password length 8-128. Email syntax is validated without delivery/verification. Default timezone is America/Chicago. Signup does not implicitly log in. Tokens expire after TOKEN_MINUTES (default 30); logout is client-side token removal. No password reset, refresh tokens, email verification, or immediate revocation in v0.1.

Protected requests send `Authorization: Bearer <token>`. Invalid/expired/missing credentials return 401. The server selects ownership; input `user_id` is not accepted.

## Jobs and entries

| Method/path | Behavior |
| --- | --- |
| GET `/jobs` | List owned jobs, including archived |
| POST `/jobs` | Create; 201 |
| PUT `/jobs/{job_id}` | Replace editable job fields |
| GET `/jobs/{job_id}/time-entries` | List owned entries for one job |
| POST `/jobs/{job_id}/time-entries` | Create; 201 |
| PUT `/jobs/{job_id}/time-entries/{entry_id}` | Replace entry fields |
| DELETE `/jobs/{job_id}/time-entries/{entry_id}` | Delete; 204 |

Job input: `{name,position?,start_date?,description?,archived?}`. Archive preserves entries/export history; there is no destructive job delete. Entry input: `{started_at,ended_at,notes?}`. Timestamps require UTC offsets, whole-second precision and positive duration. Overlap between entries is currently allowed and counted independently; payroll validation is outside scope.

## Exports

POST `/exports` returns 202 only after snapshot/tasks/outbox commit:

```json
{"job_ids":["00000000-0000-0000-0000-000000000001"],"start_date":"2026-11-01","end_date":"2026-11-30","output_mode":"separate"}
```

Both dates are inclusive in the user's timezone. Select 1-100 distinct owned jobs, range at most 3660 days. Modes: `separate` (default, N CSV tasks) and `consolidated` (one CSV task). No date-eligibility lookup is required. Empty selected jobs produce header-only separate files. Entries crossing boundaries are clipped. Snapshot inputs survive live edits.

GET `/exports` lists up to 100 recent owned requests. GET `/exports/{request_id}` returns a request with `{id,created_at,output_mode,start_date,end_date,jobs,status,completed,total,tasks}`. Each task includes `{id,job_id,status,attempts,completed_at,error,filename,row_count,checksum}`. `job_id` is null for consolidated output. Task states: pending, processing, completed, failed. Request states: processing, completed, failed (terminal with one or more failed tasks).

GET `/exports/{request_id}/files/{task_id}` downloads CSV when available. Returns Content-Disposition and X-Content-SHA256. Foreign/mismatched IDs return 404; unfinished/failed result returns 409.

CSV columns: `job,position,start,end,duration_seconds,notes`. UTF-8, LF line endings, timezone offsets included, user formula-like cells escaped. Header-only CSV means successful empty output, not failure. Downloads are individual files; ZIP packaging is outside initial scope.

## Errors and operational endpoints

- 401: authentication failure. 404: missing/foreign resource, including any invalid selected job; export acceptance is all-or-nothing.
- 409: duplicate username or result not ready. 422: invalid input; body has FastAPI validation detail. Unexpected dependency failures are not represented as accepted work.
- GET `/health/live`: 200. GET `/health/ready`: 200/503 for DB reachability. Broker downtime does not make readiness fail.
- GET `/metrics`: Prometheus process/application metrics. No user-facing administrative failure injection endpoint exists.

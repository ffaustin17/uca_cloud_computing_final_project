# Live demo controls

Gate 3 implements these controls in the shared backend package. They are verified with Docker Compose and real PostgreSQL/RabbitMQ. The retained EC2 deployment still runs the earlier demo. [Independent fault scenarios](DEMO_RECOVERY.md) are implemented locally in Gate 4. [Gate 5 monitoring](DEMO_MONITORING.md) adds current-view Grafana panels, observed annotations and the Window action for UI exports. Kubernetes delivery remains a later gate.

## What runs

The controller is a separate process, `python -m timesheet_lab.demo.controller`, listening internally on port 9010. It owns a persistent journal and three independently authenticated HTTP clients. It can submit exports and verify downloads through the application API. It has no database connection, Docker socket or Kubernetes credentials. Only the publisher-scoped credential can read live publication settings and report observations.

The laptop's [demo-session.ps1](../tools/demo-session.ps1) is a thin client. Start returns after the traffic actor applies the requested revision; the controller continues after the terminal closes. Closing a browser/tunnel does not stop traffic. Duration, request and outstanding-task bounds stop admission and initiate drain. Inspect Status after reconnecting.

Normal, busy and burst mean **30, 10 and 3 seconds per active user**, respectively. Users are staggered across that interval, so three users offer approximately 0.1, 0.3 or 1 request/second. Request/task counts differ because separate mode creates one task per selected job. Defaults rotate five separate requests followed by one annual consolidated request, with distinct starting positions for each user. `-SeparateRequests` changes that ratio. The fixture seed fixes the histories and export sequence; pacing is deterministic rather than random.

## Local preparation

First prepare the exact fixture through the API using [DEMO_DATA.md](DEMO_DATA.md). Keep its private state file: the controller checks identities, jobs and every original entry before each new session. It refuses changed histories instead of modifying them. The fixture file's recorded external address can differ from the controller's internal API address; authenticated user IDs and fixture fingerprints must still match.

Prepare two independent token files under ignored `artifacts/demo-control/`, using a cryptographic generator and at least 32 characters each. Keep filesystem access private. Set these values in an ignored environment file:

```dotenv
DEMO_FIXTURE_FILE=C:/absolute/path/to/fixture-private.json
DEMO_OPERATOR_TOKEN_FILE=C:/absolute/path/to/operator.token
DEMO_PUBLISHER_TOKEN_FILE=C:/absolute/path/to/publisher.token
DEMO_CONTROL_PORT=49010
DEMO_BACKEND_IMAGE=timesheet-lab/backend:0.1.0
```

Use the same backend image for the controller and application roles. Build it after source changes. Enable [compose.demo.yaml](../infra/compose.demo.yaml) after the base file, followed by the lab's existing port/image override. Supply the ordinary private JWT environment as well. For example, from the repository root:

```powershell
docker compose --env-file .env --env-file artifacts/demo-control/control.env `
  -p YOUR_EXISTING_ISOLATED_PROJECT `
  -f infra/compose.yaml -f infra/compose.demo.yaml `
  -f artifacts/YOUR_LAB/compose.override.yaml up -d --no-build --wait
```

Keep the project's existing name and data volumes when reusing prepared fixtures. The controller adds its own `demo-state` volume, owned by UID 10001. Bind-mounted secret files are read-only. The host control port binds only to loopback. Do not use these Compose database/broker lab credentials on public interfaces.

## Presenter commands

Run these from the repository root. The default token path is `artifacts/demo-control/operator.token`; use `-TokenFile` for another private path. The default control address is `http://127.0.0.1:49010`.

```powershell
.\tools\demo-session.ps1 -Action Status
.\tools\demo-session.ps1 -Action Start -Profile normal -DurationSeconds 600 -MaxRequests 120
.\tools\demo-session.ps1 -Action Set -Profile burst
.\tools\demo-session.ps1 -Action Set -Profile normal
.\tools\demo-session.ps1 -Action Pause
.\tools\demo-session.ps1 -Action Resume
.\tools\demo-session.ps1 -Action Drain
.\tools\demo-session.ps1 -Action Status
.\tools\demo-session.ps1 -Action Export -Output artifacts/demo-control/my-run.json
```

`Set` also accepts `-IntervalSeconds`, `-Personas alice,bob` and `-SeparateRequests`. Start defaults to all three users, 600 seconds, 120 requests, at most 100 outstanding tasks and a 300-second drain timeout. Typed HTTP bounds cap sessions at 30 minutes/500 requests/500 outstanding tasks. A requested export reserves its expected task count before POST; crossing the admission bound drains the session rather than cancelling accepted work. Missed arrival slots are counted; the runner sends no catch-up burst for missed slots.

Pause stops new POSTs and continues observing/downloading accepted work. Its acknowledgement waits for any in-flight submission to resolve. Drain and Stop both stop admission, restore publisher startup defaults and verify tracked outputs. Their acknowledgement confirms that the actor applied this transition; **Status must reach Completed** to establish successful drain. Stop does not stop Docker, the API, workers or EC2. Unresolved work and drain timeouts remain visible as failures.

For publisher pacing:

```powershell
.\tools\demo-session.ps1 -Action Publisher -PublisherPaused true -LeaseSeconds 120
.\tools\demo-session.ps1 -Action Publisher -PublisherPaused false -IntervalSeconds 2 -BatchSize 2 -LeaseSeconds 120
.\tools\demo-session.ps1 -Action Publisher -Defaults
```

The interval is the wait **after** a cycle finishes; batch size caps eligible records attempted per cycle. It is not a transaction spanning that batch. Every record retains its own row lock, mandatory persistent send, broker confirm and publication commit. A live change finishes an in-flight record before taking effect; it wakes a wait and begins a new cycle. Graceful pause keeps the publisher process alive and metrics fresh. Stopping that process is a separate Gate 4 outage scenario.

An override has a lease, default 300 seconds and at most 30 minutes. The publisher caches it during a control outage, then independently returns to startup defaults (`PUBLISH_INTERVAL_SECONDS=1`, `PUBLISH_BATCH_SIZE=100`, unpaused). Restarting the publisher starts from those defaults while it fetches control state. A stopped publisher cannot acknowledge application. Keep its pacing fixed for a worker-scaling comparison.

Commands use a UUID plus the expected configuration revision. Repeating an identical command ID/body returns its saved acknowledgement; stale revisions and reused IDs with changed inputs return HTTP 409. The CLI retries a lost control response once using that same ID/body. It waits up to 20 seconds for the exact actor revision and reports pending/expired/superseded honestly. After an uncertain CLI result, inspect Status. A later command can supersede an earlier unapplied revision.

## Interruption and evidence

Controller restart preserves known request IDs and pauses admission. Explicit Resume restarts arrivals; accepted exports continue to be observed. A reservation interrupted before acceptance was durably recorded becomes `uncertain`; the controller refuses further admission. The export API has no client idempotency key, so it never blindly repeats an ambiguous POST. Inspect the stored admission time/persona and that user's `/exports` history before manual reconciliation. There is no force-reset command that discards unresolved requests.

The state file and exported evidence contain request/task IDs, original selection/date/mode, planned/actual submission times, revision events, verification rows/time/checksums and limits. Credentials remain in the separate fixture/token files. Up to 256 command acknowledgements and 1,000 events are retained; starting a subsequent session archives the preceding session under `runs/` in the state volume. Export the current run before starting another if you want a laptop copy. Unexpected journal/actor errors stop traffic and make `/healthz` fail; accepted IDs stay in persistent storage.

Controller `/metrics` exposes gauge observations for the current run and desired/applied revisions with bounded labels. Publisher metrics expose applied interval/batch/pause/default/revision, control availability and the timestamp of the last DB observation. Outbox/task counts are global to the application database. These endpoints are internal scrape surfaces; the loopback operator token is required for status/evidence/configuration. [Grafana panels and annotation delivery](DEMO_MONITORING.md) are implemented locally in Gate 5; [Gate 6 rehearsal](DEMO_REHEARSAL.md) verifies the complete control sequence.

Do not run historical recovery/scaling helpers alongside this controller. [Gate 4](DEMO_RECOVERY.md) provides coordinated fault ownership and the detached bounded restoration guardian. Ordinary modifying session/publisher commands are rejected while a recovery claim owns the lab. Posting an operator event records an observation; it cannot stop or restore infrastructure. Real one-to-four-worker KEDA behavior remains AWS acceptance work.

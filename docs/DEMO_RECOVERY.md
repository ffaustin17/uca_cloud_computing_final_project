# Independent recovery scenarios

Gate 4 provides three separate local Compose demonstrations. [Gate 4 results](GATE4_RESULTS.md) records actual verification. These commands use the persistent [Gate 3 controller](DEMO_CONTROLS.md) and the seeded [Alice/Bob/Charlie histories](DEMO_DATA.md). They do not operate the retained EC2 deployment.

## Setup and ownership

Run the prepared Compose stack with one worker, a healthy PostgreSQL/RabbitMQ/API/publisher/controller, an empty application queue and no unfinished exports. Publisher settings must be at startup defaults. Keep the row-based model fixed for the demonstration; the verified presentation scenarios use rows-v1 with base 1 second, 0.02 seconds per output row and an 18-second cap. These are disclosed simulated service times added after actual CSV generation.

Create an ignored `artifacts/demo-control/recovery.json` with the actual local project and absolute private-file paths:

```json
{
  "project": "YOUR_ISOLATED_COMPOSE_PROJECT",
  "control_url": "http://127.0.0.1:49010",
  "api_url": "http://127.0.0.1:48001",
  "operator_token_file": "C:/absolute/path/to/operator.token",
  "fixture_file": "C:/absolute/path/to/fixture-private.json",
  "run_directory": "C:/dev/projects/uca_cloud_computing_final_project/artifacts/recovery"
}
```

Use lowercase Docker project syntax for the placeholder. Evidence must stay under this repository's ignored artifacts directory. This adapter accepts loopback HTTP addresses and local Docker sockets; it rejects SSH/TCP Docker contexts. It uses Docker on the laptop and the existing backend environment, with no local VM or Kubernetes setup.

A detached guardian process holds an OS project lock plus a controller recovery claim. The controller rejects overlapping recovery or ordinary traffic/publisher mutations while the claim is active. A session starts paused, validates the exact fixtures, then the guardian records its baseline/container IDs and restoration deadline before stopping anything. App users retain application-only JWT permissions. The controller has no Docker access; the guardian uses the operator's Docker authority. Its narrow SQL helper runs inside the existing API container and is never exposed as an application endpoint.

## Presenter sequence

Start each scenario independently, after the preceding Status shows cleanup verified. Capture the JSON acknowledgement so subsequent commands use its run ID:

```powershell
$run = .\tools\demo-recovery.ps1 -Action Start -Scenario publisher | ConvertFrom-Json
.\tools\demo-recovery.ps1 -Action Status -RunId $run.run_id
# Explain the growing outbox. Restore early when ready, or let the timer act.
.\tools\demo-recovery.ps1 -Action Restore -RunId $run.run_id
.\tools\demo-recovery.ps1 -Action Status -RunId $run.run_id
```

Use `-ConfigFile artifacts/YOUR_LAB/recovery.json` on every command for a different configuration path. Run the other scenarios with their own Start calls:

```powershell
$run = .\tools\demo-recovery.ps1 -Action Start -Scenario broker | ConvertFrom-Json
# Inspect Status / Grafana, then Restore or wait for the deadline.
$run = .\tools\demo-recovery.ps1 -Action Start -Scenario worker -HoldSeconds 60 | ConvertFrom-Json
```

Start releases the terminal once the guardian reaches Observing, or reports startup pending if preparation takes longer. The guardian continues after that client exits. Status is concise; complete JSON lives in the returned evidence directory. Restore and Stop both request restoration/drain; their acknowledgement is a request, so inspect Status for the observed result. **Completed + passed true + cleanup_verified true** establishes a successful scenario. Failed with cleanup verified means the infrastructure/workload was restored but a scenario assertion was not met. CleanupFailed leaves ownership retained for investigation.

Defaults are eight requests from one scenario-specific user, two seconds apart, a 30-second observation limit and a 300-second drain timeout. Override with `-Requests`, `-IntervalSeconds`, `-HoldSeconds` and `-DrainSeconds`. Request counts are bounded to 1–40, holds to 10–120 seconds and drain timeout to 20–600 seconds. The schedule must fit the observation window. Closing the terminal does not shorten that window; the guardian requests restoration at its deadline and waits for actual readiness/drain. Docker/API command time and service startup add to observed recovery time. An early Restore can end admission before its target; Status then reports that assertion honestly.

### Publisher outage

Alice submits eight mixed requests from her five-job history. The guardian stops the publisher process, verifies it is stopped and leaves RabbitMQ/worker running. The API remains ready and accepts immutable snapshots/tasks/outbox records. Scoped SQL observations record unpublished count and oldest age while the publisher's own metrics endpoint is absent. On restore, the original publisher container starts, publishes durable intents and workers drain the tasks. Each result is checked against the independent fixture oracle and persisted checksum.

The verified default run produced 21 tasks. The number of tasks follows the export recipe; it is not a repeated empty forty-task batch. Publisher process outage is separate from Gate 3's graceful live pause.

### Broker outage

Bob submits eight mixed requests from his three-job history. RabbitMQ stops while API, publisher and worker remain running. PostgreSQL acceptance/outbox durability continues; the publisher retries its broker dependency. Restoration starts the original broker container with its retained storage, waits for health and verifies completion of the same accepted requests. The verified default run produced 13 tasks. A test terminated the starting client during preparation; the guardian still completed this scenario independently.

### Worker crash after commit, before ACK

Charlie begins with a 284-row annual consolidated export. The guardian briefly stops the sole idle consumer, accepts the target, verifies its request/user ownership and arms only that pending task. It then starts the original consumer. The worker commits its result and clears the one-shot flag atomically, exits 86 before ACK, and restarts under its existing policy. RabbitMQ redelivers the same task; the replacement observes the committed result and ACKs without regeneration.

Pass requires task-specific **result commit → injected crash → redelivered receipt → duplicate ACK sent**, a running consumer with an observed restart, one nonempty persisted target result, cleared flags and correct downloads. Manual stop/start can reset Docker's restart counter between scenarios, so a delta against the preceding run is not monotonic. The remaining requests continue during this sequence. Worker recovery is automatic; the presenter Restore command ends the observation period and verifies drain. It does not trigger the worker's restart.

## Interruption, cleanup and evidence

The guardian is detached from PowerShell and owns the timer while the presenter speaks. It catches ordinary errors and requests restoration in cleanup. A failed journal write still causes a best-effort start of the exact recorded service and disarming of its target. Atomic checkpoints retry brief Windows reader-sharing violations. Persistent failures remain failures; they do not erase the prior baseline or become a successful ownership rejection.

This is a process-level watchdog on the local Docker host. Docker/host loss or forcibly killing the guardian itself can interrupt restoration. After the host/control channel returns, inspect the recorded operation and use cleanup-only replay:

```powershell
.\tools\demo-recovery.ps1 -Action Recover -RunId $run.run_id
.\tools\demo-recovery.ps1 -Action Status -RunId $run.run_id
```

Recover uses the saved original container IDs and operation claim; it refuses to interfere with an active guardian, replacement/unrelated containers or a released run. It never repeats the fault. Accepted exports are retained; uncertain admission still requires investigation under the Gate 3 contract. A missing/deleted original container needs explicit operator investigation; recovery does not silently create new infrastructure. The future AWS adapter needs a watchdog on the remote deployment host.

Cleanup starts only the affected service, clears this run's one-shot flag, stops new admission, restores publisher defaults and waits for verified artifacts, zero unfinished/unpublished work, an empty application queue and one consumer. It then releases controller ownership. It never deletes results, purges application messages or changes unrelated containers. Each run keeps its own state/timeline, baseline/model settings, scoped SQL observations, controller evidence and filtered task-specific worker events. Token/password files and Docker inspect environments are excluded. [Gate 5 monitoring](DEMO_MONITORING.md) supplies locally verified Grafana panels/annotations; scoped SQL observations remain available even when the publisher is stopped.

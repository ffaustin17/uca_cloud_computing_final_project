# Interactive demo controller contract

Gate 3 implements the controller, HTTP bot scheduling and publisher live settings locally. See [DEMO_CONTROLS.md](DEMO_CONTROLS.md) for commands and [GATE3_RESULTS.md](GATE3_RESULTS.md) for verification. Gate 4 implements the detached Compose fault guardian and restoration checks. Grafana annotations and Kubernetes delivery remain later gates of [DEMO_REBUILD_PLAN.md](DEMO_REBUILD_PLAN.md). The earlier EC2 helper remains unchanged.

## Processes and permissions

Run one persistent demo controller with three independent HTTP bot clients. Keep it in the shared backend package with a separate process entry point. Compose and K3s run the same code. Place it with shared infrastructure, away from measured workers.

Bots use application credentials to log in, submit exports, poll statuses and verify downloads. The controller has no Docker socket, Kubernetes administrative credentials or direct authority to stop infrastructure. Existing operator access performs failure actions through a separate adapter: Docker Compose locally and kubectl in K3s.

The publisher reads its own runtime settings from the controller. It retains exclusive responsibility for outbox selection, broker confirmation, retry state and publication commits. Workers retain the existing persistence and ACK protocol. Session controls never change accepted snapshots or completed output.

## Private control transport

Use a small authenticated HTTP interface on controller port 9010, separate from the application API. In Compose, publish it on a loopback-only operator port. In K3s, use an internal ClusterIP Service; the laptop helper reaches it through the existing trusted SSH/operator forwarding path. No public ingress is required.

Generate two independent credentials outside source: an operator token and a publisher-scoped token. Mount them from protected local files or Kubernetes Secrets. Reject application JWTs at this interface. Never pass tokens in URLs or print them, passwords, Authorization headers or credential-bearing connection strings in logs or evidence. The publisher credential can only read publisher settings and report publisher observations.

Planned Kubernetes NetworkPolicies will allow controller-to-API traffic, publisher-to-controller traffic and the required monitoring/operator paths. The controller is not exposed through the frontend. Configuration/observation endpoints return no account passwords or access tokens.

## Session lifecycle

| State | Meaning |
| --- | --- |
| Idle | No active workload; startup preconditions may be checked |
| Starting | Validate fixture identities, dependencies and limits; authenticate bots |
| Running | Submit according to the current schedule and independently observe earlier requests |
| Paused | Stop new submissions while tracking accepted work |
| Draining | Accept no new submissions; wait for tracked work and verify artifacts |
| Completed | All tracked work verified, operator cleanup observed and evidence finalized |
| Failed | Preserve evidence and the precise failure; retain accepted work and report cleanup state |

Only one modifying session may own the lab. Start refuses unfinished work, conflicting recovery/scaling operations and an existing active owner. Use bounded session/traffic/outstanding-work limits and a deadline; show their values in status. Expiry stops new submissions. A drain timeout reports failure and remaining IDs rather than deleting accepted work or reporting success.

Normal, busy and burst profiles specify active personas, per-person arrival intervals, job selections/date-range distributions and export-mode weights. Gate 2 calibration determines numeric presets. Pause, normal/burst changes and eventual stop operate on the same remote session; the PowerShell command returns without keeping the producer attached to that terminal.

## Configuration revisions and acknowledgement

Persist validated desired state and a monotonically increasing revision in a small controller-owned JSON file. Replace the file atomically and permit one writer. Use a persistent local volume in both deployments. Keep fixture credential references in state; credentials live in protected files/Secrets. Store sanitized control events and observations separately.

An operator mutation includes a unique command ID and the expected configuration revision. Repeating the same ID/body returns its existing acknowledgement without repeating an action; a different body with that ID or a stale revision returns a conflict. Validate the complete change before saving it. Partial application remains visible in status.

An acceptance response contains command ID, desired revision, accepted time and the affected actor. GET /v1/commands/{command_id} adds application_state (pending, applied, superseded, expired or observed). GET /v1/status supplies the session ID, desired/applied revisions and fresh actor observations. CLI output waits a bounded time for the relevant acknowledgement and reports timeout honestly. A stopped publisher is shown as stopped, with any settings awaiting its next start. An accepted configuration write alone is not proof that a running actor applied it.

Use UTC epoch values for cross-process timestamps and persisted session/lease deadlines, and monotonic time for in-process arrival schedules and bounded waits. Record requested, applied and actually observed transitions separately. Annotate Grafana with applied traffic changes and observed faults/restorations.

## Initial HTTP operations

| Method and path | Actor | Purpose |
| --- | --- | --- |
| GET /healthz | Internal health | Controller initialized; traffic actor remains alive |
| GET /v1/status | Operator | Session, desired/applied settings, freshness and pending work |
| GET /v1/commands/{command_id} | Operator | Retained command acknowledgement and application state |
| GET /v1/evidence | Operator | Sanitized current session and bounded event timeline |
| POST /v1/start | Operator | Start a bounded session from a named profile |
| POST /v1/window | Operator | Establish an idle UI observation scope, duration 30–1800 seconds |
| POST /v1/telemetry | Operator | Submit bounded, source-timestamped current-view observations |
| POST /v1/traffic | Operator | Change pacing/profile, active personas or pause submissions |
| POST /v1/drain | Operator | Stop admission and verify accepted work |
| POST /v1/stop | Operator | Request bounded drain and verify artifacts |
| POST /v1/publisher | Operator | Change interval, batch cap or graceful pause |
| GET /v1/publisher | Publisher | Read only the publisher settings/revision/expiry |
| POST /v1/publisher/observations | Publisher | Report its applied revision and cycle state |
| POST /v1/operator-events | Operator | Record actual failure, restoration and cleanup observations |
| POST /v1/recovery/claim | Operator | Claim exclusive recovery ownership from a healthy idle baseline |
| POST /v1/recovery/release | Operator | Release after restored defaults/dependencies and resolved accepted work |
| GET /metrics | Monitoring | Bounded-label metrics without credentials |

The operator failure adapter changes infrastructure and records observations; an event POST alone never performs or verifies a fault. Publisher-only credentials cannot mutate desired configuration or session state. Typed bounded request models and credential-scope tests are implemented in Gate 3. Gate 4 records observed container states, scoped SQL observations and restoration through a detached local guardian.

## Traffic scheduling and accepted work

Gate 5 adds a current view to status: a UI acceptance-time boundary or exact bot session identity. Window requires a fresh idle baseline and rejects recovery/unfinished work. Telemetry validates that view ID, observer UUID, increasing sequence and delivery clock within ten seconds. Replays are ignored; wrong-view/older snapshots are rejected. Finite typed observations carry independent database/Docker/log/API times. The metrics endpoint omits expired sources after ten seconds. Controller restart invalidates the old snapshot; task event IDs remain deduplicated. This endpoint records operator observations and performs no database/Docker operations. [Monitoring runbook](DEMO_MONITORING.md) defines each panel and local adapter.

Give each persona a separately seeded arrival stream and application session. Schedule a future request independently of whether earlier accepted exports have completed. Poll/download accepted exports in separate bounded tasks. Preserve planned and actual submission times, selected jobs, mode, task IDs and outcomes.

Planned arrival timestamps use a paired wall/monotonic sample captured before journal application; fsync/control latency remains observable in actual submission lateness.

Bound HTTP concurrency and total admitted work. If the generator misses its schedule or hits a limit, expose missed arrivals, admission errors and offered versus accepted rates. Do not silently reduce load and describe the run as the original schedule. Session limits stop further admission; they do not cancel committed exports.

The existing export POST has no client idempotency-key contract. After an ambiguous submission response, record an uncertain admission and stop the affected stream for investigation instead of blindly resubmitting. A clear authentication rejection may trigger login and a bounded retry. Automatic safe retry of ambiguous export acceptance requires an explicit API extension and tests first.

Use the five-to-one separate/consolidated mix as a starting profile, retaining distinct request/task counts. Check downloads against saved task checksums and independently known fixture expectations. Separate tasks may have identical bytes; result uniqueness is enforced by task identity.

## Publisher live settings

Expose positive bounded publication interval and integer cycle batch limit, plus a graceful-pause flag. Define the interval as the wait after a publication cycle completes. Under sustained eligible backlog, the batch/interval ratio approximates the maximum average publication rate, with broker/DB time adding overhead. Respect next_attempt_at and cap cycle work even while backlog remains.

Fetch settings with a short timeout, validate them and report the applied revision. Refresh/wake the wait in small bounded steps so a change is observable promptly. Apply batch changes at a cycle boundary; finish the current confirmation/transaction before graceful pause. Never sleep with an outbox row locked.

Retain one-record transactions, SKIP LOCKED, mandatory routing, persistent messages, confirms and publication marking afterward. Failed or ambiguous publication retains intent and the task ID. A broker/process outage remains a distinct operator action from graceful pause.

Operator overrides carry an expiry. During a control-channel interruption, use the last valid settings until expiry, then restore documented startup defaults and expose the transition. Keep startup defaults available when no controller URL is configured so ordinary deployments retain their current behavior. Define explicit tests for unavailable controller, stale settings, controller restart and expired pause.

Update outbox/age/health observations independently of publication pacing. Report the timestamp/freshness of measurements. A slow publication interval must not turn the dashboard into a long-lived stale snapshot. Keep publisher batch/interval fixed during a measured scaling comparison.

## Fault ownership and cleanup

[DEMO_RECOVERY.md](DEMO_RECOVERY.md) documents the implemented local guardian. Before stopping a publisher/broker or arming a worker fault, the operator adapter records the baseline and arms a bounded restoration action that survives loss of the interactive terminal. If independent restoration cannot be armed, reject the fault. Presenter checkpoints have a maximum hold time. Verify the actual stopped/restored process or pod state before reporting it.

Only the operator adapter holds infrastructure permissions. A one-shot crash flag belongs to a targeted task and is cleared with the existing result transaction. Cleanup never deletes results, purges accepted work or changes unrelated containers/VMs. Restoration reports requested and observed readiness separately.

Controller restart reads persistent session state, marks its interruption and re-observes tracked work. Resume admission only through an explicit validated command; preserve pending IDs. Expired publisher settings recover independently of controller availability. Fault restoration remains the operator watchdog's responsibility, with a subsequent status/reset verifying the lab baseline.

## Evidence and implementation acceptance

Save a sanitized run manifest, fixture/model versions, initial settings, command/event timeline, planned/actual arrivals, tracked requests/tasks, actor revisions, metrics coverage and artifact verification. Keep request/task UUIDs in evidence/logs; metrics use bounded persona, mode and phase labels. UUIDs are not Prometheus labels.

Gate 3 tests must exercise independent user scheduling, live normal/burst/normal changes, pause/drain, revision conflicts/repeated commands, malformed or unauthorized controls, publisher reload/expiry, controller interruption and safe restart. Gate 4 verifies actual Compose failures and independent restoration; Kubernetes adapter behavior is validated against AWS in Gates 9-10. Gate 6 rehearses application behavior with Compose and statically validates deployment artifacts. Gate 10 proves on AWS that KEDA, rather than the workload runner, changes worker replicas in response to demand. No local Kubernetes environment is required.

## Recovery ownership and paused preparation

Command messages accept an optional operation_id. An active recovery claim requires its matching UUID on operator mutations; ordinary traffic/publisher changes are rejected until verified release. The ownership record survives controller restart, and unresolved work blocks release. Start additionally accepts paused (default false) and an initial_sequence override for a reproducible targeted export. Gate 4 starts paused, validates fixtures, records a durable restoration plan, then changes infrastructure through its separate guardian. Claims require publisher defaults; release checks fresh DB/broker observations, zero unfinished/unpublished work and a terminal resolved session. The guardian separately checks one consumer, an empty queue, exact container identities and target flag cleanup before release.

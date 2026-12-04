# Gate 3 live control verification

Executed locally December 3, 2026. Implementation commit: 7bab789. [DEMO_CONTROLS.md](DEMO_CONTROLS.md) is the operator runbook. This gate verifies application/control behavior with Compose; it does not establish KEDA scaling or cloud capacity.

## Environment and isolation

Reused only the owned `timesheet-gate2-20261203` project and its seeded application volumes. New backend image tag: `timesheet-lab/gate3-backend:20261203`; previous Gate 2 images remain intact. Existing ports remain PostgreSQL 45433, AMQP 45674, management 45675, API 48001 and frontend 48081, all loopback. The optional controller adds loopback 49010 and a separate persistent `demo-state` volume.

The three fixture users retain ten jobs/2,268 original entries. Live checks used one consumer and WORK_MODEL=none, exercising actual rendering without added waits. Integration fixtures reset only `gate3_test` and use `exports.test`, separate from the application database/queue. No VirtualBox, Kubernetes cluster or AWS operation occurred. The local Docker engine was already available; the pre-start running-container inventory was empty.

## Actual live checks

| Check | Observed outcome |
| --- | --- |
| Normal/burst/normal, independent users | 14 accepted requests, 28 tasks, all three users and both export modes |
| Publisher graceful pause | Requests continued arriving while publication stopped; outbox rose and DB observations remained fresh |
| Submissions paused | Offered-request count remained unchanged during a three-second observation |
| Publisher reload | Interval two seconds/batch two applied without process restart; backlog declined across bounded cycles |
| Drain | All 28 artifacts matched independent fixture rows/time/checksums; startup publisher defaults restored |
| Controller restart with pending exports | Same session and all 12 known request IDs retained; no new admission until explicit Resume |
| Explicit resume and Stop | One additional request admitted; all 13 requests/27 tasks verified before Completed |
| Publisher pause lease/control outage | Five-second pause expired while controller was stopped; publisher metrics independently showed unpaused/default settings |
| Reconnection | Expired command reported expired; explicit defaults applied |
| Session deadline | A five-second bounded session automatically drained and verified seven accepted requests/twelve tasks on the final image |

Commands returned actor-applied acknowledgements and released the terminal. Repeated identical HTTP command IDs/bodies returned their original acknowledgements; duplicate active-session starts returned 409. No accepted export POST was blindly retried. Controller-restart checks deliberately waited for admission to settle before restarting, while accepted exports remained unfinished. The ambiguous-admission boundary is covered by tests and preserved as uncertain instead of claimed recovered.

Exact counts/timestamps, desired/applied revisions, request/task IDs and per-artifact verification are retained under ignored `artifacts/gate3-20261203/`: `live-controls.json`, `restart-before.json`, `restart-after.json`, `lease-before.json`, `lease-controller-down.json`, `lease-after.json`, `deadline-final.json` and PowerShell evidence exports. Fixture credentials, token files and private Compose environment are separate and excluded from public evidence inventories. The script fixtures under that directory reproduce the executed checks against this owned lab; the general runbook describes the supported commands.

## Source and integration checks

Final pytest: **54 passed**, comprising 44 unit/control/fixture cases and ten real PostgreSQL/RabbitMQ integration cases, in 16.83 seconds. Four warnings are existing dependency categories: Starlette/httpx test-client deprecation and three Pika BlockingConnection call-site warnings. No new dependency or schema migration was introduced.

New checks cover exclusive controller ownership, atomic revision/replay/conflicts, stale/invalid baseline observations, operator/publisher credential isolation, invalid changes, cached publisher expiry, controller-generation replacement, uncertain admission without retries, bounds/drain, retained IDs after restart and unexpected actor errors stopping traffic. A new real-service case confirms the cycle cap and stop predicate leave remaining durable intents untouched. Existing ownership/snapshot/output-mode, concurrent duplicate persistence, publish failure/backoff and commit-before-ACK redelivery checks still pass.

Verification command, from `backend/`, with only disposable service URLs in the process environment:

```powershell
$env:TEST_DATABASE_URL = 'postgresql+psycopg://lab:lab@127.0.0.1:45433/gate3_test'
$env:TEST_AMQP_URL = 'amqp://lab:lab@127.0.0.1:45674/%2F'
.\.venv\Scripts\python.exe -m pytest -q
```

Ruff, application OpenAPI freshness and the opt-in Compose configuration check pass. The application HTTP contract itself is unchanged. The controller's typed operations are documented in [DEMO_CONTROL_CONTRACT.md](DEMO_CONTROL_CONTRACT.md). No frontend source changed, so a new frontend build/browser rehearsal was unnecessary for this gate.

The first sandboxed Windows asyncio test run stalled creating its internal socketpair; the captured stack identified the socket restriction. That run was interrupted and tests passed outside the restricted sandbox. An initial PowerShell argument-construction error was corrected before the first accepted session. A read-only container assertion initially hit Windows quote parsing and passed when sent through stdin. These were local harness issues; they are not application/cloud results.

## Remaining gates

Actual publisher/broker outages, worker crash control and an independent restoration watchdog are Gate 4. Grafana panels/annotations are Gate 5. Kubernetes manifests/controller delivery and the 1â€“4-worker KEDA graph are verified in later AWS gates. Startup defaults remain available without the controller, and publisher pacing must remain fixed during the scaling comparison. The historical EC2 helper/deployment is unchanged; do not run its mutation scenarios alongside the new controller.

An ambiguous admission requires operator investigation using the durable journal and that user's export history; there is no discard/reset shortcut. Complete-session archives are retained locally in the controller volume. Model/deployment settings should accompany exported run evidence during the full Gate 6 rehearsal. No CPU-throughput, autoscaling or cloud-performance claim is drawn from these functional checks.

## Final state and cleanup

Final image ID: `sha256:b6de4aa37937557c632a0117eff9019c89776562ccd2cc95499b128ab18076af`. The closing image includes separate broker-observation freshness, so an old successful broker check cannot establish a fresh startup baseline. The final deadline run was repeated after that safeguard; the preceding run evidence was retained separately.

Before shutdown: three users, ten jobs, 2,268 entries, 120 results with valid persisted SHA-256 checksums, zero unfinished tasks and zero unpublished records. Application queue `exports` had zero ready/unacknowledged messages and one consumer. Its DLQ was empty. Five messages in the separate disposable `exports.test` queue were retained from integration fixtures; they do not represent application backlog. The current controller session was Completed with publisher defaults restored.

Stopped only the owned Compose project; application/controller volumes and evidence remain. The final docker ps inventory was empty. The engine was left in its pre-existing running state. No unrelated container or VM was changed. Thirteen sanitized evidence files have hashes in ignored `public-evidence-manifest.json`, tied to source commit 7bab789; private fixture/environment/token files are excluded. The next gate is independent recovery scenarios with bounded operator restoration.

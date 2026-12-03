# Gate 2 fixture and calibration results

Executed locally on December 3, 2026. Fixture/API foundation commit: 50e3df4; worker integration is the next Gate 2 commit. This gate used isolated Docker Compose services. No VirtualBox or AWS operation occurred.

## Fixture and safe preparation

work-history-v1, seed 6397, covers June 2025-November 2026 in America/Chicago:

| Persona | Jobs | Original entries | November rows | Quarterly rows | Annual rows |
| --- | --- | --- | --- | --- | --- |
| Alice | 5 | 1,096 | 57 | 179 | 738 |
| Bob | 3 | 738 | 36 | 116 | 488 |
| Charlie | 2 | 434 | 18 | 70 | 284 |

The histories have uneven client assignments, varied blocks/notes, lunch breaks, seeded leave and positive non-overlapping intervals. Charlie's explicit overnight shifts exercise clipping across both a clock change and a month boundary. The independent oracle expects three elapsed hours from the first shift and two from the second within November.

Seeded all 2,268 entries through ordinary authenticated HTTP. A second seed created zero entries. Tests confirmed safe resume when the server committed an entry but its response was lost, and refusal to overwrite extra/edited data. Private credentials remain only in ignored fixture-private.json. No existing account/database/project was reset.

## Export semantics and correctness

Generated eighteen requests: each user, each monthly/quarterly/annual period, and both output modes. All thirty-nine task downloads passed independent fixture-field, row-count, duration and checksum validation. The oracle reads original fixture records and uses Unix-second clipping; it does not call the production renderer or saved snapshot helper.

Real PostgreSQL tests also verified unchanged results after live entry/job edits, task-specific modeled cost, and skipping modeled work on completed redelivery. Existing ownership, concurrent duplicate persistence, publication/redelivery and durable outbox-failure checks remain passing.

Final application DB: three users, ten jobs, 2,268 entries and forty-one results (thirty-nine verification tasks plus two size-check tasks). Every saved checksum matched its bytes, each task had one result, and unfinished tasks/pending outbox were zero.

## Actual rendering and configured model

The pure calibration measured thirty render repetitions for each of thirty-nine cases and checked deterministic output. Representative median values below come from calibration.json; raw samples and p95 values are retained. These are local rendering measurements, not AWS throughput.

| Report | Rows | Median actual rendering | Added rows-v1 wait |
| --- | --- | --- | --- |
| Alice monthly consolidated | 57 | 0.4405 ms | 2.14 s |
| Alice quarterly consolidated | 179 | 1.5965 ms | 4.58 s |
| Alice annual consolidated | 738 | 7.6781 ms | 15.76 s |
| Bob monthly consolidated | 36 | 0.3553 ms | 1.72 s |
| Bob annual consolidated | 488 | 3.8220 ms | 10.76 s |
| Charlie monthly consolidated | 18 | 0.1497 ms | 1.36 s |
| Charlie annual consolidated | 284 | 2.2803 ms | 6.68 s |

WORK_MODEL=rows-v1 adds min(18, 1 + 0.02 * actual output rows) seconds under the default parameters. It is explicitly simulated service time. Operator configuration rejects nonfinite/invalid values, maxima above thirty seconds and mixing with the legacy delay/iteration controls. Defaults keep the model disabled. Rendering, waiting and final result persistence remain outside/inside their existing transaction boundaries respectively; the AMQP connection thread continues servicing heartbeats.

The workload recipe is five separate requests followed by one consolidated request per persona cycle. The calibration's all-three-user interval candidates are 30/10/3 seconds for normal/busy/burst, offering 0.411/1.233/4.11 modeled service-seconds per second. These estimates inform future calibration; they do not prescribe actual KEDA replicas. Gate 3 implements independent schedules and live pacing; automatic scaling is verified on AWS later.

## Observed two-consumer concurrency

Configured two real consumers, each with the existing 0.5-CPU/256-MiB Compose limit, and the default rows-v1 model. Submitted Alice's annual consolidated export first, observed processing, then submitted Bob's monthly consolidated export.

| Export | Added wait | Observed wait in worker | Acceptance to result commit |
| --- | --- | --- | --- |
| Alice, 738 rows | 15.76 s | 15.76018 s | 15.972592 s |
| Bob, 36 rows | 1.72 s | 1.72015 s | 2.743297 s |

Bob completed while Alice was still processing. Both downloads matched independent fixture expectations. Acceptance-to-commit includes publication/queuing and runtime overhead; observed wait is measured separately. Runtime rendering was 0.0105645s for Alice and 0.0066498s for Bob. This check proves actual consumer concurrency with modeled service time and manually configured worker counts, rather than CPU performance or Kubernetes elasticity.

The runtime backend image shared by API, publisher and both workers was sha256:0051b5c337c2976a17768acb6ab763fcec9d2cc5e7f68f764c078eafa5a76133. The operator CLI ran from the working tree; immutable release packaging remains Gate 7.

## Verification and environment

- Full backend pytest: 36 passed in 13.68 seconds, comprising 27 unit and nine real PostgreSQL/RabbitMQ integration cases. Three existing Starlette/httpx/Pika deprecation warnings remain.
- Ruff passed; OpenAPI snapshot is current. No HTTP request/response schema changed.
- All existing/EC2 Kubernetes overlays rendered and placement/resource/scaler/isolation invariants passed after adding default-disabled model settings. This was a static check with no cluster or AWS access.
- The system Python lacked PyYAML, and the first offline tool attempt had no cached pinned package. Ran the verifier successfully using uv with PyYAML 6.0.3 in an isolated artifacts tool environment. Application dependencies/lockfiles were unchanged.
- Docker initially was still starting and returned HTTP 500 for the first build attempt. Preserved that output, waited for engine readiness and successfully built/started the project. This was a tool-startup transient.

Project timesheet-gate2-20261203 used dedicated volumes, gate2 image tags, and loopback ports PostgreSQL 45433, AMQP/management 45674/45675 and API/frontend 48001/48081. Tests used only gate2_test and exports.test; application fixture data stayed in timesheet. Other projects/images/volumes were preserved.

After verification, restored one consumer with WORK_MODEL=none, zero legacy delay/iterations and an empty exports queue (one consumer, zero ready/unacknowledged messages). Stopped the owned project with its volumes/data retained. Docker remained running for unrelated active containers; no operator command targeted those workloads.

## Evidence and next gate

Ignored artifacts/gate2-20261203/ contains calibration.json, calibration-with-mix.json, seed-first/repeat reports, verify-real-csv.json, size-check.json, final-data-check.json, worker-model-events.jsonl, pytest-release.txt, manifest/build/restore logs, image identities and queue/status snapshots. A separate public-file checksum inventory excludes private credentials/environment configuration. [DEMO_DATA.md](DEMO_DATA.md) contains preparation, verification and calibration commands.

Gate 2 passes. Gate 3 is next: persistent bot sessions, live traffic/publisher controls, revision acknowledgements and safe interruption behavior. Current code provides fixtures and startup workload modeling; it does not yet implement the interactive controller. Presentation-specific timing and actual AWS scaling remain later gates.

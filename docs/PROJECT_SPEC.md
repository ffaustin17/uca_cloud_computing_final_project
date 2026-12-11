# Project specification (durable intent)

Status: accepted design captured from the project conversation on 2026-11-30 (America/Chicago). This file is the static source of intent. Implementation progress belongs in PROGRESS.md.

## Purpose and course requirements

Project: **A Look into Reliability and Elasticity in Event-Driven Document Generation Systems**, using a personal timesheet application. Student: Fabrice Faustin; individual CSCI 6397 project.

The provided course materials require a working cloud prototype, source/configuration, reproducible deployment instructions, sample data, architecture diagram matching the implementation, technical evaluation, approximately 6-8 page graduate report, and 10-15 minute presentation with a live technical demonstration. Course-grade weights: prototype 12%, report 8%, presentation/demo 5%. The course's original approved baseline is VirtualBox Ubuntu + Docker + K3s/Kubernetes; instructor acceptance of AWS as the primary environment remains unconfirmed. The user selected AWS because the VirtualBox setup was unreliable and explicitly excluded further VirtualBox/local Kubernetes setup on December 3, 2026.

Teacher feedback requires quantitative 1 versus 2 worker comparison using completion time/throughput and queue depth, plus recovery behavior after broker and worker failures. Scaling triggers must be explicit. If time permits, compare fixed allocation and queue-depth automatic scaling for completion time and resource use. The user prioritizes project quality; do not invent a deadline.

The UI alone is insufficient. Explain virtualization, container runtime, network paths/protocols, orchestration, persistent storage, acknowledgements, replication limits, scaling control loops, builds, and experiment methodology.

On December 10, 2026 the user selected an 8-9-page report target, including
figures and references, and approved the breadth-first production/audit sequence
in [REPORT_PLAN.md](REPORT_PLAN.md). This authoring preference preserves the
original course guidance above. Event-driven computing, reliability and
scalability must be explicit in the report's central argument.
In the subsequent sentence-flow review, the user explicitly prioritized explanatory
flow and authorized additional pages beyond the initial 8-9-page authoring range.
The user then set a hard maximum of ten pages, including figures and references,
and directed expansion toward familiar scenarios and conceptual grounding rather
than additional implementation detail. This is the current report constraint.
The user also requires the project's own evidence to be accessible through the
GitHub repository cited in the report. Publish reviewed, credential-free evidence
records and reproduction tools; keep private operational material local.

## Application scope

### Accounts

- Signup: unique username, syntactically valid email (no verification or email delivery), password; immediately usable.
- Username/password login; signed, expiring JWT access token. Initially no refresh-token system or Redis dependency. Logout clears the browser session; issued JWTs remain valid until expiration unless revocation is later added explicitly.
- Hash passwords using Argon2. Derive user identity from verified token, never client-supplied owner fields.
- Users only access their own jobs, entries, export requests, statuses, and results. All selected jobs must be owned by the requester. Background work uses internal credentials, not stored user JWTs; accepted tasks survive logout/expiry.

### Three separate operation areas

1. **Jobs**: manage employment/work relationships (Burger King, Acme Corporation, Microsoft, self-employment). A job is not a processing task. Required name; optional position/title, start date, description; archive preserves history. Address and work schedules are not required.
2. **Time entries**: choose one owned job; create/edit/delete start/end timestamps and optional notes. Job must exist first; end must exceed start. Duration is derived. User timezone controls display and calendar range interpretation. Overnight entries are supported.
3. **Timesheets**: choose an inclusive calendar date range; explicitly select one or more owned jobs; choose separate CSVs (default) or one consolidated CSV; request generation; see progress; download results. Arbitrary subsets are supported; Select all is a UI convenience, not a third export mode.

Job selection lists owned jobs without a preliminary date-range eligibility query. Selected jobs without entries produce header-only CSVs in separate mode. In consolidated mode they contribute no rows; if all are empty the result is header-only. The snapshot retains selected job metadata even for empty jobs.

Internally convert dates in the user's IANA timezone to [start, next-day-after-end). Include only the portion of entries overlapping that interval. Store timestamps in UTC. Keep seconds precisely; avoid accumulating floating-point time errors.

### Export semantics

- Separate mode: one request -> N independent tasks -> N job-specific CSVs for N selected jobs.
- Consolidated mode: one request -> one task -> one CSV containing a job column.
- Capture job labels, matching entries, range, and timezone in an immutable snapshot when accepting the request. Subsequent entry edits or job renames do not change accepted results.
- Save snapshot, request, tasks, and outbox intents in one database transaction, using a consistent view of selected data. Return 202 only after commit.
- Export task ID is the idempotency key for a result. A unique constraint enforces one saved artifact per task. Duplicate computation is possible; duplicate committed artifacts are prevented.
- Track progress per task and aggregate it for the request. Distinguish unique completed tasks from delivery/processing attempts.

## Architecture and stack

Frontend: React + TypeScript + Vite + Tailwind, static deployment, periodic progress polling. Backend: Python + FastAPI/Pydantic + SQLAlchemy/Psycopg/Alembic. RabbitMQ client: Pika, direct confirms/ACK control. Standard CSV generation. Shared backend package/image with separately deployed API, publisher, and worker commands.

PostgreSQL stores users, jobs, entries, export metadata, snapshots, outbox, and small CSV results. The result and task completion commit atomically. RabbitMQ is the work queue. K3s runs containers using containerd. Docker builds images. KEDA/HPA controls worker Deployment replicas. Prometheus/Grafana plus structured logs provide telemetry. A Python operator CLI drives workloads/failures and captures evidence. No initial Redis, Celery, object store, service mesh, or external AI calls are needed.

Use one API process per pod initially. Publisher initially one replica; workers independently scale from one to two. Keep AMQP heartbeats serviced during processing. Use manual consumer ACKs, initially prefetch 1, durable queue, persistent messages, publisher confirms, routing failure detection, bounded retry/backoff, graceful termination, and observable errors.

### Reliability invariants

1. API acceptance means the request and publish intent are committed together.
2. Publisher marks an intent published only after successful routing and broker confirmation. Ambiguous publication may be retried.
3. Worker ACK occurs only after result/completion commit, or after verifying an existing committed result.
4. Retry uses the same immutable snapshot. The result is unique per task; concurrent duplicates cannot overwrite it.
5. Broker outage does not invalidate API readiness if PostgreSQL remains usable. Liveness is not a test of every remote dependency.
6. Retries do not spin forever on malformed/permanent errors without visibility. Define retry exhaustion and dead-letter behavior explicitly.

This is at-least-once delivery plus idempotent persistence, not exactly-once execution.

## Local deployment and limits

Verified Windows host at planning time: 15.88 GiB usable RAM, 4 physical cores/8 logical processors; approximately 103.5 GiB free on C:. Existing VM CSCI4335-VM01 is configured for 4 GiB RAM and NAT; guest release and K3s state were not verified.

Use isolated Docker Compose projects locally for application development, PostgreSQL/RabbitMQ correctness, controller/publisher behavior, failure recovery and dashboard rehearsal. Preserve existing workloads and data. Local VM allocations are no longer part of the rebuild; do not provision or start a VirtualBox/local Kubernetes lab.

Run actual K3s/KEDA, pod scheduling, cross-node networking and storage verification on AWS after local acceptance and cloud scope review. Use the EC2 private VPC network for nodes. Explain the underlay VM network, pod overlay, service virtual IP/DNS, and process-level TCP connections. HTTP for isolated local demo; TLS for remote exposure. Default Flannel VXLAN is encapsulation, not encryption.

Baseline has one PostgreSQL instance and one persistent RabbitMQ instance. Worker replication is not data replication. Persistent volumes protect relevant pod restarts but not disk/node/physical-host loss. The K3s server is a single control plane; local-path storage has node affinity. Do not claim high availability or multi-host fault tolerance.

Optional extension: three RabbitMQ nodes with quorum queues across VMs; failure-domain claims must match actual placement. The selected AWS deployment uses K3s on EC2 in a VPC with security groups and EBS, after scope/cost/teardown are established. Planned AWS mappings are not measured cloud results. Pod elasticity does not provision new VMs.

## Scaling policy (initial experiment parameters)

- KEDA RabbitMQ HTTP QueueLength includes ready + unacknowledged messages.
- Target 5 outstanding messages/worker; minimum 1, maximum 2.
- Simplified desired replicas: clamp(ceil(outstanding/5), 1, 2), subject to HPA tolerance/controller timing and metric errors.
- HPA downscale stabilization 60 seconds; graceful consumer drain. KEDA cooldownPeriod is not the 2-to-1 delay.
- Calibrate parameters before trials and freeze them across comparisons. Record configured and actual timing.

## Evaluation and demonstration

Required experiments: (a) fixed 1 versus fixed 2 workers on identical seeded inputs and arrival schedule, (b) broker unavailable while requests are accepted, then recovery, (c) one-shot worker crash after result commit and before ACK. Add fixed-1/fixed-2/automatic comparison under burst-idle-second-burst.

Capture completion time, unique task throughput, ready/unacknowledged/outbox depth, end-to-end latency, CPU/memory, desired/ready replicas, processing attempts/redelivery, accepted versus completed IDs, result checksums, failure/recovery timestamps, worker-seconds and CPU-seconds. Distinguish request count from task count. Repeat conditions at least three times and report variation. Keep dataset, arrival schedule, per-worker limits, monitoring, and observation interval constant. Detect producer/DB/CPU/paging bottlenecks. Do not promise linear speedup.

Use real API traffic and synthetic timesheet data. Any deliberate extra compute/sleep is bounded, configured, and disclosed. Sleep demonstrates concurrency, not CPU throughput. Failure points must be one-shot per targeted task so replacements can recover. Controlled broker downtime and spontaneous process recovery are separate conditions.

Dashboards show demand, progress, capacity, and recovery/correctness. Durable database timestamps establish completion evidence; metrics and logs complement them. Save raw measurements and configuration, not only screenshots. A small live workload and pre-recorded quantitative results fit the presentation window.

## Accepted demo redesign on December 3 2026

Implement and verify the richer demonstration locally before a fresh EC2 deployment, following [DEMO_REBUILD_PLAN.md](DEMO_REBUILD_PLAN.md). Delivery uses explicit, reproducible release commands; CI/CD and GitOps are outside this rebuild. Existing initial scaling parameters and results above describe the earlier prototype. The redesigned demonstration targets one-to-four workers, with calibrated policy settings frozen across each comparison.

The presentation establishes the application through one normal UI export and a second export alongside Grafana, then uses PowerShell/Grafana for independent publisher, broker and worker recovery scenarios and an interactive scaling session. Seed three independently authenticated users with meaningful nonempty histories and mixed separate/consolidated exports. Commands change future traffic pacing and publisher publication interval/batch size while the session continues; acknowledge requested and applied state. Keep application credentials separate from operator failure control.

The scaling session supports normal activity, operator-triggered bursts, return to normal, repetition, drain and cleanup. KEDA/HPA determines replicas from measured demand. Recovery scenarios allow observation time and bounded presenter checkpoints before restoration. Preserve the existing transaction/ACK/snapshot/idempotency boundaries, disclose any modeled processing cost, and verify all results. Complete locally testable behavior with Docker Compose, verify the release and Kubernetes configuration statically, then require real K3s/KEDA acceptance on AWS. Local Compose replica changes do not establish automatic Kubernetes scaling. The user subsequently accepted a fresh, disposable AWS deployment with newly seeded data and retirement of the old cluster; migration and a restored legacy database are not prerequisites for the replacement. Preserve already collected local evidence and record exactly which old data remains unarchived before retirement. Record the replacement resource/cost scope before spending.

## Documentation and Git requirements

Professional root, backend-shared, API, publisher, worker, and frontend READMEs; architecture/navigation documents for each; HTTP/OpenAPI docs for the API; event/configuration/lifecycle/metrics interface docs for publisher and worker. Document important invariants and failure windows in code. Keep master intent separate from living progress for context compaction/handoff. Initialize Git first, make focused commits as work progresses, and never replace incremental history with one giant commit.

## Evidence sources

User-provided PDFs: CSCI_4335_6397_Semester Project Guidelines (1).pdf; CSCI_4335_6397_Semester Project Final Submission and Presentation Instruction.pdf; Fabrice Faustin - Cloud Computing Semester Project Proposal (2).pdf. Teacher feedback supplied in conversation. PDFs are not required for agents to understand this specification.

Primary technical references: https://www.rabbitmq.com/docs/confirms ; https://www.rabbitmq.com/docs/reliability ; https://www.rabbitmq.com/docs/prometheus ; https://keda.sh/docs/2.21/scalers/rabbitmq-queue/ ; https://keda.sh/docs/2.21/reference/scaledobject-spec/ ; https://docs.k3s.io/architecture ; https://docs.k3s.io/installation/network-options/ ; https://www.postgresql.org/docs/current/transaction-iso.html . Verify chosen versions during implementation.

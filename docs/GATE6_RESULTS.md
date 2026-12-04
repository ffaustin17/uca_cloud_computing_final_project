# Gate 6 local rehearsal results

Executed December 4, 2026 (America/Chicago), using the existing Docker Desktop lab. [DEMO_REHEARSAL.md](DEMO_REHEARSAL.md) documents reproducible commands and measurement definitions. [DEMO_KUBERNETES.md](DEMO_KUBERNETES.md) records the planned deployment configuration and remaining live acceptance. Final stopped-state closure is recorded in PROGRESS.md. Local implementation boundaries are aedc4ba (timing/fixed comparisons), d650715 (static configuration) and e527b8f (controls/capture/accounting).

## Environment and method

Reused only `timesheet-gate2-20261203`, its retained application/monitoring/controller volumes and isolated loopback ports. No unrelated containers were running at the initial inventory. The host reported approximately 6.9 GiB free physical memory before startup. No AWS, VirtualBox or local Kubernetes operations occurred.

Initial UI/recovery walkthroughs used the retained Gate 5 backend image. After correcting planned-arrival bookkeeping, all accepted fixed comparisons and subsequent live-control checks used `timesheet-lab/gate6-backend:20261204`, image `sha256:63894a567a2ce10eb69da2f39f0f1ead345ee74bc4b5cad5d8cde714b4bac1f5`. Thirty-three running application source files matched the checkout by hash; the host-only acceptance harness is versioned separately. Frontend remained the verified Gate 2 image. PostgreSQL 17.7, RabbitMQ 4.2.1, Prometheus 3.2.1 and Grafana 11.6.0 remained pinned.

Workers used identical .5-core/256-MiB limits and rows-v1 service time: one-second base, .02 second per actual CSV row, eighteen-second cap, legacy controls zero. Real CSV rendering is measured separately. This experiment demonstrates concurrency with a disclosed added wait; it does not establish CPU-bound rendering speedup or cloud costs.

The frozen plan has six exports per independently authenticated Alice/Bob/Charlie account: eighteen requests, 34 tasks, fifteen separate and three consolidated requests, with monthly/quarterly/annual ranges and varied job selections. Planned combined arrivals are one second apart. Each condition ran three times in round-robin one/two/four order, keeping its assigned consumers for the same 150-second observation window. Startup/configuration inspection preceded that window. Actual owner/choice order, planned offsets, zero missed arrivals and zero observation errors were checked for every accepted trial.

## Repeated fixed-capacity evidence

All nine accepted trials passed independent fixture/row/time/checksum validation and one-result-per-task persistence checks: **306 verified files**. The business recipe and the ordered multiset of artifact checksums/row counts matched across every condition.

| Consumers | Completion trials, seconds | Mean completion | Mean tasks/second | Mean task p95 latency |
| --- | --- | --- | --- | --- |
| 1 | 79.05 / 78.33 / 79.47 | 78.95 s | 0.431 | 60.60 s |
| 2 | 46.00 / 44.62 / 44.54 | 45.06 s | 0.755 | 18.56 s |
| 4 | 31.67 / 31.26 / 31.39 | 31.44 s | 1.081 | 11.81 s |

Completion runs from first API acceptance to last unique result commit. Throughput counts tasks rather than requests/attempts. p95 uses nearest-rank per-task acceptance-to-completion latency; the table averages each trial's p95. The controller verified every downloaded artifact against the independent fixture oracle. Planned-offset deviations and actual submission lateness are retained in comparison-summary.csv; no missed-slot catch-up traffic was substituted.

The plan contains 73.98 seconds of requested modeled service time in total. The late-arriving annual consolidated export places a model-only arrival-plus-task lower bound near 30.7–30.8 seconds. The four-consumer result approaches that bound: additional consumers cannot split that individual task. This is a useful explanation for the diminishing completion-time reduction.

| Fixed consumers | Allocated worker-seconds over common window | Mean observed worker-process CPU seconds | Mean per-trial peak aggregate Docker memory |
| --- | --- | --- | --- |
| 1 | 150 | 0.987 | 62.16 MiB |
| 2 | 300 | 1.753 | 107.75 MiB |
| 4 | 600 | 2.277 | 226.53 MiB |

CPU counter deltas use original Prometheus scrape timestamps, excluding lookback samples outside the window. Each worker's retained strict sample span is approximately 147.98–147.99 of 150 seconds; edges are not extrapolated. The original range-query evaluation timestamps and counter responses remain retained, with a timestamp companion query and corrected derived analysis. CPU here includes the worker process's polling/metrics activity as well as rendering.

Docker-stat CPU/memory evaluation coverage ranges from 78.7% to 94.7%; gaps remain missing. Partial resource integrals are labelled with coverage and exclude larger gaps. These operational observations share a laptop/Docker VM with control, monitoring and static checks. Native process counters, configured allocation and Docker resource gauges describe different quantities. The data supports the disclosed local latency/concurrency comparison, with three observations per condition.

## Actual presentation and control walkthroughs

| Stage | Observed result |
| --- | --- |
| Browser happy path and Grafana | Monthly and annual exports completed through the real UI. The final annual consolidated download contained 738 independently verified rows and matched its persisted checksum. Grafana query responses and inspected screenshots showed Generating export then Export complete; zero browser page errors. |
| Publisher outage | Independent run `09082684-ab3f-44e2-8657-638c01a81b16`: eight requests, 21 verified files after actual process restoration. Durable outbox observations remained available during outage. |
| Broker outage | Independent run `6b32c0e9-4cab-4d47-908e-33f896be16cb`: eight requests, thirteen verified files; API stayed ready, native broker telemetry became unavailable, then recovered. |
| Worker failure after commit | Independent run `cae87f36-0a82-4245-9c26-9733f8e25d76`: eight requests, ten verified files with same-task commit/crash/redelivery/duplicate ACK proof. |
| Interactive normal/burst/normal/second burst | Real PowerShell controls admitted 186 requests and verified 351 files. Manual capacity observations followed 1 → 2 → 4 → 2 → 4 → 1, with backlog/drain visible in Grafana. All accepted work completed. |
| Live publisher pacing | Eleven requests, twenty verified files. Graceful pause retained a backlog, then three observed cycles each published two records with a three-second post-cycle wait; defaults restored and work drained. |
| Controller restart and resume | Eight known accepted requests remained in the same paused session after a new Docker process start and fresh restart event. Explicit resume admitted further work; seventeen total requests and 32 files verified. |
| Busy graceful scale-in | Nine requests, fifteen verified files. All three removed consumers ACKed a current task after SIGTERM and exited zero; one remaining consumer finished the rest. Docker events, task-correlated ACKs and unique persisted results are retained. |
| Final query/annotation audit | Every panel target succeeded; Kubernetes series were absent in Compose. Two-second datasource resolution verified. 227 hashed event annotations matched controller timestamps within one millisecond without duplicate event identities. |

Recovery scenarios used their independent guardian deadlines and verified cleanup before the next scenario. Actual images were inspected for UI, outage/recovery, fixed-capacity and dynamic-capacity stages. Publication markers can be dense during bursts; the Observed stages toggle lets the presenter focus on a capacity curve, then restore markers to discuss transitions. The six-minute traffic acceptance run is a coverage script; ordinary presenter commands allow shorter checkpoints or selected scenarios for the available slot.

## Static deployment and regression checks

All fourteen native/monitoring/overlay configurations rendered and passed Kubernetes v1.36.6 OpenAPI and KEDA 2.21.1 CRD schema checks with explicit source hashes. Checks cover equal workers, fixed/automatic separation, placement, persistent single-writer controller, scoped token mounts, selected allowed/denied ingress paths and resource budgets. Historical overlays remain compatible. The one-to-four candidate uses ready plus unacknowledged queue length, one-pod steps and HPA downscale stabilization; its actual controller timing remains unverified.

Four worker CPU requests total 2,000m before node/system overhead. Planned infrastructure application/monitoring/controller/migration requests total 700m CPU and 1,232 MiB; the pinned chart defaults add three KEDA components. Record these allocations and rollout/termination overhead in the later provisioning review. No live schedulability or policy-enforcement claim follows from these static checks.

Final full pytest: **94 passed** (81 unit/control/fixture and thirteen real PostgreSQL/RabbitMQ integration cases), 31.77 seconds, six existing Starlette/httpx and Pika deprecation warnings. Fixtures reset only gate6_test and exports.test. Ownership, snapshots, modes, outbox retry, duplicate persistence, commit-before-ACK recovery and uncommitted-result ACK prevention remain covered. New cases check planned-time bookkeeping under slow journaling, complete per-user recipe cycles, resource gap/boundary/reset handling and deployment credential/command failures without a cluster.

Ruff, changed-file formatting, OpenAPI freshness, Node syntax, four PowerShell scripts, two Bash scripts and the infrastructure Python script pass. Bash syntax checks ran in a network-disabled read-only container; deployment command tests used a fake subprocess transport. No application dependency/schema change or frontend source change.

## Retained failures and corrections

- The first comparison completed all files but rejected its own planned-offset metadata: journal application shifted the first reported plan by approximately 142 ms. Pair wall/monotonic clocks before the journal write; preserve actual submission lateness separately. The failed trial is excluded from the nine accepted comparisons.
- The initial UI export/checksum succeeded while its processing screenshot caught an earlier Grafana frame. Capture now awaits the actual expected-stage datasource response and foreground canvas paint. The repeated UI check showed both intended stages.
- A publisher acceptance limit of twelve was reached before Pause completed, triggering the controller's intended safe drain. A higher bounded limit gives the pacing checkpoint room; the repeated pacing check passed. The original Failed run reports successful cleanup and retains accepted work.
- The first restart checkpoint incorrectly expected a new controller ID. That identity belongs to the persistent journal. The repeated test uses a changed Docker start timestamp plus a new session-specific restart event, and verifies preserved identity/request IDs before explicit resume.
- Resource review separated query evaluation times from original scrape times, adding strict counter-window accounting and boundary/reset tests. Retrospective timestamp queries supplement the retained counters; workload timings and raw original responses were preserved.
- Static OpenAPI reading initially encountered Windows encoding defaults; explicit UTF-8/byte JSON loading resolved it. View transitions can reject an in-flight observation for the previous view; the next fresh observation recovers without accepting stale scope data.

Raw failed attempts, accepted IDs, logs, controller/DB observations, screenshots, checks and source-linked hashes remain ignored under artifacts/gate6-20261204/. Private environment/configuration/fixture credentials, passwords, tokens and raw worker log followers are excluded from the public evidence inventory. No public push.

Before shutdown: three users, ten jobs, 2,268 entries and 1,155 saved results with valid checksums. There were zero unfinished/unpublished tasks or armed crash flags, an empty application queue, publisher defaults and one model-none worker with legacy controls zero. The owned lab and observer were stopped with all data/monitoring/controller volumes retained; the pre-existing Docker engine remained running.

Gate 7 is next: package a source-matched release and verify clean Compose installation/update. Archive/cost review precedes fresh provisioning. Real one-to-four KEDA, cross-node paths/storage, private remote operator delivery, watchdogs and Kubernetes-specific dashboard panels remain later AWS acceptance work; instructor environment acceptance and representative evaluation/report work remain open.

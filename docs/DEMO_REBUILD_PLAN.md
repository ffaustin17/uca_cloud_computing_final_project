# Local verification and fresh deployment plan

Accepted direction: December 3, 2026. Build and verify the redesigned demonstration from this repository, package a reproducible release, then provision a fresh EC2 lab. Deployment uses explicit operator commands and checksummed release artifacts. CI/CD, Flux and a remote Git repository are outside this rebuild.

Local means Docker Compose on this laptop. The user excluded further VirtualBox/local Kubernetes setup because earlier VM attempts were unreliable and time-consuming. Verify locally testable application behavior before deployment; verify actual Kubernetes/KEDA behavior on AWS in Gates 9-10.

The presentation sequence is a normal browser export, a second export alongside Grafana, independent recovery scenarios, and interactive scaling controlled from PowerShell. Grafana becomes the main visual after the two browser examples.

## Gate tracking

Complete gates in order. A gate passes when its acceptance evidence is recorded in [PROGRESS.md](PROGRESS.md), with the relevant commit, commands, environment, artifact locations and remaining limitations. A failed check leaves the gate open; preserve its output and fix the cause before proceeding.

| Gate | Outcome | Status |
| --- | --- | --- |
| 0 | Record the accepted scope and gate criteria | Complete: planning only |
| 1 | Establish the local baseline and environment | Complete: see GATE1_BASELINE.md |
| 2 | Seed meaningful users and calibrate task sizes | Complete: see GATE2_RESULTS.md |
| 3 | Implement live traffic and publisher controls | Complete: see GATE3_RESULTS.md |
| 4 | Separate and verify recovery scenarios | Complete: see GATE4_RESULTS.md |
| 5 | Make Grafana explain each stage | Complete: see GATE5_RESULTS.md |
| 6 | Rehearse locally with Compose and validate Kubernetes configuration | Complete: see GATE6_RESULTS.md |
| 7 | Build and verify the deployment release | Next |
| 8 | Archive the old lab and review replacement scope | Pending |
| 9 | Provision and deploy the fresh EC2 lab | Pending |
| 10 | Verify cloud behavior and retire the old lab | Pending |

The agent performs repository work and local verification autonomously within the working agreement. Presenter feedback concerns the usability of the demonstration. Cloud spending and destructive retirement are reviewed against concrete resource and archive records at Gate 8. Existing cloud nodes can remain stopped through Gate 7.

## Gate 0 Record the accepted scope

The redesigned demo preserves PostgreSQL snapshots and transactional outbox, RabbitMQ, publisher confirms, manual ACK after persistence, duplicate-safe results, user isolation and separate API/publisher/worker processes. One backend package/image continues to serve those application roles.

The new demonstration requires:

- Alice, Bob and Charlie using their own application credentials and nonempty timesheet data.
- Independent request schedules with mixed separate and consolidated exports.
- Runtime changes to submission pacing and publisher interval/batch size.
- Distinct publisher, broker and worker recovery commands with observation periods.
- A persistent scaling session: normal activity, an operator-triggered burst, return to normal, optional second burst, then drain and cleanup.
- One to four worker pods, with the same per-worker resources across comparisons.
- Current-run metrics, scenario annotations, saved settings and correctness evidence.

The existing one-to-two-worker deployment and recorded forty-task tests remain historical evidence. New commands and behaviors described here are planned until their implementation gates pass.

**Exit evidence:** this plan, synchronized specification/navigation and a progress checkpoint. No application or cloud behavior is changed at this gate.

## Gate 1 Establish the local baseline

Completed December 3, 2026. See [GATE1_BASELINE.md](GATE1_BASELINE.md) for execution evidence and [DEMO_CONTROL_CONTRACT.md](DEMO_CONTROL_CONTRACT.md) for the planned runtime interface. The subsequently rejected local VM resource proposal is withdrawn.

Read the affected component contracts and inventory local Docker, Python/uv, Node, available RAM/disk and active containers. Select isolated test ports, volumes, databases and queues. Preserve existing environments, secrets and unrelated workloads. The historical Gate 1 VM inventory was read-only and does not authorize future VM operations.

Run the current source checks, frontend build/browser checks and real PostgreSQL/RabbitMQ integration checks using the documented dedicated test database. Establish a normal export through the existing application before changing the workload machinery. Record actual failures rather than attributing new failures to the redesign later.

Define the small controller contract before implementation: session lifecycle, configuration revision, requested/applied state, authentication, transport, interruption handling and ownership of operator actions. Choose and document a private control channel that works in Compose and K3s; application JWTs retain application-only permissions.

**Exit evidence:** baseline check results on isolated Compose services, environment inventory and the controller contract. A local Kubernetes installation is not required.

## Gate 2 Seed users and calibrate task sizes

Completed December 3, 2026. [GATE2_RESULTS.md](GATE2_RESULTS.md) records full dataset/API verification, measured rendering and observed two-consumer size/concurrency behavior. [DEMO_DATA.md](DEMO_DATA.md) documents the reproducible commands.

Create repeatable, isolated fixtures for three users with different job counts, dates, notes and work patterns. Use plausible working hours across approximately 18-24 months. Seed outside timed demonstrations; repeat preparation safely without replacing other users' data.

Exercise monthly, quarterly and longer reports. Use a starting five-to-one separate/consolidated request mix, with staggered user schedules and varied job selections. Record requests and processing tasks separately: separate mode creates one task per selected job; consolidated mode creates one task for the entire selection.

Measure actual rendering first. If additional processing duration is needed for visibility, implement a bounded, operator-configured model based on actual snapshot rows. Record the model and distinguish its added duration from actual CSV generation. A consolidated task's modeled cost must reflect all included rows. Preserve the current pure renderer and all saved-result invariants.

Verify expected row counts, time totals, ownership, snapshot immutability, output modes and checksums. Derive expected fixture results independently of calling the renderer under test. Check that larger consolidated exports occupy one worker longer while other consumers can process independent tasks.

**Exit evidence:** fixture seed/version, data summary, expected outputs, processing calibration and passing semantic checks on real services. Keep the model configurable and frozen within each comparison.

## Gate 3 Implement live controls

Completed December 3, 2026. [GATE3_RESULTS.md](GATE3_RESULTS.md) records the real-service live control, restart, expiry and bounded-drain checks; [DEMO_CONTROLS.md](DEMO_CONTROLS.md) documents commands.

Introduce one remote demo process with three independently authenticated bot clients. Each follows a scheduled arrival stream; accepted exports are tracked separately from future submissions. Record planned and actual submission times, enforce bounded traffic and expose missed submissions or admission failures. Seeded schedules support replay.

Provide start, status, set normal/busy/burst, pause submissions, drain and stop operations. Start returns the PowerShell prompt while the session continues remotely. A change acknowledges its revision and reports when the running actor applies it. Keep credentials outside source and command output. Only one modifying session can own the lab at a time.

Expose publisher interval and maximum eligible records per cycle. Retain one-row transactions with SKIP LOCKED, persisted retry eligibility, broker confirms and commit after confirmation. Wait outside transactions. Settings apply at safe cycle boundaries, including documented behavior when an interval changes during a wait. Metrics update independently of publication pacing. A graceful pause finishes an in-flight publication; an outage action stops the process through the operator plane.

Document disconnection and controller-restart behavior. Bound orphaned traffic and fault duration; recover the saved session state and provide a safe reset. A tunnel disconnect must not silently change the offered workload. Keep publisher pacing fixed during the primary scaling comparison.

**Exit evidence:** live changes alter real request/publication behavior without rebuilding images or restarting the whole session; requested/applied revisions agree; duplicate starts are rejected; stop/drain, interruption and restart checks preserve accepted work.

## Gate 4 Verify independent recovery scenarios

Completed December 3, 2026. [GATE4_RESULTS.md](GATE4_RESULTS.md) records the independent real-service faults, interrupted-client survival, explicit restoration/replay and retained failures/fixes. [DEMO_RECOVERY.md](DEMO_RECOVERY.md) documents presenter commands and watchdog limits.

Give each scenario its own command, account scope, event timeline, evidence directory and cleanup:

- Publisher outage: keep the broker healthy, accept exports while publication is stopped, observe outbox count/age, restore publication and verify drain.
- Broker outage: keep requests arriving for a calibrated observation period, verify committed outbox records and API readiness, restore RabbitMQ and verify all results.
- Worker crash after commit/before ACK: target a one-shot failure during a nontrivial workload, observe restart and redelivery, and verify one saved result and unchanged output.

Each scenario has healthy, failure, observation, recovery and verification stages. Allow a presenter checkpoint before restoration, with a maximum outage duration and cleanup independent of a waiting prompt. Restore the known baseline on completion or interruption. Keep recovery capacity fixed initially to isolate the failure being explained.

Retain real PostgreSQL/RabbitMQ tests for ownership, snapshots, modes, failed publication/retry, duplicate and concurrent delivery, worker failure after commit and uncommitted-result ACK prevention. Re-run relevant checks after changes to these mechanisms.

**Exit evidence:** each scenario passes independently with enough observation time to narrate, correct output verification and successful restoration. Deliberate outages do not leave unexplained pending work or secret-bearing logs in exported evidence.

## Gate 5 Make the dashboard explain the demonstration

Completed December 3, 2026. [GATE5_RESULTS.md](GATE5_RESULTS.md) records actual UI/recovery screenshots, scoped/freshness checks and annotation/query verification; [DEMO_MONITORING.md](DEMO_MONITORING.md) documents controls and query semantics.

Provide current-run views of request/task admission, outbox count and oldest age, ready/unacknowledged messages, unique completions, latency, worker desired/Ready/busy counts, CPU/memory and recovery evidence. Keep UUIDs in logs/evidence; use bounded metric labels. Label units and modeled processing explicitly. Missing telemetry remains unavailable.

Add annotations for traffic changes, publication cycles and actual fault/recovery transitions. Align independent metric refresh with observation needs. Historical totals remain available, while run summaries make current activity easy to assess despite earlier exports.

Walk through one UI export with Grafana visible and confirm the audience can follow its admission, waiting/processing and completion. Independently walk through each recovery scenario. Review the UI and dashboard together before finalizing timing.

**Exit evidence:** inspected dashboard screenshots, matched annotations/event timestamps, verified application-metric query meanings and visible stage transitions in Compose. Kubernetes-specific panels remain explicitly unavailable until AWS verification; do not populate them with fabricated local series. Record sample coverage and any brief events represented by durable counters or logs.

## Gate 6 Rehearse with Compose and validate Kubernetes configuration

Completed December 4, 2026. [GATE6_RESULTS.md](GATE6_RESULTS.md) records nine equal-window fixed comparisons, real UI/recovery/control/interruption/scale-in checks, pinned schema verification and stopped retention. [DEMO_REHEARSAL.md](DEMO_REHEARSAL.md) documents commands.

Use an isolated Docker Compose project for the complete locally testable application flow. Reuse the application images and configuration contracts planned for cloud. No VirtualBox VM or other local Kubernetes installation is part of this gate.

Verify interactive traffic, publisher pacing, recovery, result correctness, dashboard annotations, interruption handling and cleanup. Exercise fixed one/two/four Compose worker counts and graceful drain. Local operator-driven replica changes are manual container allocation, with their origin labelled in evidence. Use measured task durations/arrivals to prepare the proposed KEDA policy; actual autoscaler timing and behavior remain AWS acceptance checks.

Rehearse UI happy path, UI with Grafana, separate recovery scenarios and interactive normal/burst/normal demand. Test a second burst, drain and an interrupted session. Verify that the producer changes demand without directly setting worker replicas in automatic mode. Leave the automatic capacity demonstration explicitly pending until AWS.

Replay the same recorded workload for fixed one/two/four capacity and repeat the local conditions at least three times, retaining failures and actual configuration. Compare latency, drain time, correctness and resource use over equal windows. Render and validate all Kubernetes overlays, resource budgets, node placement, NetworkPolicies and KEDA/HPA configuration against pinned schemas/CRDs where available. Syntax-check bootstrap/deployment scripts and test command construction/failure handling. Static checks do not establish cross-node networking, pod scheduling, PVC behavior or KEDA scaling.

**Exit evidence:** passing Compose rehearsals and fixed-worker comparisons, validated deployment artifacts, presenter review of local pacing and a clean baseline. Record the remaining AWS-only verification matrix explicitly. Real one-to-four KEDA/HPA, Kubernetes-specific dashboard panels, pod readiness/scheduling and node networking/storage must pass Gates 9-10. Local timings do not become AWS measurements.

## Gate 7 Package the release

Commit the reviewed implementation in small boundaries. Build versioned linux/amd64 images and a tracked source archive from a specific commit. Save image identities, archive checksums, manifest/configuration versions, dependency/tool pins and a release inventory. Exclude credentials and generated environments.

Provide explicit package/deploy/verify operations separate from demo controls. Rehearse clean installation and update in isolated Compose projects; verify image loading, secret creation/preservation, migration ordering, data retention and deployed-version reporting. Statically validate Kubernetes installation/rollout commands and manifests; actual execution belongs to Gate 9. Define failure recovery and the limits of rollback when migrations change a schema.

Run checks appropriate to the final changes, including OpenAPI freshness when affected. Synchronize component contracts, architecture, operator commands and runbooks. Freeze the exact release intended for cloud and retain a local recorded demonstration/evidence fallback.

**Exit evidence:** a checksummed release with passing Compose installation/update checks, correct identity reporting and validated cloud deployment artifacts. Actual Kubernetes rollout remains Gate 9 evidence.

## Gate 8 Review replacement scope

Local preparation completed December 4; [GATE8_REVIEW.md](GATE8_REVIEW.md) records
archive checks, tested snapshot/restore tools and replacement capacity review.
AWS access was restored December 6. The user accepted fresh seeded data and
retirement of the old cluster without a required migration/legacy restore.

Preserve the already collected local archives. Record that December 3 raw remote
evidence and the actual old database remain unarchived; pasted summaries are not
raw evidence. Additional archival is available if requested, without blocking
the accepted fresh deployment. Starting old nodes briefly for archival would
remain a separate, recorded cloud operation within the agreed allowance.

Inventory exact old instance/volume/stack identities. Use newly generated bot
fixtures in the replacement. Record the intended retirement order and handling
of retained resources. The old template deletes root volumes on explicit
instance termination; no old user data is promised to survive that operation.

Review a concrete replacement plan in us-east-2: infrastructure about two vCPU/eight GiB; compute about four vCPU/at least eight GiB, with exact types selected from current compatibility, plan eligibility and pricing. Include disks, running hours, temporary overlap, retained storage, shutdown guards and cleanup dates. Account for the original USD 20 credit allowance and usage already incurred; a larger replacement configuration is not covered by an assumed new allowance.

**Exit evidence:** preserved local evidence, explicit legacy-data disposition,
exact resource scope, reviewed cost/credit bounds, retirement plan and authorization
for the specified cloud actions. Prepare everything reviewable before requesting
any required spending or destructive-action approval.

## Gate 9 Provision and deploy from scratch

Create the reviewed fresh lab through versioned infrastructure/bootstrap configuration. Verify host identities, private networking, storage placement, node readiness and shutdown guards. Deploy the Gate 7 release using the explicit deployment operation. Generate independent secrets privately and preserve the operator/application boundary.

Verify source/image versions, migrations, persistent volumes, permitted/denied network paths, monitoring targets, normal exports and all readiness conditions. Seed the new demonstration accounts. Record any environment-specific change; rebuild and reverify changed release artifacts rather than making untracked fixes on the VM.

**Exit evidence:** the intended release running on the fresh nodes with healthy services, correct data, verified access and recorded resource/version identities.

## Gate 10 Verify cloud behavior and retire the old lab

Run the complete presentation flow and independent recovery checks on the fresh EC2 cluster. Prove genuine KEDA/HPA one-to-four scaling, desired versus Ready capacity, safe scale-in and the Kubernetes-specific dashboard panels. Calibrate and then freeze the policy using actual controller timing, task durations and measured demand. The runner changes traffic; KEDA determines replicas. Repeat fixed/automatic comparisons at least three times with identical inputs/schedules and report actual cloud timing separately from local measurements.

Export and checksum cloud evidence. Verify interruption/reset, zero unfinished work, zero pending outbox records and baseline restoration. Stop fresh instances when unused. After new-lab acceptance, retire only the recorded old resources under the Gate 8 decision and verify deletion/retention inventory. Exported evidence and backups remain available locally.

**Exit evidence:** passing cloud acceptance and repeated results, an updated runbook and architecture, preserved evidence, verified old-resource retirement, explicit current instance states and next cleanup dates.

## Next execution step

Gate 7 is complete: frozen gate7-r4 release, fresh Compose installation/update,
failure recovery, preservation, backup restore, static Kubernetes checks and
verified shutdown are recorded in [GATE7_RESULTS.md](GATE7_RESULTS.md).
Gate 8 local preparation is recorded in [GATE8_REVIEW.md](GATE8_REVIEW.md).
Authenticated AWS access and read-only inventory succeeded December 6. Three
m7i-flex.large nodes are proposed; the user accepted 20 running hours per node
and seven days of disks for estimation. Official pricing succeeded with one
explicitly unpriced KMS line. The user approved a USD 25 replacement allowance.
The separately validated three-node template and next change-set command are in
[AWS_REBUILD.md](AWS_REBUILD.md). Review the change set and its service findings
before launch; no replacement creation or old-node termination has occurred.
Preserve Gate 6/7 evidence. Actual Kubernetes rollout/KEDA acceptance remains
Gate 9/10 work under the agreed cloud scope.

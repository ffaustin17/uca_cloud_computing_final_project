# Gate 4 independent recovery verification

Executed locally December 3, 2026 (America/Chicago). [DEMO_RECOVERY.md](DEMO_RECOVERY.md) describes the operator commands and limits. Backend ownership/targeted fault boundary: commit 29e35b0. Guardian/client boundary: a116c54. Closure is a separate local documentation commit.

## Environment

Reused only the owned `timesheet-gate2-20261203` Compose lab, retaining its fixture/database/broker/controller volumes and isolated loopback ports. A new `timesheet-lab/gate4-backend:20261203` image preserves previous gate image tags. Operator access uses the local Docker Desktop socket and scoped container labels/IDs. The application/controller has no Docker socket or cluster authority.

The three fixture histories still contain ten jobs/2,268 entries. Publisher recovery uses Alice; broker recovery uses Bob; worker recovery uses Charlie. Default scenarios offer eight real authenticated requests over time with the five-to-one export recipe. One worker stays allocated throughout processing, with its existing 0.5 CPU/256 MiB limit. rows-v1 is fixed at base 1 second, 0.02 seconds/output row and cap 18 seconds, with legacy controls zero. These waits follow actual CSV rendering and are disclosed simulated service time; no CPU-throughput/cloud/autoscaling claim is made.

## Acceptance evidence

| Scenario / run | Observed outcome |
| --- | --- |
| Publisher: c5826055-fb64-43f2-8d75-fa12b4a1be20 | Eight requests accepted while the publisher process was stopped; API/broker remained available, outbox grew; 21 results verified after timed restoration |
| Broker: 36c4ff42-0524-4bad-bfca-a8b35768a0e5 | Actual starting client process forcibly terminated during preparation; detached guardian stopped/restored RabbitMQ on its own, accepted eight requests during the outage and verified all 13 results |
| Worker: e0e48370-9367-46a3-bc28-5cd0f38ec1b1 | 284-row annual consolidated target committed, crashed before ACK, was redelivered and received a duplicate-safe ACK; eight requests/ten results verified; presenter Restore acted before its 90-second deadline |
| Cleanup-only replay: 19635400-2e63-405b-8f9a-c17b712beaa9 | Actual guardian process deliberately terminated during a bounded two-request publisher outage; explicit Recover used saved IDs/ownership, restored the original service and verified three results |
| Overlap: 1b468c97-113b-41ac-a4f9-41e016ae9ce7 | Second guardian rejected without changing the broker scenario or claiming its work |

Every successful run recorded Completed, passed true and cleanup_verified true, with independent fixture-field/time/checksum verification, one result per task, cleared target flags, zero unfinished/unpublished work, an empty application queue and one consumer. The guardian releases controller ownership only after this baseline is observed. The worker proof requires the **same task's** result commit → crash → redelivered receipt → duplicate ACK sent, plus an observed restart-count increase and one nonempty target artifact. Generic restart logs are insufficient.

Start/Status/Restore/Recover were exercised through the real operator modules/PowerShell wrapper. Start returns while the detached guardian continues. Automatic timer restoration, explicit presenter restoration and cleanup-only replay are separately identified in evidence. The actual-client interruption record includes its Python process PID as well as the Windows virtual-environment launcher PID. Ending that client does not end the guardian.

Raw state/timelines, selected container identities/model configuration, scoped DB observations, controller evidence and filtered task-specific worker events remain ignored under `artifacts/gate4-20261203/runs/`. Root evidence includes `interrupted-client.json`, `guardian-recovery-check.json`, `pytest-final.txt` and the final lab snapshots. Private environment/token/fixture/configuration files are kept separate and excluded from public evidence inventories. Earlier passing/failed/recovered runs are retained alongside the final acceptance runs.

## Checks and resolved failures

Final full suite: **73 passed** (61 unit/control/fixture and twelve real PostgreSQL/RabbitMQ integration cases), 16.08 seconds. Six warnings are the existing Starlette/httpx deprecation and five Pika BlockingConnection call-site warnings. Test fixtures use only `gate4_test` and `exports.test`; the seeded application database is not reset. After splitting backend ownership and host guardian tests into reviewable files, all seventeen recovery cases passed again.

New cases cover exclusive recovery ownership and restart retention, safe release, project/service-scoped Docker targets, task-specific ordered crash proof, bounded schedules/configuration, OS lock contention, transient Windows read/write sharing, preservation after persistent write failure, refused faults without a durable arm, fallback restoration after cleanup journal failure, released-run protection and the drain/completion race. Two new real-service cases validate request/user-scoped arming and that a failed result commit produces retry with no partial result; the unacknowledged real broker message is then redelivered and successfully completed. Existing ownership/snapshot/output-mode/outbox/duplicate/commit-before-ACK tests still pass.

Resolved failures remain part of the evidence:

- Windows status readers briefly blocked atomic replacement, and a status read could itself encounter a sharing conflict. Bounded read/write retries now handle those transient conflicts. Persistent failures retain the prior journal.
- An overly broad OS-error handler initially mislabeled a later journal failure as ownership rejection and overwrote that run's baseline. It now handles only failed lock acquisition. For the affected run 9284d77f-0f9b-42a9-9412-59a43777d798, the original publisher was explicitly restored and the journal repaired using the earlier recorded baseline after revalidating every exact project/service container ID. Cleanup replay verified its one accepted result; the scenario remains Failed. The original failed journal is retained. The earlier broker preparation failure af2944e0-516c-4733-ad0c-52b078cbd27f admitted no work and restored cleanly.
- An already-drained worker session could complete between the guardian reading status and requesting drain. Drain now precedes clearing the fault barrier and treats completion of the same owned session idempotently. The earlier worker run retained its cleanup failure and was completed through explicit Recover; the final worker acceptance passed through early presenter restoration.
- Windows virtual-environment launchers have distinct PIDs from their actual Python clients. Interruption tests now target the recorded actual process. A later worker starting-client read failed before read retry was added; its detached guardian continued, was rejoined through Restore and passed all ten checks.

There is no unresolved application/scenario failure in the final acceptance set. Historical failed runs are not relabeled as successful initial trials. Source Ruff/format, application OpenAPI freshness, Compose configuration, PowerShell parsing and documentation checks are recorded with the closure. No frontend source changed, so its build/browser baseline was not repeated. No dependency/schema migration, VirtualBox, local Kubernetes, AWS or public-push action occurred.

## Limits and next gate

The guardian survives termination of its short-lived client. Host/Docker failure or forcibly terminating the guardian itself still requires explicit cleanup-only replay after access returns, as verified above. A deleted/replaced original container is rejected rather than silently recreated. Uncertain export acceptance remains a blocker requiring investigation; cleanup never purges accepted work or deletes results.

Publisher-outage SQL observations remain available in run evidence while that publisher's scrape endpoint is absent. Grafana needs the current-run panels/annotation/observation integration in **Gate 5**. The historical EC2 helper is unchanged. Actual remote watchdog delivery, Kubernetes behavior, one-to-four KEDA scaling and cloud capacity remain later gated work.

## Final baseline and cleanup

Final recorded image identity: `sha256:40fc003404ca0a74457cca6fa0f1decf1872110d8b4085eb54880f8385fa5d5a`. The final publisher run used this image; preceding task-specific worker/client-interruption evidence used the same backend protocol and disclosed work model. Host guardian fixes were exercised from the checked-in package.

Before shutdown: three fixture users, ten jobs, 2,268 entries and **212 saved results**, all persisted SHA-256 checksums valid. Zero unfinished tasks, zero unpublished outbox records and zero armed crash flags. Controller session Completed, no recovery owner/fault active, publisher startup defaults, one idle consumer and zero ready/unacknowledged application messages. Restored WORK_MODEL=none/legacy controls zero through an ignored baseline environment and checked the actual worker settings. Original row-model demonstration settings remain in the separate private Gate 4 environment for future rehearsal.

The first final-check script omitted the armed-task count from its report and raised KeyError after confirming the other counts; retained its report, corrected the read-only script and reran successfully with armed_tasks zero. This was an evidence-script error, with no database mutation.

Stopped only the owned Compose project, retaining database/broker/controller volumes and all run evidence. Final docker ps was empty; the already-running engine was left as found. The sanitized evidence hash inventory is in ignored public-evidence-manifest.json, tied to a116c54/29e35b0 and excluding private configuration/environment/token/fixture files. No current failing acceptance check or source change remains. Gate 5 is next: turn these stages into current-run Grafana views and observed annotations, including an observation source for publisher downtime.

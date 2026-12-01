# Verified live-demo rehearsals — December 1, 2026

Twelve sequential EC2/K3s rehearsals passed between **02:21 and 02:37 Central**: three recovery, three fixed-one, three fixed-two and three automatic allocation runs. Every passing run also verified successful restoration to one ready worker, no synthetic delay and no lab ScaledObject/HPA. These results support the [live presentation guide](LIVE_DEMO.md); they do not guarantee venue networking or future AWS availability.

## Equal-workload comparison

All nine allocation runs used the same four empty jobs, ten separate-mode requests, **40 unique tasks** and **two-second synthetic delay per task**. Every downloaded artifact's SHA-256 matched its recorded checksum. This tests latency/concurrency and controller behavior, **not CPU-bound document generation, production throughput, cost savings or node-loss availability**.

| Condition | Runs | Mean completion | Observed completion range | Mean throughput | Largest sampled ready queue |
| --- | --- | --- | --- | --- | --- |
| Fixed one worker | 3 | 88.87 s | 88.75–89.04 s | 0.450 tasks/s | 39 messages |
| Fixed two workers | 3 | 44.77 s | 44.67–44.88 s | 0.894 tasks/s | 36 messages |
| Automatic one–two workers | 3 | 53.11 s | 52.87–53.42 s | 0.753 tasks/s | 39 messages |

Completion is the latest accepted task's database completion timestamp minus the infrastructure-side workload start immediately before the first request. Throughput is forty divided by that completion interval. Both nodes reported NTP synchronized before measurement. Admission is sequential; the interval includes admission, publication, queuing and completion, but excludes initial worker rollout and final cleanup. Queue values are maxima of observed Prometheus ready-message samples, not guaranteed peaks; samples also retain unacknowledged messages, outbox and replica state. No concurrent browser-generated exports ran during these comparisons.

Automatic runs all observed **1 -> 2 -> 1 Ready workers**, with queue target five outstanding messages per worker, minimum one, maximum two and 60-second downscale stabilization. Their full helper durations were **110.60–112.93 seconds**, including setup, artifact verification, scale-in and baseline restoration. The work itself finished sooner as shown above. All workers ran on the same existing compute EC2 node; the VM count did not change.

## Individual allocation runs

| Repetition | Condition | Completion seconds | Evidence directory under `ec2-evidence/rehearsals/` |
| --- | --- | --- | --- |
| 1 | Fixed one | 88.749168 | `scaling-20261201-082223-5bd0c94e` |
| 1 | Fixed two | 44.880418 | `scaling-20261201-082409-47aecc4a` |
| 1 | Automatic | 53.422598 | `scaling-20261201-082503-f7c8f962` |
| 2 | Fixed two | 44.744105 | `scaling-20261201-082731-dde4835a` |
| 2 | Fixed one | 89.036682 | `scaling-20261201-082824-29fbb8e9` |
| 2 | Automatic | 52.871394 | `scaling-20261201-083000-c3e86c14` |
| 3 | Fixed one | 88.833417 | `scaling-20261201-083228-a574e645` |
| 3 | Fixed two | 44.672069 | `scaling-20261201-083404-36077072` |
| 3 | Automatic | 53.047572 | `scaling-20261201-083457-f53c547f` |

Three repetitions are a small controlled demonstration, without a statistical/general-purpose performance claim. Quantitative CPU/resource-efficiency and larger CSV workloads remain separate evaluation work.

## Recovery, repetition and presentation path

All three recovery runs verified a real worker exit after result commit/before ACK, restart/redelivery, exactly one persisted result and correct CSV bytes. Each then stopped RabbitMQ, accepted three exports through the still-ready API, observed three durable outbox intents, restored RabbitMQ and verified all three results. Full durations: **32.25 s, 30.80 s, 31.93 s**. Evidence directories are `recovery-20261201-082136-ba6a92d9`, `recovery-20261201-082658-be7d88b6`, and `recovery-20261201-083154-a10752f0`.

Additional checks passed:

- Cold restart preserved the previous 84 results and both PVCs, with two Ready nodes and healthy services.
- An overlapping Reset was rejected by the operator lock without changing the running recovery scenario.
- Deliberately terminating a fixed-one helper after forty tasks were accepted preserved a failed-run summary, reported successful cleanup and drained all accepted work. A subsequent Reset and Status passed. This interruption is separate from the twelve passing rehearsals; its evidence is `interruptions/scaling-20261201-083732-3213ecfd/`.
- Actual headless Edge browser workflows passed against the EC2 tunnel in UTC and America/Chicago: signup, three jobs, eight-hour entry, selected separate/empty/consolidated exports and download; desktop/mobile screenshots retained. The Conway run took 17.1 seconds and saved a CSV with 09:00–17:00 `-06:00`, duration 28,800 seconds.
- Browser/API readiness, Grafana health/authenticated provisioned dashboard, and Prometheus responded successfully; eight targets were up with two workers. Browser Serve was closed/reopened successfully and its final graceful close exited zero.
- Final pre-stop Status: **502 retained results, zero unfinished tasks, zero pending outbox intents**, fixed-one and all readiness checks true. The live application images and secrets were preserved.

## Evidence and limits

The downloaded archive is `artifacts/demo/evidence-20261201-023829.tar.gz`, containing raw EC2 evidence, per-run summaries and queue/replica samples. Local SHA-256 matched the remote archive:

```text
818ce33e3f57208b2b9a5caba83be06b981b8949ca0f2b3dc2083ff1e632b7fd
```

Browser backup files are `artifacts/browser/demo-timesheet.csv`, `timesheets-desktop.png` and `timesheets-mobile.png`. Raw archives and generated artifacts remain ignored by Git; no application credentials or private SSH keys were added to source control. Do not project secret retrieval or unredacted KEDA error logs. PostgreSQL/broker storage is persistent on one infrastructure node; it is not replicated storage or an off-node data backup. EC2 acceptance as the primary course evaluation environment remains unconfirmed.

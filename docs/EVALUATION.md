# Evaluation protocol

## Questions and hypotheses

1. Do two equal-size consumer pods complete an identical burst faster and reduce queue accumulation compared with one? Measure; do not assume 2x speedup.
2. Do accepted tasks survive a broker outage and a worker crash after commit/before ACK with one correct result each?
3. Does queue-driven 1-2 scaling trade completion time against allocated worker-seconds compared with fixed 1 and fixed 2?

## Record the environment

Save commit/image digests, Ubuntu/K3s/KEDA/tool versions, VM allocations, host RAM/paging, pod placement, per-worker CPU/memory limits, database/broker storage, time synchronization, snapshot size, synthetic settings, scrape intervals, queue policy/prefetch and producer schedule. VirtualBox nodes share a physical host; EC2 physical placement is not established. Record actual Region/AZ/type, Flex performance limits and the relevant failure domains for cloud trials.

Warm images and workers before fixed tests. Use the same account/input snapshot content and selection, output mode, input rows, request count and offered arrival schedule across conditions. Retain run IDs and raw files. Avoid overlapping runs; global broker metrics include other workloads. Verify the producer is not the bottleneck using recorded admission timing.

## Trials

| Condition | Action | Required evidence |
| --- | --- | --- |
| Fixed 1 | Disable autoscaler; 1 ready consumer | Completion/throughput, queue-depth series, per-task latency, correctness |
| Fixed 2 | Same workload; 2 ready consumers, same per-pod limits | Same, plus speedup T1/T2 and explanation of bottlenecks |
| Broker outage | Hold broker down for a recorded interval; accept requests; restore | Accepted IDs, outbox growth/age, confirmed publication, resume/drain times, zero missing valid results |
| Worker failure | Pause consumers; accept/arm one task; restore; worker exits 86 after commit before ACK | Exit/restart, redelivery/duplicate evidence, unchanged checksum, one result |
| Automatic | KEDA 1-2, target 5 ready+unacked, downscale window 60s | Demand/replica/resource timelines and completion; compare fixed modes |

Repeat conditions at least three times. Rotate/randomize order after calibration to reduce host/caching bias. For elastic allocation use burst -> idle -> second burst over the same fixed observation horizon. Current CLI supports a single burst and observation tail; schedule the second burst explicitly at a fixed offset or extend the driver before claiming that experiment automated. Do not conflate worker pod scaling with VM provisioning.

Calibrate a bounded dataset or disclosed compute loop to make jobs observable. If using WORK_DELAY_SECONDS, label the result a latency/concurrency experiment; it is not evidence of CPU scaling. Keep synthetic controls unchanged across comparisons. Start with short live demo runs and larger repeated offline trials.

## Measurements

- Completion time: workload start to final unique result commit; synchronize client/API/worker clocks. Also retain observed terminal time to expose sampling delay.
- Throughput: unique completed tasks / completion seconds. Requests and tasks differ when separate mode selects multiple jobs.
- Latency: per-task committed completion minus its parent request acceptance; report median/p95 and variation.
- Queue: ready/unacknowledged histories, peak backlog and drain time. Include outbox during broker outage; RabbitMQ depth alone hides unpublished accepted work.
- Recovery: injection, actual stop/detection, restore request, broker ready, first resumed completion, full backlog drain. Controlled downtime and automatic process restart are distinct conditions.
- Correctness: accepted vs terminal IDs; each completed download matches rendering of its immutable snapshot and stored SHA-256; one result primary key per task.
- Resource use: CPU-seconds from covered CPU-core samples, worker-seconds from desired/ready replica time series over the same window; report memory peaks and coverage. Pod seconds are an allocation proxy, not a dollar price. Differentiate desired from actually ready capacity.

Queue CLI samples are run-scoped for DB counts, global for broker depth. Prometheus counters reset on process restart; use rate/increase with that behavior understood. A worker crashing after commit can lose its final in-memory metric update, so SQL results remain authoritative. Preserve failed/timeout trials and explain exclusions rather than quietly deleting inconvenient results.

## Presentation plan (10-15 minutes)

Explain problem and one architecture diagram (~3 min); show measured 1-vs-2/resource comparison (~2 min); demonstrate a small normal export and worker crash/recovery (~3 min); show broker outage/outbox recovery and scaling timeline (~3 min); discuss limitations (~1 min). Calibrate the sequence to actual observed timing. Keep raw data, screenshots, and a recorded backup, but retain the required live technical demonstration.

AWS EC2/K3s is the user's selected Kubernetes evaluation environment; further VirtualBox setup is excluded. Local verification uses Compose. The course's original baseline was VirtualBox/K3s, and instructor acceptance of EC2 as primary remains pending. Three real EC2 trials each of fixed-one/fixed-two/automatic allocation, plus three recovery runs, are documented in [LIVE_DEMO_RESULTS.md](LIVE_DEMO_RESULTS.md). Those comparisons use a disclosed two-second delay and forty empty-job tasks and establish controlled latency/concurrency behavior, not the final representative CPU/resource-efficiency evaluation. Docker and initial EC2 functional checks separately validate implementation/controller/recovery paths. The first failed EC2 scaling attempt (cross-namespace short DNS name) is retained separately from corrected passing runs. See [SYSTEM_GUIDE.md](SYSTEM_GUIDE.md) for the full interpretation and remaining evaluation work.

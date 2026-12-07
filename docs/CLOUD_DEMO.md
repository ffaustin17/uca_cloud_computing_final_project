# Fresh AWS demo operator guide

The user delegated remaining setup and verification to the agent on December 6.
Three fixed EC2 VMs run K3s: one infrastructure/server and two compute agents.
The approved envelope remains USD 25 of credits, 20 running hours per node,
seven days of disks, Free plan, us-east-2. Shutdown guards remain enabled.
See [progress](PROGRESS.md) for dated acceptance results and current run state.

## Processes and authority

The frozen gate7-r4 backend/frontend images retain their source identity
5b17763934a660014183ca6d2125ad5c742c2130. The API, publisher, workers and private
traffic controller are separate processes. App credentials and controller
credentials retain their prior boundaries. KEDA/HPA changes worker pods within
the fixed compute pool; it does not provision EC2 instances.

New tools/kubernetes_operator.py is a host-only replacement for the local Docker
operator adapter. Its root-private scope binds the EC2 server instance ID,
namespace UID, workload UIDs and exact image references. It verifies owners of
ReplicaSets/pods and rejects label collisions, workload replacement and image
drift. Fault actions only scale the recorded publisher, RabbitMQ or worker
workload between zero and one. Recovery requires fixed-one capacity without HPA.
Narrow operator DB actions execute inside the API pod under host authority and
retain request/user/task checks. No application JWT grants cluster access.

tools/cloud_demo.py reuses the verified recovery guardian/controller contracts.
Detached children explicitly re-enter the Kubernetes adapter on the remote host.
The guardian journals its baseline before faults, owns a controller recovery
claim and restores independently of the PowerShell client. A timeout may replay
cleanup once while the same run still owns the controller; it never repeats the
fault. Both failures and retries remain recorded. Completed, passed=true and
cleanup_verified=true establish success. Cluster/host loss can interrupt the
watchdog; investigate its saved claim and use cleanup-only recovery after access
returns. Never clear ownership or delete accepted work to make readiness pass.

For a stopped guardian with CleanupFailed, use cleanup-only replay and inspect
its observed result:

```powershell
.\tools\demo-cloud.ps1 -Action RecoveryRecover -RunId $run.run_id
.\tools\demo-cloud.ps1 -Action RecoveryStatus -RunId $run.run_id
```

The OS lock prevents replay from overlapping a live guardian. A released run
receives no further authority. Prior timeout/checkpoint evidence stays recorded.

The root systemd observer reads scoped DB snapshots, owned pod/current-and-previous
container logs and actual PodMetrics observations. Its resource timestamps use
the API's measurement time. The frozen telemetry field docker_at remains a wire
compatibility name for this independent resource source; no Docker measurement
is claimed. The cloud dashboard directly uses cAdvisor CPU rates over two minutes
and working-set memory joined to currently running worker pods. Desired/Ready
replicas use kube-state-metrics; connected/busy consumers use RabbitMQ/workers.
Five-second Prometheus scrapes and controller freshness checks retain gaps when
sources are missing. Annotation writes use a separate Grafana Editor service
credential and observed event timestamps.

The CPU window accommodates cAdvisor's slower idle observations; it is an average
over that interval. Scraping every five seconds does not create new source
measurements when cAdvisor repeats the same timestamp.

Cloud queries use RabbitMQ's per-object metric names and pod-discovery app labels.
Prometheus preserves exporter labels so kube-state-metrics' pod names can join
cAdvisor correctly. Its configuration reload retains the current history.
RabbitMQ's readiness command has a five-second timeout; the original default
one-second timeout repeatedly rejected a healthy broker during cloud rehearsal.
Grafana's database and Prometheus history are disposable. The host observer can
renew its own rejected Grafana Editor token using the private admin credential
after Grafana storage is recreated. Permission-denied responses remain failures.
Export evidence before shutdown; dashboards are not the durable results store.

## Delivery and version records

Slow laptop uploads were replaced by a split OCI transport: unchanged backend
blobs to both compute nodes, backend/frontend blobs to infrastructure, and exact
public image digests pulled directly on infrastructure. Image root digests match
the frozen manifest. The original local release bundle is unchanged. The remote
metadata/source copy intentionally omits the full seven-image images.tar; it
must not be passed to the original full-bundle validator. The cloud installer
checks the trusted manifest, every transferred metadata checksum and every
required infrastructure alias/root digest before applying resources.

The installer derives the Kubernetes dashboard, preserves Prometheus exporter
labels and applies the broker probe timeout as recorded deployment overrides.
These are tracked operator/deployment corrections; the original frozen bundle
and application source/image identities remain unchanged. A full fresh install
of the revised installer requires its matching host-tool overlay; passing tests
on the running cluster do not establish a second clean provisioning rehearsal.

The source archive is extracted to /home/ubuntu/timesheet-lab, with a marker
recording the frozen source. Host operator tools are a separately tracked overlay;
their file hashes/version are recorded in setup evidence. No GitHub push or new
application image build is implied by host-tool changes. Private tokens, fixture
passwords, scope records, logs and connection metadata stay under ignored
artifacts locally and root-private artifacts/cloud remotely.

## Presenter entry point

Use tools/demo-cloud.ps1 from the repository root. Its private local connection
record is already prepared. It is a thin SSH client, with strict host checking,
and requires no laptop Kubernetes configuration or backend Python environment.
Run the script normally when the PowerShell session permits local scripts. A
process-only launch is also available:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\demo-cloud.ps1 -Action Status
```

Status reports actual application/cluster health, current worker allocation,
unfinished/outbox counts, idle-baseline state and the infrastructure timer.
The timer is per boot; it is not a cumulative-hour or dollar cutoff. Refresh
addresses and authenticated host-key bindings after EC2 stop/start. Do not use
the historical tools/demo.ps1 configuration against this fresh deployment.

Start browser forwarding in one PowerShell terminal:

```powershell
.\tools\demo-cloud.ps1 -Action Serve
```

Keep it open. App: http://127.0.0.1:18080; Grafana:
http://127.0.0.1:13000/d/timesheet-demo/; Prometheus: http://127.0.0.1:19090.
The host forwards persist independently; Ctrl+C closes only the laptop SSH link.
Use another terminal for commands. CopyAppPassword privately copies Alice's
password and prints her username; CopyGrafanaPassword privately copies the admin
password (username admin). Do not project credential commands or paste secrets
into chat. The application demo uses the prepared nonempty work histories.

## Presentation order

First show login, jobs/time entries and one normal export/download. Start a
Window and perform a second annual consolidated export with Grafana alongside.
Then switch to PowerShell/Grafana. Each new window/run establishes its own scope;
old data remains preserved and is labeled historical.

```powershell
.\tools\demo-cloud.ps1 -Action Window -DurationSeconds 600
$run = .\tools\demo-cloud.ps1 -Action RecoveryStart -Scenario publisher | ConvertFrom-Json
.\tools\demo-cloud.ps1 -Action RecoveryStatus -RunId $run.run_id
.\tools\demo-cloud.ps1 -Action Restore -RunId $run.run_id
```

Let the graph show the fault before requesting Restore, or allow the remote
deadline to restore automatically. Restore acknowledges a request; inspect
RecoveryStatus until Completed, passed and cleanup_verified. Run broker next,
then worker, each with its own run ID and an idle fixed-one baseline. Worker
uses a longer observation window:

```powershell
$run = .\tools\demo-cloud.ps1 -Action RecoveryStart -Scenario worker -HoldSeconds 60 | ConvertFrom-Json
```

For elasticity, enable the prepared one-to-four policy, then change demand:

```powershell
.\tools\demo-cloud.ps1 -Action Automatic
.\tools\demo-cloud.ps1 -Action Start -Profile normal -DurationSeconds 600 -MaxRequests 160 -MaxOutstandingTasks 200
.\tools\demo-cloud.ps1 -Action Set -Profile burst
.\tools\demo-cloud.ps1 -Action Set -Profile normal
.\tools\demo-cloud.ps1 -Action Drain
.\tools\demo-cloud.ps1 -Action Status
.\tools\demo-cloud.ps1 -Action FixedOne
```

Allow controller/pod readiness and downscale stabilization to appear in Grafana.
Normal/busy/burst defaults are 30/10/3 seconds per user; IntervalSeconds changes
future arrival pacing. Publisher controls support paused state, interval and batch
size with a bounded lease; Defaults restores startup settings. The worker's
rows-v1 model remains explicitly disclosed (base 1s, .02s/row, cap 18s). Actual
CSV rendering and deliberate waiting are distinct. This demonstrates real
controller elasticity and concurrency; it is not CPU-throughput evidence.

For example, during an ordinary traffic session, publish at most three intents
every five seconds under a two-minute lease, then restore defaults:

```powershell
.\tools\demo-cloud.ps1 -Action Publisher -IntervalSeconds 5 -BatchSize 3 -PublisherPaused false -LeaseSeconds 120
.\tools\demo-cloud.ps1 -Action Publisher -Defaults
```

Use this as a separate optional observation after the standard recovery/scaling
sequence. Accepted work remains durable while a bounded publisher batch exposes
the outbox backlog. Watch the requested and applied revisions before describing
a setting as active.

## Finish

Drain waits asynchronously: verify session Completed and zero unfinished/outbox
counts before switching allocation or shutting down. FixedOne removes the owned
ScaledObject/HPA and restores one worker. Shutdown refuses unresolved traffic,
checks the expected AWS project and requests stop of only the three fresh IDs.
It retains disks. Final deletion is a separate recorded scope action, after
exporting the new evidence. Keep old resources stopped until their exact
retirement step; preserve unrelated/default-network resources.

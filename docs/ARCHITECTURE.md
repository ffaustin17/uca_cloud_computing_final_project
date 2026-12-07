# System architecture and navigation

The [fresh AWS rebuild](AWS_REBUILD.md) now runs one infrastructure VM and two
compute agents with the frozen redesigned application and KEDA installed. The
[cloud operator guide](CLOUD_DEMO.md) describes scoped host recovery/observation
and the thin PowerShell client. Actual recovery/scaling acceptance is recorded
in PROGRESS.md. The earlier one-to-two-worker/two-VM baseline below remains
the historical deployment record.

[Release packaging and installation](RELEASE.md) covers source-matched image
archives, isolated Compose installation/update, version verification and staged
Kubernetes artifacts. The cloud guide records the host overlay and deployment
corrections used alongside the unchanged application images.

## Logical flow

```mermaid
flowchart LR
  Browser -->|HTTP/JWT| API
  API -->|atomic snapshot + tasks + outbox| PG[(PostgreSQL)]
  Publisher -->|read pending / mark confirmed| PG
  Publisher -->|AMQP persistent publish + confirm| MQ[RabbitMQ]
  MQ -->|delivery| Workers[1-4 export workers]
  Workers -->|commit CSV + completion| PG
  Workers -->|manual ACK after commit| MQ
  API -->|owned status/download| PG
  KEDA -.->|HTTP queue metric| MQ
  KEDA -.-> HPA
  HPA -.->|replica count| Workers
  Prometheus -.->|scrape| API
  Prometheus -.-> MQ
  Grafana -.->|queries| Prometheus
```

This logical flow is implemented. See PROGRESS.md for actual deployed verification and limitations. Monitoring also scrapes publisher/worker, Kubernetes object state and container resource metrics. The [complete system study guide](SYSTEM_GUIDE.md) explains these mechanisms, the current EC2 mapping and their failure boundaries in depth.

## Boundaries

- User data plane: browser/API -> PostgreSQL; publisher/worker -> PostgreSQL/RabbitMQ.
- Kubernetes control plane: controllers -> desired replicas -> scheduler -> kubelet -> containerd.
- Operator plane: workload/failure CLI with restricted cluster access, separate from application accounts.
- Observability: Prometheus metrics + Grafana + structured logs correlated by request/task ID. Do not label every task ID in metrics (unbounded cardinality); put those in logs and persisted evidence.

## Storage and transactions

API commits immutable inputs and outbox intent together. Publisher confirmation is a separate transaction boundary, so duplicates are unavoidable in the crash window. Worker output and task completion commit together; uniqueness on task ID prevents multiple artifacts. ACK is outside the database transaction and always follows commit. Accepted requests remain valid after JWT expiry.

Store small CSV payloads in PostgreSQL for atomicity. No distributed transaction or shared worker filesystem. Stateful database/broker storage must survive their pod restart. Single-instance durability does not provide replication or node-loss tolerance.

## Network layers

| Layer | Role |
| --- | --- |
| EC2 private VPC network | private VM underlay and node connectivity |
| EC2 internet route and operator SSH tunnel | outbound downloads and private laptop access |
| Flannel VXLAN | cross-node pod packet encapsulation (UDP 8472), no encryption |
| CoreDNS + ClusterIP | service name lookup and stable service destinations |
| HTTP / PostgreSQL TCP 5432 / AMQP TCP 5672 | application-level protocols |
| RabbitMQ management HTTP 15672 | scaler queue metrics |
| Kubernetes HTTPS 6443 | cluster administration/control |

These are principal connections, not a complete firewall rule set. Pin K3s node IP/interface to the private adapter, avoid address overlap, and verify both packet path and service reachability. Do not expose database, broker, or cluster interfaces publicly.

## Build and deployment

Docker produces a shared backend OCI image with API/publisher/worker commands and a static frontend image. K3s/containerd executes them with explicit CPU/memory requests/limits. Application manifests use Kustomize; infrastructure installation may use pinned Helm charts. A migration job applies schema changes before application startup. Compose is for development and real-service integration checks.

Baseline placement: infrastructure/server VM hosts data services, API, publisher, monitoring; compute/agent VM hosts workers. Single server K3s defaults to its own SQLite control-plane datastore, distinct from application PostgreSQL. Local-path PVCs are node-local; moving a pod does not move its data.

The selected [EC2 deployment plan](AWS_DEPLOYMENT_PLAN.md) preserves these roles using private VPC node addresses and EBS-backed local-path storage. The existing dedicated stack was provisioned under the user's USD 20 credit allowance; K3s/application verification is recorded in PROGRESS.md. Its dollar estimate remains blocked by Pricing Calculator data availability. Local work uses Docker Compose; actual Kubernetes verification uses AWS. The user excluded further VirtualBox/local Kubernetes setup. Instructor acceptance of AWS as the primary course environment remains unconfirmed; reliability guarantees remain those stated above.

## Failure scenarios

- Broker unavailable: API commits outbox; publisher retries with backoff; queue publication resumes after broker recovery.
- Publisher crash after confirm/before marking: message may be republished; worker handles duplicates.
- Worker crash before commit: no output becomes authoritative; unacked work is delivered again.
- Worker crash after commit/before ACK: output exists; next delivery verifies it and ACKs.
- Graceful scale-in: cancel consumption and drain; forced termination still relies on redelivery and idempotence.
- DB unavailable: API cannot accept work; consumers must not ACK uncommitted results.
- Node/disk/physical host loss: outside baseline availability guarantees.

## Interactive demonstration

The accepted [verification and rebuild plan](DEMO_REBUILD_PLAN.md) provides a remote workload/controller process, live publisher pacing controls, independent recovery scenarios and a one-to-four-worker scaling session. It retains the application data path and operator isolation described above. The replacement deployment uses versioned application images and a separately checksummed host operator overlay; actual cloud recovery, scaling and browser acceptance are recorded in progress.

The [controller contract](DEMO_CONTROL_CONTRACT.md) defines the private HTTP interface and desired/applied revisions. A controller process has application credentials for bot traffic; infrastructure faults remain the separate operator adapter's responsibility. The [Gate 1 baseline](GATE1_BASELINE.md) records Compose verification. The local VM proposal was withdrawn; genuine Kubernetes scaling was verified during AWS acceptance.

[Gate 2](GATE2_RESULTS.md) implements repeatable nonempty user histories and a default-disabled row-based worker service-time model. Actual CSV rendering and simulated wait are measured separately; existing snapshot, result-uniqueness and ACK boundaries remain. [Gate 3](GATE3_RESULTS.md) implements a persistent controller, independent HTTP bot schedules, bounded journaled controls and publisher reload/lease expiry. The controller has application credentials only and does not select outbox records or change worker replicas. [Commands and restart semantics](DEMO_CONTROLS.md) are verified with Compose. [Gate 4 recovery](DEMO_RECOVERY.md) adds separate locally verified operator scenarios with a detached restoration guardian and exclusive controller claims. It holds Docker authority outside the application/controller. [Gate 5 monitoring](DEMO_MONITORING.md) records locally verified current-view Grafana metrics and observed annotations. The cloud operator guide describes their deployed Kubernetes adapters and cloud acceptance.

## Component navigation

The [Gate 6 local rehearsal](DEMO_REHEARSAL.md) compares manually allocated one/two/four Compose workers using the same seeded request recipe and limits. [Planned Kubernetes overlays](DEMO_KUBERNETES.md) add the persistent private controller and a candidate one-to-four KEDA policy, with schema, resource and selected NetworkPolicy checks. Live scheduling, policy enforcement, remote operator delivery and automatic capacity behavior remain deployment acceptance work.

The shared package owns configuration, database models, migrations, snapshots, result generation and contracts. API owns HTTP/auth/ownership. Publisher owns broker acceptance. Worker owns processing/commit/ACK. Frontend owns the three user operations. Component READMEs and interface documents are added with implementation; avoid duplicating conflicting contracts.

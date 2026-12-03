# Deployment and execution

Current rebuild environment decision (December 3, 2026): use Docker Compose locally and AWS EC2/K3s for actual Kubernetes/KEDA verification. The user excluded further VirtualBox/local Kubernetes setup because earlier attempts were unreliable. Section 3 is historical classroom context; follow [DEMO_REBUILD_PLAN.md](DEMO_REBUILD_PLAN.md) and the AWS runbook for current work.

Read PROGRESS.md first: rendered configuration is not proof of a deployed Kubernetes system. Commands below run from the repository root unless stated otherwise. Keep the final diagram aligned with the deployment actually evaluated.

## 1. Docker development deployment (verified path)

Prerequisites: Docker with Linux containers, Compose v2, free local ports 5432/5672/15672/8000/8080. uv/Python is needed for host-side tools; Node is needed only for source development/browser tests. Images build their own application dependencies.

Generate a private `.env` once on a fresh checkout (do not overwrite existing settings):

```sh
python -c "from pathlib import Path; import secrets; Path('.env').write_text('JWT_SECRET='+secrets.token_urlsafe(48)+'\nWORK_ITERATIONS=0\nWORK_DELAY_SECONDS=0\n', encoding='utf-8')"
docker compose --env-file .env -f infra/compose.yaml up -d --build --wait
```

Open http://127.0.0.1:8080 . Direct API documentation: http://127.0.0.1:8000/docs ; OpenAPI JSON: http://127.0.0.1:8000/openapi.json . Broker management: http://127.0.0.1:15672 (local demo account lab/lab). Ports bind only to loopback. PostgreSQL/RabbitMQ credentials in Compose are intentionally disposable local lab values; changing persisted broker credentials requires understanding its existing data directory.

Compose starts PostgreSQL, runs Alembic to completion, starts the API/publisher/worker, and starts the frontend after API health. Workers restart on process failure and have 60-second graceful shutdown. Database and broker use named volumes. `docker compose ... down` preserves volumes; do not add `-v` unless intentionally discarding this lab's data.

Install operator tools from `backend/` with `uv sync --extra dev --locked`. Then activate that environment or use full paths:

```powershell
# Windows, from repository root:
backend/.venv/Scripts/timesheet-scenarios.exe seed
backend/.venv/Scripts/timesheet-scenarios.exe burst --requests 20 --label fixed-1
backend/.venv/Scripts/python.exe tools/labctl.py --target compose scale 2
```

Linux equivalents live in `backend/.venv/bin/`. Configure DATABASE_URL with 127.0.0.1 for the host tools; Compose-internal processes use service DNS names. See tools/README.md for complete failure/evidence commands. Do not run Compose and the full VM lab concurrently if host memory is tight.

## 2. Source verification

```sh
# backend/
uv sync --extra dev --locked
uv run ruff check .
uv run pytest -m 'not integration'
# root, with backend environment active:
python tools/generate_openapi.py --check
# frontend/
npm ci
npm run build
npx playwright test
```

Browser tests use installed Edge on Windows; Linux requires `npx playwright install chromium`. Start the container stack first; tests create a uniquely named disposable account.

For real-service backend tests, create a dedicated DB once:

```sh
docker compose --env-file .env -f infra/compose.yaml exec -T postgres createdb -U lab timesheet_test
```

Set TEST_DATABASE_URL to `postgresql+psycopg://lab:lab@127.0.0.1:5432/timesheet_test` and TEST_AMQP_URL to `amqp://lab:lab@127.0.0.1:5672/%2F`, then run `uv run pytest` from backend. The fixture refuses database names without `_test`, runs migrations, and truncates test tables. Test queue is exports.test. Do not run destructive fixture tests against application data.

## 3. Historical VirtualBox reference excluded from the rebuild

Planning host: 16 GiB RAM, 4 physical cores/8 logical CPUs. Tentative lab: infra VM 2 vCPU/4 GiB, compute VM 2 vCPU/2-3 GiB; close memory-heavy applications and measure paging. Verify installed guest release, available disk/RAM, unique hostnames, SSH, kernel/cgroup support, time synchronization and any existing K3s before modifying anything.

Add host-only adapters for stable private node/host access; retain NAT separately for downloads. Example private addresses: 192.168.56.10/24 (infra), .11 (compute). Verify no conflicting network. Choose the actual interface names with `ip address`/`ip route`; pin K3s node IP and Flannel interface to that network. Do not use duplicated VirtualBox NAT addresses for node registration.

Record a specific supported K3s version in deployment evidence before installation. Review https://docs.k3s.io/installation/requirements and https://docs.k3s.io/installation/configuration . Do not blindly run an unversioned installer on an existing classroom VM. Expected roles: one K3s server on infra and one agent joining that server on compute. Join tokens and kubeconfigs are secrets and must not enter Git.

Principal private connections: TCP 6443 server API, UDP 8472 VXLAN node-to-node, TCP 10250 kubelet access where needed. K3s pod/service ranges must not overlap the VM/VPN networks. Default VXLAN does not encrypt traffic. Ingress NetworkPolicies below limit pod access; egress remains allowed. Host firewalls remain a separate layer.

### Build and transfer images

```sh
docker build -t timesheet-lab/backend:0.1.0 backend
docker build -t timesheet-lab/frontend:0.1.0 frontend
docker save -o artifacts/timesheet-images.tar timesheet-lab/backend:0.1.0 timesheet-lab/frontend:0.1.0
# Copy archive to EACH node, then on each node:
sudo k3s ctr images import timesheet-images.tar
```

Create artifacts/ first. Rebuilds using the same local tag require reimport plus rollout restart; for recorded trials use unique immutable image tags/digests and record them. `imagePullPolicy: IfNotPresent` permits offline local imports. Pre-pull infrastructure/monitoring images before the live presentation.

### Configure and apply

```sh
kubectl apply -f infra/k8s/base/namespace.yaml
# On a trusted shell; generate independent secrets, hex avoids URL escaping ambiguity:
LAB_DB_PASS=$(python -c 'import secrets; print(secrets.token_hex(16))')
LAB_MQ_PASS=$(python -c 'import secrets; print(secrets.token_hex(16))')
LAB_JWT_KEY=$(python -c 'import secrets; print(secrets.token_hex(32))')
LAB_GRAFANA_PASS=$(python -c 'import secrets; print(secrets.token_hex(16))')
kubectl -n timesheet-lab create secret generic lab-secrets \
  --from-literal="POSTGRES_PASSWORD=${LAB_DB_PASS}" \
  --from-literal="RABBITMQ_PASSWORD=${LAB_MQ_PASS}" \
  --from-literal="JWT_SECRET=${LAB_JWT_KEY}" \
  --from-literal="GRAFANA_PASSWORD=${LAB_GRAFANA_PASS}" \
  --from-literal="DATABASE_URL=postgresql+psycopg://lab:${LAB_DB_PASS}@postgres:5432/timesheet" \
  --from-literal="AMQP_URL=amqp://lab:${LAB_MQ_PASS}@rabbitmq:5672/%2F" \
  --from-literal="RABBITMQ_MANAGEMENT_URL=http://lab:${LAB_MQ_PASS}@rabbitmq.timesheet-lab.svc.cluster.local:15672/"
kubectl apply -k infra/k8s/base
kubectl -n timesheet-lab wait --for=condition=complete job/migrate-v1 --timeout=180s
kubectl -n timesheet-lab rollout status deployment/api --timeout=180s
kubectl -n timesheet-lab rollout status deployment/worker --timeout=180s
kubectl -n timesheet-lab port-forward service/frontend 8080:80
```

The base is generic-placement/static-one. Initial API readiness may precede migration completion; do not send user traffic until the migration job completes. `migrate-v1` is immutable Job history; use a new job name for subsequent schema versions. Secrets are manually created and not committed. Preserve values securely if recreating the namespace; rotating a Secret alone does not rotate passwords in an initialized DB/broker volume.

For two-VM placement, label actual nodes `lab-role=infrastructure` and `lab-role=compute`, install KEDA, then apply `infra/k8s/overlays/two-vm`. That overlay includes autoscaling. Stateful local-path volumes stay bound to their original node; choose placement before initial PVC creation and do not claim failover.

### Scaling and monitoring

Install a pinned KEDA chart and record its resolved version. The provided ScaledObject is designed against KEDA 2.21:

```sh
helm repo add kedacore https://kedacore.github.io/charts
helm repo update
helm upgrade --install keda kedacore/keda --namespace keda --create-namespace --version 2.21.0
kubectl apply -k infra/k8s/overlays/autoscale
kubectl apply -k infra/monitoring
kubectl -n timesheet-lab port-forward service/grafana 3000:3000
```

Verify the chart exists and its Kubernetes compatibility before use; KEDA 2.21 documents testing with Kubernetes 1.34-1.36, so inspect the guest cluster first. No KEDA installation is claimed by source rendering. Default min/max are 1/2, target outstanding messages is 5, scale-in stabilization is 60s. RabbitMQ management ingress is allowed from namespace keda. Inspect `kubectl describe scaledobject export-workers` and `kubectl get hpa -w`; observe actual timings. When switching back to fixed allocation, delete the ScaledObject (and verify its owned HPA is removed), then apply base or static-two. `kubectl apply` does not prune an old autoscaler automatically.

Grafana login uses admin plus the generated secret; dashboard is Timesheet Lab - Reliability and Elasticity. Prometheus retains six hours in ephemeral storage: export raw evidence before replacing its pod. Kubernetes pod/cgroup metrics and kube-state-metrics provide resource/replica evidence. The Prometheus service account has nodes/proxy access to scrape cAdvisor through the API server; that is powerful operator access and remains internal. No user JWT receives these permissions.

Current monitoring placement is scheduler-selected; on the 2-VM lab ensure infrastructure capacity or add explicit node placement after measuring memory. Ingress policy denies unsolicited pod traffic; frontend port 80 is allowed, internal data/metrics paths are explicitly allowed, egress is not restricted. A namespace is not itself a network isolation boundary.

## Troubleshooting

- No requests complete: inspect outbox publication, broker queue/consumers, worker JSON logs, task status, and DB connectivity separately.
- Broker down: API can accept while PostgreSQL works; outbox grows. Outbox age is more informative than queue depth alone during the outage.
- API unavailable: verify migration completion, DB, JWT_SECRET and service endpoints.
- Duplicate processing: expected after ambiguous publish/lost ACK; verify one committed result/checksum per task.
- KEDA does not scale: verify queue exists, HTTP credentials/network policy, external metric/HPA state, and node resource capacity.
- Pending stateful pod: inspect PVC node affinity; local-path storage does not travel to another node.
- No Grafana series: inspect Prometheus targets/RBAC/policies, metric names and scrape intervals. Missing data is not zero.

## Optional AWS stage

Preserve the same application roles on EC2 in a VPC; map VM networking to private IPs/security groups and persistent disks to EBS. Record actual region, instance/storage allocation, access paths, budget and teardown before provisioning. Node-local storage, single control plane, and single database/broker remain limitations unless explicitly redesigned. No AWS deployment or cost result is implied by these manifests.

See the [AWS deployment plan](AWS_DEPLOYMENT_PLAN.md) and [implemented EC2 runbook](../infra/aws/README.md) for the us-east-2 lab. The user subsequently authorized deployment within USD 20 of credits; the dedicated EC2 stack now exists. Pricing Calculator still returns DataUnavailableException; no dollar estimate is claimed. Current readiness and running/stopped disposition are recorded in PROGRESS.md.

## Existing classroom server: verified private networking checkpoint

The existing cloud-vm K3s v1.37.2+k3s1 server was verified at InternalIP 192.168.56.10 with 2 vCPUs/4096 MiB. See [host configuration](../infra/k3s/README.md) and [verified network YAML](../infra/k3s/server.yaml). Client kubeconfig/secrets remain outside Git. Source/image SCP, checksum validation and containerd import subsequently completed. Later guest-wide soft lockups and Ready/NotReady transitions mean that earlier healthy snapshots are not a current stability guarantee; see PROGRESS.md. No application resources or compute VM have been deployed. Preserve the classroom VM while the AWS alternative is planned. KEDA compatibility and multi-node/private-network behavior still require validation.

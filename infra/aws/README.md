# Temporary EC2 K3s lab

For the approved December 6 replacement, use [the fresh three-node runbook](../../docs/AWS_REBUILD.md)
and rebuild.yaml. Its USD 25 allowance, one-to-four-worker demo and separate
network supersede the historical scope below for the new deployment. lab.yaml
and the two-node application commands below describe the retained original lab.

This directory implements the [deployment plan](../../docs/AWS_DEPLOYMENT_PLAN.md). Read [progress](../../docs/PROGRESS.md) for actual execution: passing validation does not mean instances or workloads are running.

For presenting the existing deployment, use the [live demo guide](../../docs/LIVE_DEMO.md). It covers current-address configuration, the trusted laptop SSH/browser connection, timer checks, repeatable recovery/fixed/automatic helpers, evidence export and stopping the existing nodes. Rebuilding the infrastructure is unnecessary for rehearsals.

## Authorized scope

On 2026-12-01 the user requested deployment and authorized **up to USD 20 of AWS credits**, retaining the Free plan with no Paid upgrade. Scope: two `m7i-flex.large` x86-64 nodes in us-east-2, 40 running hours each, encrypted 40+20 GiB gp3, two auto-assigned public IPv4s, one AZ and seven days of disk retention. The official dollar estimate remains unavailable due to Pricing Calculator DataUnavailableException. The allowance is not an estimate or an automated spending cutoff. Monitor actual credits and resource hours; stop work if the allowance or scope would be exceeded.

`lab.yaml` owns a dedicated VPC/subnet/internet route, one node security group, an imported public SSH key, a launch template and two EC2 instances. A single group avoids duplicated rules and is attached only to these two nodes. Inbound SSH is restricted to the operator /32; K3s API, VXLAN and kubelet accept only this node group. No database, broker, web, monitoring or NodePort ingress is public. SSH tunnels provide browser access. No instance role, NAT gateway, Elastic IP, managed database, load balancer or container registry is created. Outbound traffic is allowed.

IMDSv2/hop limit 1 and the EC2 overlay's metadata-blocking egress policy protect the application metadata boundary. These require live verification. The application uses PostgreSQL and RabbitMQ credentials, not AWS keys or user JWTs for background work.

## Lifecycle and storage invariants

Both nodes have a cloud-init-installed systemd timer, `lab-session-stop.timer`, that requests guest poweroff two hours after each boot. EC2 instance-initiated shutdown is configured to **stop**, so disks persist. Verify the timer with `systemctl list-timers lab-session-stop.timer` and EC2 state after a controlled stop. This guard does not enforce the total 40-hour limit, seven-day deletion or dollar allowance. Do not disable it for convenience; any session extension must stay within the approved scope.

EC2 resources have `DeletionPolicy: Retain` and `UpdateReplacePolicy: Retain`: deleting/updating the stack must not silently destroy the database/broker. Explicit instance termination **does delete its root volume** (`DeleteOnTermination: true`). Export and verify data/evidence before termination. To clean up, explicitly terminate the two recorded lab instances after the retention decision, then delete the stack/network. Deleting the stack first retains instances/network interfaces and may prevent network deletion. Retained instances/storage still consume resources and must be inventoried. No cleanup may touch the default VPC or classroom VM.

The existing local-path PVCs use directories on the infrastructure root, not extra EBS volumes. Preserve node identity and placement; stop/start is different from replacement, replication and backup.

The user chose to retain both nodes **stopped** for the seven-day window after verification. Planned cleanup date is 2026-12-08; no scheduled deletion or hard dollar cutoff exists. EBS storage continues using credits while stopped. Do not start nodes merely to inspect this repository. When the user resumes lab work, refresh public IPs from the recorded instance IDs, keep the existing host keys/private addresses, and verify readiness before traffic. CloudFormation output public IPs from initial creation can be stale after stop/start.

## Validation

Pinned local tools: cfn-lint 1.61.0 (PyPI), cfn-guard 3.2.1 (official release, SHA-256 verified). Tools/cache are under ignored `artifacts/`; neither requires a global installation. Run cfn-lint against `lab.yaml` in us-east-2, then Guard with the project-specific `lab.guard`. These rules enforce this lab's boundaries and are not a general compliance certification.

Create a CREATE-type CloudFormation change set in us-east-2 after parameter review. Review all resource changes and `DescribeEvents` validation results before executing. `ValidateTemplate` alone does not check runtime permissions/capacity. No IAM capability is needed. CloudTrail trail inventory returned none; default event history/MCP logs are not durable audit retention. No trail was enabled without separate approval.

Parameters: a valid operator public IPv4 `/32`, dedicated ED25519 **public** key, selected AZ, reviewed AMI, and cleanup date. Private key and concrete operator IP stay under ignored artifacts, never in the template. Do not reuse this lab's keys or network assumptions for production.

## Cluster bootstrap and application placement

After instances pass status checks, independently compare each SSH ED25519 host fingerprint with its EC2 console output before adding it to a dedicated known-hosts file. Use `StrictHostKeyChecking=yes` thereafter. Pin/checksum-verify K3s v1.36.6+k3s1 on both nodes. Discover the actual private address/interface; never copy VirtualBox's enp0s8/.10 configuration. Disable unused Traefik/ServiceLB for tunnel-only access. Transfer a protected join token without printing it. Label nodes before the first PVC binds.

`bootstrap-node.sh` implements that pinned installation and refuses to replace a different binary/configuration. Run as root with `infrastructure PRIVATE_IP`, or `compute PRIVATE_IP SERVER_PRIVATE_IP [NODE_NAME]` after securely installing `/etc/rancher/k3s/join-token`. Supply a different fourth-argument node name for each agent in a multi-agent pool; the shared compute role remains its placement label. Tokens/kubeconfigs remain secret. All intended nodes must be Ready before application deployment.

Transfer tracked source and verified linux/amd64 image archive to both nodes, import images, generate independent application secrets privately, and wait for migrations before application traffic. Three overlays share the same placement, monitoring and metadata policy:

- `infra/k8s/overlays/ec2-static-one`: one worker on compute, all other roles on infrastructure.
- `infra/k8s/overlays/ec2-static-two`: two workers, otherwise identical.
- `infra/k8s/overlays/ec2-autoscale`: KEDA 1-2; install KEDA first using `keda-values.yaml` and pinned chart 2.21.1.

Before switching from automatic to fixed, delete `ScaledObject/export-workers` and verify its owned HPA is gone. Applying a static overlay does not prune it. Stateful pods and migrations are infrastructure-pinned; monitoring and all KEDA components stay off the measured compute node. Images and per-worker limits remain equal across conditions. Validate cross-node DNS/SQL/AMQP, NetworkPolicy denial and metadata blocking, PVC recovery, observability, outbox recovery and crash-after-commit behavior before quantitative trials.

Run `sudo python3 deploy-application.py /home/ubuntu/timesheet-lab` on infrastructure after source/images are available. It creates independent secrets in memory on first use and preserves an existing Secret. It then applies fixed-one and waits for stateful services, migrations and all deployments. Initial API readiness can precede migrations; do not send traffic until this operator gate completes.

KEDA uses the fully qualified service hostname `rabbitmq.timesheet-lab.svc.cluster.local`: its operator is in namespace keda, so the short `rabbitmq` name is incorrect there. Existing credentials must be preserved if only correcting this endpoint. Error logs from KEDA may include URL userinfo; redact it before exporting/sharing logs. `install-keda.sh` installs checksum-verified Helm v3.22.1 and KEDA chart 2.21.1 (digest pinned in the script), using `keda-values.yaml` to keep scaler components on infrastructure.

## Reproducible live checks

All commands below are operator actions on the infrastructure node. Avoid overlapping workloads; the recovery/scaling drivers refuse an existing ScaledObject and use disposable application accounts. These accounts' passwords/tokens are not saved. Recovery checks establish correctness; fixed modes compare disclosed synthetic latency/concurrency. CPU-bound performance and resource-efficiency evaluation still require the [evaluation protocol](../../docs/EVALUATION.md).

1. Create a dedicated test database with `k3s kubectl -n timesheet-lab exec postgres-0 -- createdb -U lab timesheet_test` on a fresh lab. The existing `_test` fixture intentionally truncates test tables. Apply `integration-check.yaml`; its temporary root container adds only locked dev dependencies, mounts tracked tests read-only and uses `exports.test`, while normal workers/publisher keep using the application database/queue. Capture logs and delete this Job and its two temporary ingress policies afterward.
2. `sudo python3 tools/verify_kubernetes_recovery.py --output /home/ubuntu/ec2-evidence/recovery`: verify actual worker crash/redelivery with one immutable result, then broker outage with API acceptance, durable outbox and checksum-correct recovery. The driver opens a loopback frontend port-forward and restores broker/one worker in finally.
3. `sudo python3 tools/verify_kubernetes_scaling.py --repository /home/ubuntu/timesheet-lab --output /home/ubuntu/ec2-evidence/scaling`: verify two ready workers and return to one under KEDA, using forty empty-job tasks and an explicitly disclosed two-second delay. Add `--mode fixed-one` or `--mode fixed-two` for the same workload at fixed capacity. It saves actual completion/throughput, HPA/replica and available queue samples, then removes the override/autoscaler and waits for one-worker readiness in finally. This demonstrates controller behavior/concurrency; it is not CPU-throughput evidence. Each invocation uses a unique evidence child directory and retains application data.
4. Apply `network-check.yaml` while normal SQL/AMQP paths are confirmed healthy. Its credential-free compute pod must fail TCP connections to PostgreSQL, RabbitMQ and IMDS after successful name resolution. K3s can reject immediately rather than time out. Verify host-level IMDS reachability while discarding the token body as a positive control. Export logs and delete the temporary Job.

On 2026-12-01, eight real-service tests passed (three existing deprecation warnings); worker/broker recovery and corrected KEDA 1->2->1 checks passed. PostgreSQL pod replacement retained the same PVC and all 84 committed output checksums. Seven steady-state Prometheus targets were up, with actual CPU/replica/queue series and KEDA external-metrics API available. A failed first scaling attempt is preserved; its cause was the short cross-namespace DNS name, corrected before the passing run. Temporary jobs/policies/transfer services were removed; final allocation was fixed-one with no delay override or ScaledObject/HPA. See PROGRESS.md for evidence archive/hash and final stopped-state verification. Prometheus's six-hour ephemeral store is not a backup; export observations before stopping/replacing pods.

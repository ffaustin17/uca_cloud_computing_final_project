# Temporary EC2 K3s lab

This directory implements the [deployment plan](../../docs/AWS_DEPLOYMENT_PLAN.md). Read [progress](../../docs/PROGRESS.md) for actual execution: passing validation does not mean instances or workloads are running.

## Authorized scope

On 2026-12-01 the user requested deployment and authorized **up to USD 20 of AWS credits**, retaining the Free plan with no Paid upgrade. Scope: two `m7i-flex.large` x86-64 nodes in us-east-2, 40 running hours each, encrypted 40+20 GiB gp3, two auto-assigned public IPv4s, one AZ and seven days of disk retention. The official dollar estimate remains unavailable due to Pricing Calculator DataUnavailableException. The allowance is not an estimate or an automated spending cutoff. Monitor actual credits and resource hours; stop work if the allowance or scope would be exceeded.

`lab.yaml` owns a dedicated VPC/subnet/internet route, one node security group, an imported public SSH key, a launch template and two EC2 instances. A single group avoids duplicated rules and is attached only to these two nodes. Inbound SSH is restricted to the operator /32; K3s API, VXLAN and kubelet accept only this node group. No database, broker, web, monitoring or NodePort ingress is public. SSH tunnels provide browser access. No instance role, NAT gateway, Elastic IP, managed database, load balancer or container registry is created. Outbound traffic is allowed.

IMDSv2/hop limit 1 and the EC2 overlay's metadata-blocking egress policy protect the application metadata boundary. These require live verification. The application uses PostgreSQL and RabbitMQ credentials, not AWS keys or user JWTs for background work.

## Lifecycle and storage invariants

Both nodes have a cloud-init-installed systemd timer, `lab-session-stop.timer`, that requests guest poweroff two hours after each boot. EC2 instance-initiated shutdown is configured to **stop**, so disks persist. Verify the timer with `systemctl list-timers lab-session-stop.timer` and EC2 state after a controlled stop. This guard does not enforce the total 40-hour limit, seven-day deletion or dollar allowance. Do not disable it for convenience; any session extension must stay within the approved scope.

EC2 resources have `DeletionPolicy: Retain` and `UpdateReplacePolicy: Retain`: deleting/updating the stack must not silently destroy the database/broker. Explicit instance termination **does delete its root volume** (`DeleteOnTermination: true`). Export and verify data/evidence before termination. To clean up, explicitly terminate the two recorded lab instances after the retention decision, then delete the stack/network. Deleting the stack first retains instances/network interfaces and may prevent network deletion. Retained instances/storage still consume resources and must be inventoried. No cleanup may touch the default VPC or classroom VM.

The existing local-path PVCs use directories on the infrastructure root, not extra EBS volumes. Preserve node identity and placement; stop/start is different from replacement, replication and backup.

## Validation

Pinned local tools: cfn-lint 1.61.0 (PyPI), cfn-guard 3.2.1 (official release, SHA-256 verified). Tools/cache are under ignored `artifacts/`; neither requires a global installation. Run cfn-lint against `lab.yaml` in us-east-2, then Guard with the project-specific `lab.guard`. These rules enforce this lab's boundaries and are not a general compliance certification.

Create a CREATE-type CloudFormation change set in us-east-2 after parameter review. Review all resource changes and `DescribeEvents` validation results before executing. `ValidateTemplate` alone does not check runtime permissions/capacity. No IAM capability is needed. CloudTrail trail inventory returned none; default event history/MCP logs are not durable audit retention. No trail was enabled without separate approval.

Parameters: a valid operator public IPv4 `/32`, dedicated ED25519 **public** key, selected AZ, reviewed AMI, and cleanup date. Private key and concrete operator IP stay under ignored artifacts, never in the template. Do not reuse this lab's keys or network assumptions for production.

## Cluster bootstrap and application placement

After instances pass status checks, independently compare each SSH ED25519 host fingerprint with its EC2 console output before adding it to a dedicated known-hosts file. Use `StrictHostKeyChecking=yes` thereafter. Pin/checksum-verify K3s v1.36.6+k3s1 on both nodes. Discover the actual private address/interface; never copy VirtualBox's enp0s8/.10 configuration. Disable unused Traefik/ServiceLB for tunnel-only access. Transfer a protected join token without printing it. Label nodes before the first PVC binds.

Transfer tracked source and verified linux/amd64 image archive to both nodes, import images, generate independent application secrets privately, and wait for migrations before application traffic. Three overlays share the same placement, monitoring and metadata policy:

- `infra/k8s/overlays/ec2-static-one`: one worker on compute, all other roles on infrastructure.
- `infra/k8s/overlays/ec2-static-two`: two workers, otherwise identical.
- `infra/k8s/overlays/ec2-autoscale`: KEDA 1-2; install KEDA first using `keda-values.yaml` and pinned chart 2.21.1.

Before switching from automatic to fixed, delete `ScaledObject/export-workers` and verify its owned HPA is gone. Applying a static overlay does not prune it. Stateful pods and migrations are infrastructure-pinned; monitoring and all KEDA components stay off the measured compute node. Images and per-worker limits remain equal across conditions. Validate cross-node DNS/SQL/AMQP, NetworkPolicy denial and metadata blocking, PVC recovery, observability, outbox recovery and crash-after-commit behavior before quantitative trials.

# K3s on EC2 deployment plan

December 6 replacement: [AWS_REBUILD.md](AWS_REBUILD.md) records the approved
USD 25 allowance, three m7i-flex.large nodes, 20 running hours each and seven
days of storage. Its separate rebuild.yaml template is being validated for the
new demo. The original two-node scope and historical pricing failure below
remain history; the replacement has a successful official estimate in
[GATE8_REVIEW.md](GATE8_REVIEW.md). No new instances have been launched.

Prepared 2026-12-01 (America/Chicago), continuing the AWS Agent Toolkit checkpoint. The user subsequently authorized deployment within **USD 20 of credits**, staying on the Free plan and retaining the scope below. The dedicated EC2/K3s application and live functional checks passed; both nodes are now **stopped** at the user's request, with storage retained. Evidence is recorded in [PROGRESS.md](PROGRESS.md). Repeated comparative performance trials remain pending. The accepted course baseline remains VirtualBox Ubuntu + K3s; instructor acceptance is needed before EC2 becomes the primary evaluation environment.

## AWS MCP connection

The official AWS MCP server successfully executed `sts:GetCallerIdentity`, `freetier:GetAccountPlanState`, and regional EC2 inventory calls. Tool `api_calls` confirmed execution; this is live MCP evidence, beyond the preceding CLI/catalog checkpoint. Local profile is `timesheet-lab`; AWS project display name is Future Unicorn. Numerical project identity and principal ARN are deliberately omitted.

The selected application Region is **us-east-2**. The local profile confirms that setting. The MCP/catalog and global billing/pricing endpoints use us-east-1; that does not place application resources there. Cross-check the selected Region in AWS Settings > View all projects > Overview > Additional Info > Region before launch.

## AWS plan and spending controls

| Check | Observed result |
| --- | --- |
| Free Tier plan | FREE, ACTIVE; no Paid-plan upgrade observed |
| Remaining credits | USD 100.00, returned by GetAccountPlanState |
| Plan expiration | 2027-06-01 06:05:53 UTC (2027-06-01 01:05:53 America/Chicago) |
| Free Tier usage | GetFreeTierUsage returned an empty list; this is not a complete bill or proof of zero accrued cost |
| Budgets | DescribeBudgets succeeded and returned no budgets |
| AWS Settings spend limit | No configured limit evidenced by the budget query; creating a project spend limit requires the Paid plan |
| Initial regional EC2 inventory | Before provisioning, no instances, EBS volumes, Elastic IP allocations, NAT gateways, or interface endpoints returned in us-east-2; the authorized lab now has two stopped instances and 60 GiB encrypted EBS |
| Existing VPC | One available default VPC, 172.31.0.0/16; preserve it |
| Standard On-Demand quota | 16 vCPUs; proposed two-node lab uses 4 vCPUs |

Credit balance, budget alerts, and project spend limits are different controls. Free-plan usage consumes credits and can cease when credits or the plan expire; credits are not a chosen monthly budget. Ordinary budget alerts do not inherently stop resources. AWS documents project spend limits as a Paid-plan feature, with a minimum of the greater of USD 20 or AWS's estimated likely spend. No budget, limit, alert, upgrade, or billing preference was changed. The AWS Settings Billing screen itself was not inspected.

The user should review AWS Settings > Billing > Cost by project before provisioning. Remain on the Free plan for this proposal. If later choosing Paid, explicitly review the new charges and spend-limit settings first; do not upgrade merely to unlock another instance type.

These checks cover the selected Region and named services, not an exhaustive inventory of all AWS services, global resources, or the user's complete bill. No Cost Explorer enrollment or paid monitoring subscription was enabled.

## Selected estimate assumptions

The user selected public On-Demand pricing (`BEFORE_DISCOUNTS`), two `m7i-flex.large` nodes, 60 GiB total gp3, two public IPv4 addresses, IP-restricted SSH/tunnels, and **40 running hours per node over seven days**. Both disks remain provisioned for the entire seven days, including stopped periods. This is one temporary lab, without overlapping copies. Deployment is now authorized within USD 20 of credits; this allowance is not an estimate or an automated hard cutoff. The cloud-init shutdown timer reduces unattended sessions to two hours per boot; total hours, storage retention and credit use still require operator tracking.

| Node | Allocation | Placement and storage |
| --- | --- | --- |
| Infrastructure | m7i-flex.large, 2 vCPUs, 8 GiB; encrypted 40 GiB gp3 root | K3s server/control plane, PostgreSQL, RabbitMQ, API, publisher, frontend, Prometheus/Grafana, KEDA |
| Compute | m7i-flex.large, 2 vCPUs, 8 GiB; encrypted 20 GiB gp3 root | K3s agent and 1-2 worker consumer pods |

Both are Linux/x86-64, shared tenancy, On-Demand, in one Availability Zone. Choose an AZ offering the type when launching; all three us-east-2 AZ names returned offerings during inspection. An offering is not a capacity reservation or successful launch authorization.

The EC2 API marked `m7i-flex.large` and `c7i-flex.large` Free-tier eligible. It marked `t3.medium`, `t3.large`, `m7i.large`, and `m7i.xlarge` ineligible. Use the selected eligible type; service availability alone does not prove every instance type is allowed. Regional EC2, EBS, VPC, IAM, KMS, and Systems Manager are listed in the new-experience Free-plan service catalog. Effective launch permissions and capacity remain untested.

## Cost estimate

**Pricing is blocked; no dollar estimate has been produced.** The official AWS helper enumerated the billing lines and `validate_usage.py` passed all seven selected lines. `render_report.py` exited 1 because AWS Pricing Calculator returned:

```text
DataUnavailableException: Data is not available. Please try to adjust the time period.
If just enabled Cost Explorer, data might not be ingested yet
```

This error does not prove that Cost Explorer was enabled or identify a guaranteed recovery time. No billing feature was enabled to try to work around it. The estimating skill prohibits substituting a hand-calculated price when its calculator fails. The official dollar estimate remains incomplete; the user subsequently authorized deployment within the explicit credit allowance and scope. Validated usage is preserved for retry. No estimate is a measured bill or spending cap.

| Billing input | Quantity for the selected seven-day period |
| --- | --- |
| m7i-flex.large Linux compute | 80 instance-hours (2 nodes x 40 hours) |
| gp3 storage | 60 GiB for 168 hours = 13.808219178082192 GB-month using the conventional 730-hour month |
| Additional gp3 IOPS / throughput | Zero; use included baseline performance |
| In-use public IPv4 | 80 address-hours (2 addresses x 40 hours) |
| Internet egress, assumed Low / Mid / High | 1 / 5 / 20 GiB |
| Standard KMS requests, assumed Low / Mid / High | 10 / 100 / 1,000 requests |

The storage conversion is a planning convention; actual calendar-month proration may differ. The traffic/request ranges are assumptions for this small lab, not observed usage. Promotional credits and tax are not subtracted from or added to any estimate. A future successful report must distinguish gross resource cost from the remaining credit balance.

Reproducible inputs are in [aws/cost-estimate-request.json](aws/cost-estimate-request.json), with the exact failure in [aws/pricing-error.json](aws/pricing-error.json). Retry the same official helper later with `AWS_PROFILE=timesheet-lab` and its boto3/CRT dependency, or enter these assumptions in the [AWS Pricing Calculator](https://calculator.aws/). Use a project that can price if AWS continues returning this data error. Do not silently change the selected pricing basis or time window to obtain a number.

Included secondary charges are gp3 storage, public IPv4, internet transfer, and applicable EBS encryption requests. Use default gp3 performance; additional provisioned IOPS/throughput, snapshots, and customer-managed KMS keys are excluded. Public IPv4 addresses are auto-assigned while running, not retained Elastic IP allocations.

Excluded by design: NAT gateways, interface endpoints, load balancers, EKS, RDS, Amazon MQ, ECR storage, Route 53/domain purchase, S3 backups, paid CloudWatch logs/custom metrics/detailed monitoring, and paid support. Prometheus/Grafana run in the cluster; images transfer privately by SCP and are imported into containerd on both nodes. Use standard EC2 monitoring alongside in-cluster telemetry; verify measurement coverage before trials. Changing any of these assumptions requires a new estimate.

## Version and image pins

| Item | Planned pin and evidence |
| --- | --- |
| OS | Canonical Ubuntu Server 24.04 LTS amd64; us-east-2 AMI ami-0b01ed713590ef077, image name ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-20261129; DescribeImages returned available and FreeTierEligible=true |
| K3s | v1.36.6+k3s1 on both nodes, published in the v1.36 release notes |
| KEDA | Helm chart/application 2.21.1; published chart metadata inspected; 2.21 test matrix covers Kubernetes 1.34-1.36 |
| Application images | Existing linux/amd64 backend/frontend 0.1.0 archive; verify recorded SHA-256 and image digests before each import |
| Data and monitoring images | Existing manifest pins; record every resolved digest in deployment evidence before trials |

Revalidate AMI availability, security updates, K3s release checksum, and the exact Helm chart archive/checksum before provisioning/installing. Version compatibility is documented compatibility, not a successful deployment test. The classroom K3s 1.37 installation is preserved. Do not reuse VirtualBox's hard-coded IP/interface values on EC2.

## Network and access plan

Create a dedicated tagged VPC, for example 10.80.0.0/16, and one 10.80.1.0/24 public subnet in one AZ, after checking overlap with client VPNs and existing networks. Attach one internet gateway and a default internet route. Both nodes get an auto-assigned public IPv4 for downloads and SSH; all cluster communication uses their private addresses. No NAT gateway or interface endpoint is part of this design.

The implementation uses one dedicated node security group attached only to these two lab nodes. Allow only these inbound paths, using its self-reference for node traffic:

| Destination | Port/protocol | Allowed source |
| --- | --- | --- |
| Both nodes | TCP 22 | Operator's current public IPv4 /32 only; key authentication |
| Both nodes | TCP 6443 | Dedicated node security group only; administration through SSH tunnel |
| Both nodes | UDP 8472 | Dedicated node security group only, for Flannel VXLAN |
| Both nodes | TCP 10250 | Dedicated node security group only, for metrics/kubelet paths |

Allow outbound traffic initially for package/image downloads and normal return traffic. Retain Kubernetes ingress NetworkPolicies. Do not expose PostgreSQL 5432, AMQP 5672, broker management 15672, Grafana, Prometheus, NodePorts, or Kubernetes API to the internet. Flannel VXLAN encapsulates private node traffic and does not encrypt it.

Run kubectl on the server over SSH initially. Bind kubectl port-forwards to guest loopback, then forward local browser ports through SSH. For example, after `kubectl -n timesheet-lab port-forward service/frontend 8080:80` runs on the server, tunnel local 8080 to server 127.0.0.1:8080. Keep the frontend/API data path inside that encrypted administrative tunnel. Public web exposure would require a separate TLS/access/cost design.

Enforce IMDSv2. The application does not call AWS APIs and needs no instance credentials; omit an instance profile and prevent pod access to metadata. Keep IMDS response hop limit 1 unless a later reviewed host/container integration needs otherwise. Keep SSH private keys, kubeconfig, K3s join tokens, JWT signing key, and independently generated DB/broker passwords outside Git and out of user JWTs. SSM access with a least-privilege instance profile is an alternative to price/review if SSH becomes unsuitable.

## Storage, placement, and reliability

Use encrypted EBS roots with the default AWS-managed EBS key and no customer-managed key. Configure the infrastructure node's local-path provisioner on its EBS-backed filesystem; the existing 2 GiB PostgreSQL and 1 GiB RabbitMQ PVC requests share the root volume rather than creating additional EBS volumes. Monitor real disk consumption: local-path requests are not disk quotas. Record root DeleteOnTermination behavior explicitly before launch.

Label nodes `lab-role=infrastructure` and `lab-role=compute` before binding PVCs. Pin data services, API, publisher, frontend, monitoring, and KEDA to infrastructure; workers to compute. Separate EC2 static-one/static-two/autoscale overlays now implement this, including migration/monitoring placement and metadata-blocking egress; use the [EC2 runbook](../infra/aws/README.md). The old two-vm overlay remains available and includes autoscaling; do not use it for fixed tests.

Keep the single backend package/image with separate API/publisher/worker processes. Preserve PostgreSQL transactional outbox acceptance, publisher confirms, manual ACK after result commit, task-ID uniqueness, immutable snapshots, bounded retries, and user isolation. A worker replica is a consumer pod, not another EC2 node. KEDA changes pods only; there is no VM autoscaling group in this plan.

EBS/local-path supports pod/process restart and stop/start on the same instance/disk. It is not database/broker replication, automatic volume migration, a backup, or multi-AZ availability. One K3s server uses its own SQLite control-plane datastore, distinct from application PostgreSQL. Node replacement/termination and AZ failure can require manual recovery or lose data. Export SQL/results/configuration and raw evidence before teardown. A snapshot/backup extension must be separately costed and explicitly retained or deleted.

## Deployment sequence after scope and cost agreement

1. Confirm course acceptance if EC2 is to replace the approved primary target. Recheck plan/credits, AWS Settings Region and Billing, service eligibility, quota, price validity, operator /32, key ownership, and available hours. Agree a maximum duration, gross usage allowance, and cleanup/retention decision. No launch occurs merely because this document exists.
2. Review the implemented [EC2 template/bootstrap](../infra/aws/README.md) and placement overlays; pin AMI/images/install artifacts. Tag every new resource with project, owner, and planned expiry. Keep a manifest of created IDs so cleanup cannot touch unrelated resources. Local checks and the initial change-set validation passed; see progress for actual execution.
3. Provision the dedicated network and infrastructure node first. Validate Ubuntu, time synchronization, disks, memory, CPU steal, networking, and private SSH. Install checksum-verified K3s at the selected version, explicitly setting private node/advertise IP, actual primary interface, and certificate SANs. Disable unused Traefik/ServiceLB if using tunnels only. Verify node readiness and system pods before application work.
4. Transfer a tracked source archive and checksummed application image archive; import into containerd. Generate independent secrets. Create namespace and stateful services, run migrations to completion, then start application roles. Verify signup/login/ownership, both CSV modes, immutable snapshots, and successful accepted-to-completed flow. This single-node smoke stage is not final comparison evidence.
5. Add the compute agent in the same AZ at the same K3s version, using private IPs and a protected join token. Import images there too. Apply static placement; validate cross-node DNS, ClusterIP/AMQP/SQL connections, actual VXLAN path, and allowed/denied NetworkPolicy connections. Pin stateful workloads before the first PVC binding.
6. Apply monitoring placement and validate targets/cAdvisor/kube-state-metrics on both nodes. Install pinned KEDA/chart on infrastructure, check CRDs, webhook, external-metrics API, broker management reachability, and all three component resource limits. Do not enable its ScaledObject during fixed trials.
7. Run isolated real PostgreSQL/RabbitMQ integration tests in a dedicated test database/queue, then the three required experiment conditions and automatic scaling. Export evidence before stopping anything. Record actual running/storage/address hours and compare later billing with this estimate.
8. Stop both instances outside approved sessions to reduce compute/address time, keeping the same node identity/PVC data; recheck new public IPs, readiness, disk mounts, services and clocks on each start. Both disks continue accruing storage usage while stopped. End the seven-day retention window with explicit keep-or-delete disposition.

## Measurement validity

M7i-flex is Free-plan eligible and preserves x86 image compatibility, but it is not fixed-performance compute. AWS documents a 40% baseline and up to full CPU performance 95% of a 24-hour window; sustained CPU demand can reduce throughput. The current two workers each have a 500m CPU limit, so CPU-heavy comparisons can exceed the compute node's baseline when both run. Do not promise linear scaling or treat a nominal vCPU count as a constant entitlement.

Use short calibrated trials, fixed image/input/limits, randomized condition order, at least three repetitions, and record CPU steal, throttling, memory, actual CPU-seconds, queue/outbox depth, desired/ready replicas and completion timestamps. Preserve slow/failed trials and explain exclusions. Check the load generator and infrastructure node are not the bottleneck. A deliberate sleep demonstrates concurrency, not CPU throughput.

For a study requiring sustained CPU comparisons, fixed-performance EC2 such as m7i.large is preferable but was not Free-tier eligible in this inspection. It requires a separate plan/eligibility/cost decision; do not silently upgrade or substitute it. Cloud VM placement does not establish distinct physical hosts. This lab has a single AZ, control plane, database and broker and makes no HA claim.

Follow [EVALUATION.md](EVALUATION.md): fixed 1 vs fixed 2 on identical workload; broker unavailable while API accepts into the outbox; worker crash after commit before ACK; then KEDA 1-2 with target five ready+unacknowledged messages and 60-second HPA downscale stabilization. Remove the ScaledObject and confirm its owned HPA is absent before fixed trials. Keep accepted IDs, unique results/checksums, attempts/redelivery and recovery timestamps. Results remain pending actual deployment.

## Cleanup and cost control

The dedicated stack and two instances now exist. After verification, choose whether to keep the lab stopped temporarily or delete it after evidence collection. Stop both instances at handoff to reduce unattended compute/address use unless the user explicitly chooses an active demo session. A calendar/duration agreement and manual checks are not an automated dollar cutoff. Verify the installed two-hour systemd stop timers; they do not delete storage after seven days.

For final cleanup, first export and verify evidence and any intentionally retained data. Discover only the tagged resource manifest, then terminate the two lab instances and verify their EBS volumes' deletion or intentional retention. Release any unexpectedly allocated Elastic IPs, delete only lab snapshots/volumes after the retention decision, and remove lab network interfaces, security groups, route tables, subnet, internet gateway and VPC in dependency order. Preserve the pre-existing default VPC and all VirtualBox assets. Re-inventory the selected Region and review AWS Settings Billing later for delayed charges. No destructive cleanup command has been executed.

## Sources and reproducibility

- [AWS new-experience supported services](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html).
- [AWS spend-limit behavior and Paid-plan requirement](https://docs.aws.amazon.com/accounts/latest/reference/create-spend-limit.html).
- [EC2 Free Tier instance/AMI eligibility](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html).
- [EC2 fixed, burstable, and Flex performance](https://docs.aws.amazon.com/ec2/latest/instancetypes/instance-types.html).
- [K3s requirements and private firewall paths](https://docs.k3s.io/installation/requirements).
- [K3s 1.36 release pins](https://docs.k3s.io/release-notes/v1.36.X).
- [KEDA 2.21 compatibility](https://keda.sh/docs/2.21/operate/cluster/) and [chart metadata](https://raw.githubusercontent.com/kedacore/charts/main/keda/Chart.yaml).

AWS inspection used MCP `run_script` with read-only STS, Free Tier, Budgets, EC2 and Service Quotas APIs. Pricing uses the official `estimating-aws-workload-costs` skill's retrieved enumeration/validation/report scripts. Local helper code, catalogs and scratch output are under ignored `artifacts/aws-planning/`; no credentials are saved there or committed. Preserve sanitized pricing inputs/output alongside the completed report so the chosen period and assumptions can be reviewed.

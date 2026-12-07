# Fresh three-node AWS demo

Approved December 6, 2026: up to USD 25 of credits for the replacement lab in
us-east-2, staying on the Free plan. Profile: timesheet-lab. The user accepted
20 running hours per VM and seven days of disk storage, stopping between sessions
and deleting the demo resources afterward. The allowance is an operator
stop/review threshold; it is not an AWS-enforced dollar cutoff. The official
window estimate and its unpriced KMS line are in [Gate 8 review](GATE8_REVIEW.md).

## Scope and separation

| Role | Fixed VM type | CPU / memory | Encrypted gp3 root |
| --- | --- | --- | --- |
| Infrastructure/server | m7i-flex.large | 2 vCPU / 8 GiB | 40 GiB |
| Compute agent 1 | m7i-flex.large | 2 vCPU / 8 GiB | 20 GiB |
| Compute agent 2 | m7i-flex.large | 2 vCPU / 8 GiB | 20 GiB |

Four worker pods request 2 vCPUs combined across the two compute nodes. Live
KEDA acceptance observed all four Ready and return to one on December 7;
actual configuration, samples and remaining evaluation work are in PROGRESS.md.
This setup has one control plane, PostgreSQL instance and RabbitMQ instance;
it makes no high-availability claim. M7i-flex CPU behavior remains an evaluation
limitation. Worker scaling changes pods within these three fixed VMs.

Use the separate [rebuild template](../infra/aws/rebuild.yaml), proposed stack
timesheet-demo-20261206, one AZ, dedicated 10.81.0.0/16 VPC and 10.81.1.0/24
subnet. Do not apply it as an UPDATE to the old stack. The original
infra/aws/lab.yaml remains unchanged for the retained two-node lab. Do not peer
the networks. Check client/VPN route compatibility before access.

Each VM has an auto-assigned public IPv4 for outbound downloads and operator SSH.
Ingress SSH is restricted to the current operator /32. K3s 6443, VXLAN UDP 8472
and kubelet 10250 are restricted to the new node security group. Browser and
operator interfaces use SSH tunnels. No NAT gateway, Elastic IP, load balancer,
EKS, managed database, ECR, paid telemetry or instance role is added. IMDSv2
and hop limit 1 are retained because application pods need no metadata access.

The template installs the same two-hour systemd shutdown timer per boot and
instance-initiated shutdown stops the VM. This does not enforce cumulative
20-hour usage, dollar spending or disk deletion. Verify actual timer behavior
after launch. The ExpiresOn tag is a manual cleanup deadline, not automation.

## Provisioning record

The pinned Canonical Ubuntu 24.04 amd64 AMI ami-0b01ed713590ef077 was rechecked:
available, x86_64, FreeTierEligible=true, Canonical owner 099720109477, root
/dev/sda1. The eligible-type/quota checks and all three regional AZ offerings
are recorded in progress; offerings do not reserve capacity.

The template passes cfn-lint 1.61.0, five shared lab.guard rules and three
rebuild.guard rules. AWS ValidateTemplate accepted its structure. Bash syntax
validation passed. The user created the review change set on December 6. It is
CREATE_COMPLETE/AVAILABLE with 16 Add actions, exactly three EC2 instances and no
VALIDATION_ERROR events returned by scoped DescribeEvents. AWS's stored planned
template matches the reviewed local file. The user executed that exact plan;
the stack is now CREATE_COMPLETE and all three VMs are running. The user has
confirmed all three EC2 checks healthy on every node. SSH public host keys have
been verified against EC2 console fingerprints and saved in the dedicated local
known_hosts file. The user connected with strict checking and verified all three
guest timers enabled and active, scheduled for December 6 at 22:05:16 UTC.
Kubernetes/application bootstrap and initial acceptance are now complete; use
[CLOUD_DEMO.md](CLOUD_DEMO.md) for the current operator commands. The original
addresses below are first-launch history. Public addresses change on stop/start;
PROGRESS.md and the ignored connection record contain the current session facts.

An ignored local artifacts/aws-rebuild-20261206/parameters.json contains the
operator's current public IPv4 /32, the existing dedicated ED25519 public key,
us-east-2a, the rechecked AMI and planned December 13 cleanup tag. No private key
is copied. Refresh the operator /32 if the laptop network/VPN changes. If launch
is delayed, review the cleanup date against the agreed seven-day window.

The presenter created the reviewed plan with this command from the repository root:

```powershell
aws cloudformation create-change-set `
  --stack-name timesheet-demo-20261206 `
  --change-set-name review-three-nodes-20261206 `
  --change-set-type CREATE `
  --template-body file://infra/aws/rebuild.yaml `
  --parameters file://artifacts/aws-rebuild-20261206/parameters.json `
  --profile timesheet-lab `
  --region us-east-2 `
  --no-cli-pager
```

This creates a plan and REVIEW_IN_PROGRESS stack metadata. It does not launch
VMs. DescribeChangeSet and DescribeEvents were inspected using the returned Id.
All actions are Add, with exactly Infrastructure, ComputeOne and ComputeTwo as
EC2 instances. The user executed the exact reviewed change-set ARN ending
db36362f-87d8-479e-9d36-b7c6418a6079 and stack creation completed. Finish all
EC2 health checks before attempting SSH/bootstrap. No IAM capability is needed. Default CloudTrail
event history has limited retention; no dedicated trail was returned in the
read-only inventory, so durable audit retention is not configured. Do not add
paid logging services implicitly.

## Bootstrap after launch

First host-key verification is complete for the three recorded instance IDs.
Use the dedicated ignored artifacts/aws-rebuild-20261206/known_hosts file with
StrictHostKeyChecking=yes. The original operator key remains in its original
private location. From the repository root, inspect the infrastructure timer:

```powershell
ssh -i .\artifacts\aws-planning\operator-key `
  -o "UserKnownHostsFile=artifacts/aws-rebuild-20261206/known_hosts" `
  -o StrictHostKeyChecking=yes `
  ubuntu@3.135.197.170 `
  "sudo systemctl status lab-session-stop.timer --no-pager"
```

The command should show an active waiting timer and scheduled trigger, then
return to PowerShell. The user has verified this on all three nodes. Verify
each node's timer again after a new boot and before a prolonged session.
Refresh public addresses after stop/start and bind them only to the already
authenticated host keys for the same instance IDs. The Windows ssh-keyscan tool
reported an unsupported KEX method on first inspection; Git's bundled scanner
successfully negotiated and matched the console fingerprints. No SSH algorithms
or server configuration were weakened.

The next presenter step transfers the reviewed bootstrap script to the three
fresh VMs. Its checked local source is 3,446 bytes, uses Unix line endings and
has SHA-256 7f9c60e0483524d8acc6f31520c433a46565cf874aef181e3179e6ce9c50caf0.
The fourth node-name argument is present in this local committed version.

```powershell
foreach ($nodeAddress in @("3.135.197.170", "3.147.128.132", "3.131.37.27")) {
  scp -i .\artifacts\aws-planning\operator-key `
    -o "UserKnownHostsFile=artifacts/aws-rebuild-20261206/known_hosts" `
    -o StrictHostKeyChecking=yes `
    .\infra\aws\bootstrap-node.sh `
    "ubuntu@${nodeAddress}:/home/ubuntu/bootstrap-node.sh"

  if ($LASTEXITCODE -ne 0) { throw "Bootstrap copy failed for $nodeAddress" }
}
```

This stages the script without executing it. Install the infrastructure/server
first, then deliver its join token privately and add the two uniquely named
compute agents. Source/image delivery is separate from cluster bootstrap.

Verify the three EC2 identities, Ubuntu/host fingerprints and status checks.
Use strict SSH host-key verification and refresh addresses from actual instance
IDs after stop/start. Install pinned K3s v1.36.6+k3s1 through the checked-in
bootstrap script. The fourth argument supplies a unique Kubernetes node name;
the common lab-role label still selects the compute pool.

```sh
# On infrastructure, using its actual private IPv4:
sudo bash bootstrap-node.sh infrastructure INFRA_PRIVATE_IP

# On compute 1, after securely installing the protected join-token file:
sudo bash bootstrap-node.sh compute COMPUTE_1_PRIVATE_IP INFRA_PRIVATE_IP timesheet-compute-1

# On compute 2, with its own protected token file:
sudo bash bootstrap-node.sh compute COMPUTE_2_PRIVATE_IP INFRA_PRIVATE_IP timesheet-compute-2
```

Keep join tokens, kubeconfigs and runtime secrets private. Both agents share
lab-role=compute but have different node identities. Verify all three nodes
Ready before application deployment. The bootstrap keeps its historical default
name when the fourth argument is omitted and refuses to replace a different
existing node configuration; this change is not being applied to old nodes.

Deploy the frozen Gate 7 release with the new demo overlays and controller,
using [release packaging](RELEASE.md) and [Kubernetes demo design](DEMO_KUBERNETES.md).
Import the verified image archive on all three nodes; git clone alone supplies
source/configuration, not the tested image bundle. Remote operator adapters,
private credential delivery and live rollout/readiness acceptance remain Gate 9
work. The old deploy-application.py/ec2-static-one path installs the historical
demo and must not be used as the new application's acceptance path.

## Retirement and cleanup

The user accepted fresh bot fixtures and retiring the old cluster without a
required legacy migration/restore. Keep collected local evidence. The old
database and December 3 raw remote evidence remain unarchived and will be lost
if their roots are deleted. The two old instances remain stopped; no termination
has occurred. Review exact IDs and teardown order before acting.

Both templates retain instances on stack deletion/replacement. Explicit EC2
termination deletes the encrypted root disks. For the new lab, export and
checksum new evidence before teardown, terminate only the three recorded new
instance IDs, verify their root deletion, then remove only that dedicated stack's
network. For the old lab, scope retirement to stack timesheet-lab-ec2-20261201
and its two recorded instance/root IDs in PROGRESS.md. Preserve the default VPC,
unrelated resources, retained local labs and their evidence.

Record actual launch/stop times, cumulative hours, remaining credits, volume
inventory and cleanup outcome. Stop before the allowance/scope would be exceeded
and review any extension explicitly. No Paid-plan upgrade is authorized.

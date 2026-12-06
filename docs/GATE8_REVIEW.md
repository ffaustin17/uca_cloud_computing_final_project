# Gate 8 local preparation and pending cloud review

## December 6 superseding decisions

AWS access is now restored through CLI 2.43.3 and timesheet-lab in us-east-2.
The Free plan is ACTIVE with user-verified USD 118.369888 credits; the applied
Standard On-Demand quota is 16 vCPUs. m7i-flex.large is listed eligible and
offered in all three regional AZs. The two original instances remain stopped,
with their encrypted 40+20 GiB gp3 roots attached and DeleteOnTermination=true.
No owned snapshots or allocated Elastic IPs were returned in the live inventory.

The proposed replacement is three m7i-flex.large nodes: infrastructure/server
plus two compute/agents, encrypted 40+20+20 GiB gp3 roots. The user accepted
20 running hours per node and seven days of disk storage for estimation. Official
pricing succeeded below; the user approved a USD 25 replacement credit allowance
on December 6. Deployment proceeds one step at a time in chat. This allowance is an operator stop/review
threshold, not an AWS-enforced dollar cutoff. Stop between sessions; preserve a
two-hour guest shutdown guard per boot; remove demo resources after the agreed
seven-day window. Use one AZ, private node traffic and operator SSH tunnels.

The user explicitly prefers a fresh disposable deployment with newly seeded
data and accepts retiring the old cluster. **Legacy migration, a remote archive
session and legacy restore verification are no longer replacement prerequisites.**
Already collected local evidence remains preserved. The December 3 raw remote
evidence and actual old database have not been archived; termination would lose
those roots. The archive sequence and older proposals below are historical
preparation, available if preservation is separately requested. These decisions
supersede their former mandatory gate/retirement conditions. See PROGRESS.md for
current execution and pending scope approval. No cloud resource has been changed.

## December 6 official estimate

The following report is copied verbatim from the official render_report.py.
Despite the script's fixed monthly label, the supplied usage is the seven-day
December window: three VMs at 20 hours each, 80 GiB new storage for 168 hours,
and zero/two/seven days of legacy 60 GiB storage overlap (Low/Mid/High).
December storage is prorated against 744 hours. Internet egress is assumed at
1/5/20 GiB; no credit deduction or tax calculation is included. KMS is explicitly
unpriced in the report. The user subsequently approved the USD 25 allowance;
this changes the spending bound, not the estimate inputs or result.

> The most likely bill is about $8.25/month, with a plausible range of $7.58 - $10.37.
>
> Top cost drivers:
> 1. AmazonEC2: $7.50 (91%)
> 2. AWSDataTransfer: $0.45 (5%)
> 3. AmazonVPC: $0.30 (4%)
>
> Monthly cost estimate (public on-demand rates, us-east-2)
>
> | Service | Low | Mid | High | % of total |
> |---|---|---|---|---|
> | AmazonEC2 | $7.19 | $7.50 | $8.27 | 91% |
> | AWSDataTransfer | $0.09 | $0.45 | $1.80 | 5% |
> | AmazonVPC | $0.30 | $0.30 | $0.30 | 4% |
> | **Total** | **$7.58** | **$8.25** | **$10.37** | **100%** |
>
> Not included in the total:
> - awskms / us-east-2-KMS-Requests: the pricing API returned $0 for usage the Price List charges for, so no cost
>
> Saved this estimate as cost-estimate-request-20261206-134301.json and cost-estimate-priced-20261206-134301.json.
> Each line's usage, cost and assumption is in cost-estimate-priced-20261206-134301.json.

Seven selected usage lines passed the official validator. Catalog enumeration
succeeded using isolated boto3 1.44.19 with botocore[crt] for the login provider.
Private requests, catalog, raw inventory and priced report remain ignored under
artifacts/aws-cost-20261206/. No provisioning or deletion occurred.

## December 4 historical preparation

Updated December 4, 2026, America/Chicago. Local preparation is complete;
**Gate 8 remains open**. The user explicitly chose to leave AWS access pending.
No instance, volume, stack, billing setting or project plan was changed. The
frozen [Gate 7 release](GATE7_RESULTS.md) remains gate7-r4 from 5b17763.

## Verified locally

The two existing cloud-evidence archives match their recorded hashes:

| Local archive | SHA-256 | Latest member, UTC |
| --- | --- | --- |
| artifacts/aws-planning/ec2-evidence.tar.gz | `e86170ad71f2643cb898f76c3c3c1f4641b838ecdc08d2bcb6782668b4807610` | December 1, 07:53:43 |
| artifacts/demo/evidence-20261201-023829.tar.gz | `818ce33e3f57208b2b9a5caba83be06b981b8949ca0f2b3dc2083ff1e632b7fd` | December 1, 08:37:37 |

Neither has December 3 rehearsal paths or a database dump. The pasted recovery
and fixed-one/fixed-two/automatic summaries remain useful leads for finding the
remote files; their raw remote evidence still needs collection.

New [PostgreSQL capture](../tools/archive_postgres.py) uses one read-only
repeatable-read transaction and pg_export_snapshot. pg_dump imports the same
snapshot while the exporting transaction remains open. The manifest records all
application-table counts, schema, pending work/outbox/flags, stored CSV checksum
validity, canonical data fingerprint and dump checksum. This gives a consistent
backup even when another connection commits changes during capture.

The [local rehearsal](../tools/rehearse_archive.py) restored the known Gate 7
backup into a new owned PostgreSQL 17.7 container, committed a job change after
snapshot export, then restored the captured dump into a second disposable
database. The restored data matched the earlier snapshot exactly, including
thirteen valid CSV results and schema 0001. Data fingerprint:
`21b968443e86cce745affca3a476c227bf7384571b8f8915a95457408b8405bd`.
This verifies the mechanism using a local copy; it does not verify an old-cloud
backup. No source lab container was started or modified. Two local attempts
passed and their containers are stopped with volumes retained.

Eleven new unit tests pass, covering traversal/drive/link/collision/size rejection,
checksum mismatch before extraction, valid extraction, invalid stored CSV checksums
and refusal to write an accepted manifest after a dump failure. The
[tar verifier](../tools/verify_archive.py) checks an independently recorded SHA-256
before optional extraction into a fresh directory. Private outputs stay under
ignored artifacts/gate8-20261204/.

To repeat the real local rehearsal from the project root:

```powershell
backend/.venv/Scripts/python.exe tools/rehearse_archive.py --release-bundle artifacts/gate7-20261204/r4/bundle --source-deployment artifacts/gate7-20261204/install-a --output artifacts/gate8-20261204/repeated
backend/.venv/Scripts/python.exe -m pytest backend/tests/test_archive.py -q
```

The rehearsal uses only the recorded private backup file. It starts an isolated
container with no host database port, mutates only its disposable copy and stops
that exact container afterward. Existing application volumes remain intact.

## Access and exact legacy scope

The profile selects us-east-2. The installed CLI is 2.26.1; its older service
model lacks get-account-plan-state and it cannot use this login_session profile.
The current proxy SDK, boto3 1.44.3, returned LoginRefreshRequired on the identity
check. Cached access metadata expired December 1 at 17:53:39 UTC. No sign-in or
CLI update was performed. Public knowledge tools remain usable anonymously.

| Role | Historical identity | Fresh verification still needed |
| --- | --- | --- |
| Stack | timesheet-lab-ec2-20261201 | status, resources and retention behavior |
| Infrastructure | i-0816a6bf79eb85242 | state, addresses, root volume ID, tags and timer |
| Compute | i-0c50f15363d05f7c2 | state, root volume ID and tags |
| Storage | historically encrypted 40 + 20 GiB gp3 roots | exact attachments, deletion flags, snapshots/retained disks |

The original allowance was USD 20 of credits and 40 running hours per old node,
with seven-day storage retention and a recorded December 8 cleanup date. These
are historical scope records. Current usage, credits, Free/Paid plan, quotas and
resource states have not been reverified. No additional allowance is inferred.

## Prepared remote archive sequence

Execution waits for restored AWS access and the recorded scope check. This is
the concrete sequence for the next authorized session:

1. Refresh identity, current plan/credits, dated usage, exact tagged stack,
   instance/volume attachments, deletion flags and current public addresses.
   Keep the default VPC and unrelated resources outside the scope.
2. Propose an infrastructure-only archive session capped at thirty minutes.
   Keep compute stopped if its actual state allows that. Confirm the remaining
   original allowance/hours before starting anything. Preserve the existing
   guest shutdown timer and verify it after boot.
3. Rebind only the original authenticated infrastructure SSH host key to its new
   address in a separate private known_hosts file. Keep StrictHostKeyChecking=yes.
   Verify /var/lib/cloud/data/instance-id matches the recorded infrastructure ID.
   No replacement key, public application port or new security-group rule is needed.
4. Transfer the reviewed capture script into a fresh private staging directory.
   After PostgreSQL is ready, run as the operator on infrastructure:

   ```sh
   sudo python3 /home/ubuntu/gate8-stage/archive_postgres.py --expected-instance-id i-0816a6bf79eb85242 --output /home/ubuntu/ec2-evidence/gate8-postgres-UNIQUE_STAMP
   ```

5. Record queue Ready/unacknowledged/dead-letter counts and deployment/PVC/image
   identities without exporting Kubernetes Secret values. Require zero unfinished
   work, unpublished intents and armed flags for a clean retirement baseline.
   If work remains, preserve the snapshot and resolve it under the old scope
   before retirement. Avoid resetting scenarios or modifying old application data.
6. Archive the complete ec2-evidence tree, including December 3 rehearsals and the
   new database dump/manifest. Keep the archive in an operator-private directory,
   set restrictive permissions and obtain its remote SHA-256. Download it and
   compare the local hash before extraction. Do not delete the remote originals.
7. Use verify_archive.py with the independently obtained checksum. Check the
   December 3 recovery/fixed/automatic summaries and their saved raw samples,
   actual accepted IDs/results, and new database manifest. A checksum alone does
   not establish that the required files are present.
8. Restore the actual legacy dump into a new isolated local PostgreSQL instance
   and compare schema, all table counts, data fingerprint and every stored result
   checksum against its capture manifest. The local Gate 7 rehearsal cannot
   substitute for this legacy-data restore.
9. Stop the instance started for this session and verify its stopped state and
   unchanged volume attachments. Keep local and remote private copies until the
   scope/retention decision is reviewed.

Infrastructure-only archive capture does not require a fully Ready two-node
demo. Existing database/evidence live on infrastructure. Record any missing
compute-node log availability rather than manufacturing observations. Fresh
cluster configuration and versioned images can regenerate the replacement
control plane; the application database and historical evidence are preserved.

## Replacement candidates for review

Four frozen worker requests total 2 vCPU and 384 MiB; limits total 2 vCPU and
1,024 MiB. A two-vCPU worker VM leaves no nominal CPU headroom at that allocation.
The infrastructure application requests are 0.7 vCPU and 1,232 MiB before KEDA
and host overhead. These come from the actual Gate 7 manifest validation. Keep
per-worker limits equal across comparisons and budget for node services, KEDA,
rollouts, storage and observed allocation rather than CPU limits alone.

| Candidate | Infrastructure | Worker pool | New root storage | Review consequence |
| --- | --- | --- | --- | --- |
| Two VMs | m7i-flex.large: 2 vCPU / 8 GiB, 40 GiB root | c7i.xlarge: 4 vCPU / 8 GiB, 20 GiB root | 60 GiB | preserves intended VM split; compute eligibility/plan decision required |
| Three VMs | m7i-flex.large: 2 vCPU / 8 GiB, 40 GiB root | two m7i-flex.large nodes: 4 vCPU / 16 GiB combined, 20 GiB root each | 80 GiB | evaluate if retaining the Free plan; extra node, address, image import and scheduling considerations |

AWS's current public [Free Tier instance list](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html)
includes m7i-flex.large and c7i-flex.large, but does not mark c7i.xlarge or Flex
xlarge sizes. The proposed c7i.xlarge is 4 vCPU / 8 GiB in the official
[compute specifications](https://docs.aws.amazon.com/ec2/latest/instancetypes/co.html);
m7i-flex.large is 2 vCPU / 8 GiB in the [general-purpose specifications](https://docs.aws.amazon.com/ec2/latest/instancetypes/gp.html).
This motivates the second candidate. Actual plan restrictions, us-east-2
offerings, quota, AMI compatibility and launch permission still require live checks.
No Paid upgrade, topology choice or infrastructure change is approved here.

Both keep Linux/amd64 images, one AZ, private node traffic and operator tunnels.
The three-node candidate changes worker placement across a pool; Gate 9 would
have to verify scheduling and resource accounting across both nodes. Flex CPU
behavior must remain part of interpreting measured cloud performance. Any
deployment-artifact change requires a new reviewed release; r4 is unchanged.

The machine-readable [review worksheet](aws/gate8-review.json) proposes twenty
running hours per new node and seven days of storage as an unapproved planning
envelope. Scripted capacity totals are saved locally. The two/three-node cases
therefore imply 40/60 proposed new instance-hours respectively. Include existing
old-disk overlap until replacement acceptance, in-use public IPv4 hours, gp3
storage throughout stopped periods, internet egress and applicable encryption
usage. The old allowance and previous elapsed hours are part of the same review.

No dollar estimate was produced. Public On-Demand pricing remains the selected
basis. After live access and topology/envelope review, resolve current service
codes/billing lines and use the retrieved estimating skill's official validation
and report scripts. The previous Pricing Calculator DataUnavailableException is
historical; do not assume it has recovered or substitute guessed prices. NAT,
load balancers, EKS, managed databases, ECR, object-storage backups and paid
telemetry are outside this proposal.

## Data, retirement and completion decision

Proposed data disposition: retain and restore-verify the legacy database privately;
seed new versioned Alice/Bob/Charlie histories in the replacement lab. Preserve
the old users/results in the offline backup rather than mixing historical runs
into the new presentation baseline. This disposition remains reviewable.

Retirement follows verified remote archives, the actual legacy restore, exact
resource inventory, reviewed spending/retention scope and replacement acceptance.
Old root volumes have DeleteOnTermination enabled in the recorded template;
instances have Retain policies. Deleting the stack is not a shortcut to removing
those retained instances. No termination/deletion was executed. Keep the old
stack stopped while it is needed, account for retained storage and review the
December 8 retention boundary explicitly if the schedule changes.

Gate 8 closes only after those live checks, preservation evidence and the user's
concrete resource/cost/retirement decision. Gate 9 provisioning has not started.

# Live demo from this laptop

Use this laptop and its existing private SSH key. The application runs on the two existing EC2 nodes; the laptop only provides browser access and operator commands. No Docker, local database, local Kubernetes installation, npm install or image rebuild is needed to present. Run PowerShell commands from `C:\dev\projects\uca_cloud_computing_final_project`.

This demonstrates **reliability and elasticity in event-driven document generation**, using timesheets. The central story is API acceptance -> immutable snapshot and transactional outbox -> RabbitMQ -> independently scalable workers -> atomic result persistence -> manual ACK. It is at-least-once delivery with idempotent persistence. Two workers are two pods on the same compute VM; this lab has one database, broker and control plane, without node-loss high availability.

The [verified rehearsal results](LIVE_DEMO_RESULTS.md) contain three passing runs per scenario/mode and the actual fixed-worker comparison table to show during the presentation. The retained nodes were restarted for the December 1 happy-path demonstration. Check current instance state and public addresses before connecting; the latest running/network checkpoint is in PROGRESS.md.

## Quick happy-path connection from AWS console to PowerShell

1. Open EC2 in **us-east-2 (Ohio)**. Verify the recorded infrastructure and compute instances below are Running with passing checks. If stopped, start those same two instances. Copy their current Public IPv4 addresses from their Details tabs.
2. Select infrastructure, open **Security**, follow security group `sg-01ff29eeba4868d77`, then **Inbound rules > Edit inbound rules**. Update the existing **SSH / TCP 22** rule to **My IP**, or the laptop's current public IPv4 with `/32`. Save rules and preserve the internal cluster rules. Both nodes use this group. A network change requires repeating this step.
3. In PowerShell, change to this repository and run Configure with the current instance addresses, then Status using the commands in section 1. Continue when `ready` is true and the printed shutdown deadlines cover the presentation.
4. The isolated happy-path login is in ignored `artifacts/demo/happy-path-live-20261201.json`. Before starting Serve, copy its password privately with `(Get-Content .\artifacts\demo\happy-path-live-20261201.json -Raw | ConvertFrom-Json).password | Set-Clipboard`. Read its username from the same file. Keep these credentials out of projected output.
5. Run `.\tools\demo.ps1 -Action Serve` and leave that PowerShell window open. After **Browser forwarding ready**, open http://127.0.0.1:18080 and sign in with the prepared login.
6. Open **Timesheets**, set **From 2026-11-01 / Through 2026-11-30**, select **Acme Corporation**, keep **Separate timesheets**, then **Generate timesheets**. Wait for completion and **Download**. The seeded entry is November 2, 09:00-17:00, producing an eight-hour CSV row. Empty Studio is available as an optional empty-output example.
7. After presenting, close Serve with Ctrl+C and stop both instances in EC2. Retain the disks per the existing agreement. The guest timers remain active; inspect their actual deadlines with Status.

If SSH times out after changing Wi-Fi, refresh the SSH `/32` before retrying. If the venue blocks outbound TCP 22, use an available hotspot, refresh My IP again, and reconnect. If ports are occupied, inspect/close the previous Serve session before starting another. The presentation account and its data survive a dropped tunnel; browser reload requires signing in again.

## Schedule for December 1, 2026, Conway, Arkansas

Conway uses America/Chicago (Central Standard Time today). The presentation starts between **10:50 a.m. and 12:05 p.m.** and lasts approximately 10–15 minutes.

1. Rehearse now, export evidence, then stop both nodes before sleeping.
2. **Around 10:30 a.m. Central**, start both existing nodes. Their automatic shutdown occurs two hours after each boot, approximately 12:30 p.m. Confirm the actual deadlines with Status. They should extend beyond your expected presentation finish, preferably with at least ten minutes of margin.
3. Rehearse on the presentation network, finish before 10:50, and keep the Serve terminal open. Do not run a full morning rehearsal hours early and assume the nodes stay up until noon.
4. Stop both nodes after the presentation. Retain disks through the agreed seven-day window; planned cleanup is December 8. Stopped storage continues using credits.

The timer uses `OnBootSec=2h`: restarting the timer service does **not** grant another two hours. Do not disable it or rebuild/redeploy the cluster before presenting. If your presentation slips beyond the verified deadline, finish any work, stop/start both nodes deliberately, refresh addresses and repeat readiness checks within the existing authorized usage allowance.

## 1. Start the existing lab

In the [AWS EC2 console](https://us-east-2.console.aws.amazon.com/ec2/home?region=us-east-2#Instances:), select **us-east-2 (Ohio)**, open **Instances**, and identify exactly these two instances:

| Role | Instance ID |
| --- | --- |
| Infrastructure: database, broker, API, frontend, monitoring, control plane | `i-0816a6bf79eb85242` |
| Compute: worker pods | `i-0c50f15363d05f7c2` |

Select both -> **Instance state > Start instance**. Wait for both Running and status checks passing. Copy each instance's **current Public IPv4 address** from its details. Stop/start changes these addresses; old CloudFormation outputs and yesterday's addresses are unsuitable.

In PowerShell, replace the two placeholder values with those current addresses:

```powershell
Set-Location C:\dev\projects\uca_cloud_computing_final_project
.\tools\demo.ps1 -Action Configure -InfrastructureAddress INFRA_PUBLIC_IP -ComputeAddress COMPUTE_PUBLIC_IP
.\tools\demo.ps1 -Action Sync
.\tools\demo.ps1 -Action Status
```

Configure rebinds the original authenticated host keys to the new addresses. It does not bypass host verification or create replacement keys. Sync updates only the operator Python helpers. Existing images, secrets, jobs, entries and results remain intact.

Status must show `"ready": true`, all checks true, two Ready nodes, two Bound PVCs, healthy deployments/stateful services, one worker, no autoscaler/test delay and no unfinished work. It prints the infrastructure shutdown in Central time and the compute timer separately. Cold startup can take several minutes; retry Status after 30 seconds if services are still starting. The default twenty-minute check is a minimum, **not** confirmation that the deadline covers your entire presentation slot.

If a previous helper was interrupted, wait for its cleanup to finish, then run:

```powershell
.\tools\demo.ps1 -Action Reset
.\tools\demo.ps1 -Action Status
```

Reset restores the broker, removes the lab autoscaler/test delay, returns to one worker and waits for readiness/work to drain. It preserves accounts, entries, results, volumes and evidence. Do not delete PVCs, regenerate secrets, purge the queue or reinstall K3s.

## 2. Check the presentation network

The EC2 security group allows SSH only from the operator's public IPv4 `/32`. Campus Wi-Fi may have a different outward-facing address than home Wi-Fi. Obtain your current public IPv4 from [AWS's IP check](https://checkip.amazonaws.com/), then in EC2 edit the lab security group's existing **SSH TCP 22** source to that exact address with `/32`. Group: `sg-01ff29eeba4868d77`. Preserve the group's internal cluster rules. Do not open application, database, broker, monitoring or Kubernetes ports publicly.

Test this at the venue before your slot. If campus networking blocks outbound SSH, test your laptop's personal hotspot, update the SSH `/32` to the hotspot's current address, and rerun Status. Keep the original dedicated SSH key private. No AWS access key is required by the helper.

## 3. Open the browser and leave the tunnel running

In **Terminal A**:

```powershell
.\tools\demo.ps1 -Action Serve
```

Wait for `Browser forwarding ready`. Keep that terminal open throughout the demo. Open these tabs:

| Tab | Address |
| --- | --- |
| Timesheet application | http://127.0.0.1:18080 |
| Grafana | http://127.0.0.1:13000 |
| Prometheus | http://127.0.0.1:19090 |

Before screen sharing, use **Terminal B** to copy the Grafana password privately:

```powershell
.\tools\demo.ps1 -Action CopyGrafanaPassword
```

Sign in to Grafana as `admin`, paste the clipboard password, then clear the clipboard (`Set-Clipboard -Value ''`). Open **Timesheet Lab - Reliability and Elasticity** (direct path `/d/timesheet-lab/timesheet-lab-reliability-and-elasticity`), choose **Last 15 minutes**, and enable a short refresh interval. Never display Kubernetes Secrets, private keys or raw KEDA error logs; those logs can include broker URL credentials.

If Serve reports an occupied port, close the older Serve session with Ctrl+C and retry. Do not run two Serve sessions. If a connection drops, restore network/allowlist, rerun Status, then reconnect Serve. Browser access depends on this laptop's tunnel; these URLs are not public links.

For an optional placement/control-plane view, open a third PowerShell terminal, run `.\tools\demo.ps1 -Action Shell`, then use these read-only commands on the infrastructure node:

```sh
sudo /usr/local/bin/k3s kubectl get nodes -o wide
sudo /usr/local/bin/k3s kubectl -n timesheet-lab get pods -o wide
sudo /usr/local/bin/k3s kubectl -n timesheet-lab get deployment worker --watch
```

Show that worker pods run on compute and other services run on infrastructure. Ctrl+C ends the watch; `exit` leaves SSH. This operator shell is separate from the application's JWT permissions.

## 4. Present the application workflow (about three minutes)

1. In the application, select **Create an account**. Use a unique username such as `presentation-dec1-a`, a syntactically valid email and a password you can re-enter. Use timezone **America/Chicago** to match this laptop in Conway. Signup signs you in. Entry forms use the browser's timezone (shown above the fields); report calendar boundaries use the account's timezone. Keep credentials out of projected terminals.
2. In **Jobs**, add `Acme Corporation`, `Burger King` and `Empty Studio`. A job means employment/work relationship, not a queued processing task.
3. Open **Time entries**, choose Acme, select **Add time**, enter November 2, 2026, 09:00–17:00, and save. Confirm **8.00 h**. Leave Empty Studio empty.
4. Open **Timesheets**. Choose From `2026-11-01`, Through `2026-11-30`. Select Acme and Empty Studio, leaving Burger King unselected.
5. Keep separate output selected and click **Generate timesheets**. Show two completed files, including **Completed — no entries** for Empty Studio. Download Acme's CSV. Explain one request produced two independent tasks; a selected empty job intentionally produces a header-only CSV.
6. Select **Consolidated timesheet** and generate again. Show one additional file containing the selected jobs' rows. Explain this mode creates one processing task.
7. Explain that inputs were snapshotted at acceptance. Later edits do not alter already accepted exports; ownership is enforced by the API. Browser refresh requires signing in again because the token is memory-only. Reuse your account/data when repeating this manual workflow; generation creates new export requests without replacing earlier results.

## 5. Run the technical scenarios (one at a time in Terminal B)

The browser remains available while helpers use separate private ports. Do not generate other exports during measurements. Each helper creates its own isolated application account and fresh evidence directory; its requests intentionally do not appear in your presentation user's history. Use terminal PASS output and Grafana for those requests.

### Worker and broker recovery

```powershell
.\tools\demo.ps1 -Action Recovery
```

Expect visible stages: task accepted/armed -> real worker crash after commit/before ACK -> restart/redelivery -> **one checksum-correct result**. Then RabbitMQ is stopped -> API remains ready -> **three durable outbox intents** -> broker restored -> all three results verified. Final JSON must contain `"passed": true` and `"restore_requests_succeeded": true`. Allow approximately one minute, depending on pod startup.

Narration: “An HTTP acceptance survives broker unavailability because its publish intent is committed in PostgreSQL. A worker crash between commit and ACK causes redelivery; the task's uniqueness constraint prevents a second saved artifact.” This is a deliberate fault, not an application crash requiring manual repair.

### One versus two workers

```powershell
.\tools\demo.ps1 -Action FixedOne
.\tools\demo.ps1 -Action FixedTwo
```

Each uses four empty jobs, ten separate-mode requests, forty tasks and a disclosed **two-second delay per task**. One worker should take roughly eighty seconds of processing; two roughly forty, plus admission/other overhead. Use the actual `completion_seconds` and `throughput_tasks_per_second` in each summary. These are synthetic latency/concurrency measurements, **not CPU-bound CSV throughput or AWS cost savings**. The fixed-two run returns to one worker afterward.

For a 10–15 minute presentation, show the saved repeated comparison table and run the automatic scenario live. Run both fixed modes live only if your slot permits; together they add roughly 2–3 minutes. The comparison workload and interpretation must be disclosed either way.

### Queue-driven automatic allocation

```powershell
.\tools\demo.ps1 -Action Scaling
```

Same forty tasks and synthetic delay. Watch ready queue messages, unacknowledged messages and worker replicas in Grafana. Expect **one -> two -> one worker pods**, with all forty downloaded artifacts checksum-checked. The downscale stabilization intentionally adds waiting after the work finishes; use that interval to explain the controller. Allow roughly 2–3 minutes. The compute VM count remains one throughout.

The configured RabbitMQ HTTP scaler includes ready and unacknowledged messages, targets **five outstanding messages per worker**, and bounds capacity to one–two pods. Scale-up has no stabilization window; scale-down has a **60-second stabilization window**. Consumer prefetch is one. These settings explain the observed backlog, delayed scale-out and waiting period before scale-in.

The helper removes its ScaledObject/HPA and delay, restores one worker and waits for readiness before reporting success. Kubernetes and image builds are not needed between repetitions.

## 6. Repeat rehearsals and verify the baseline

You can run Recovery, FixedOne, FixedTwo and Scaling repeatedly in any sequence, **sequentially**. Each starts from idle fixed allocation, uses unique data/evidence and verifies its own results. A lock rejects overlapping helper/reset mutations. An error does not count as a passing run; preserve its evidence, inspect the message, then Reset and Status before retrying.

```powershell
.\tools\demo.ps1 -Action Status
.\tools\demo.ps1 -Action Recovery
.\tools\demo.ps1 -Action Scaling
.\tools\demo.ps1 -Action Status
.\tools\demo.ps1 -Action Export
```

Ctrl+C/interruption requests best-effort cleanup. A forced process kill, lost operator host or EC2 shutdown can interrupt it; reconnect, Reset, then Status rather than assuming cleanup completed. Keep both node deadlines comfortably outside the entire rehearsal. Successful repeated runs leave zero unfinished tasks/outbox intents and retain all completed results. Data accumulates intentionally; this small lab's rehearsals do not reset the application database.

Evidence is stored on infrastructure under `/home/ubuntu/ec2-evidence/rehearsals/<type>-<UTC>-<unique>/`. Export downloads all EC2 evidence into this laptop's ignored `artifacts/demo/evidence-*.tar.gz` and compares its SHA-256 against the remote archive. Keep this local copy and the browser screenshots as a network-outage fallback. Prometheus has limited ephemeral retention; export before shutting down. Summaries/raw samples are preferable to claiming an unobserved live result.

A ready-to-copy offline backup is saved on this laptop at `artifacts/demo/presentation-backup-20261201.zip`: this guide, the measured comparison table, rehearsal summaries, desktop/mobile screenshots and an actual sample CSV. It contains no SSH private key. You can open these files without starting AWS; offline evidence should be identified as recorded evidence during the talk.

## 7. Suggested 10–15 minute presentation order

| Time | Demonstration / explanation |
| --- | --- |
| 0:00–2:00 | Problem, two-node placement and snapshot/outbox/broker/ACK flow |
| 2:00–5:00 | Jobs, time entry, selected separate output, empty result, consolidated output |
| 5:00–6:30 | Recovery helper: real worker crash and broker outage |
| 6:30–8:00 | Recorded repeated fixed-one/fixed-two measurements and workload disclosure |
| 8:00–11:00 | Automatic 1->2->1 run with Grafana; explain queue trigger and stabilization |
| 11:00–13:00 | Persistence, user/operator isolation, single-node failure limits, questions |

Allow variation in cloud/network startup. A passing rehearsal provides evidence, not a guarantee of AWS/venue availability. Have the exported evidence and guide locally before leaving home. Course approval of EC2 as the primary evaluation environment remains unconfirmed; describe that accurately if asked.

## 8. Finish and leave the lab stopped

1. Finish the helper, run Status, then Export.
2. Ctrl+C in Terminal A to close the browser forwards.
3. In EC2 us-east-2 select the same two instance IDs -> **Instance state > Stop instance**. Confirm both **Stopped**. Do not choose Terminate.
4. Retained EBS storage still consumes credits; the approved allowance is $20 of credits with no Paid-plan upgrade. The two-hour timer is a session safeguard, not a hard dollar cutoff or scheduled December 8 deletion.

## Another computer, if necessary

Use another **trusted Windows computer** with PowerShell and OpenSSH, the repository, and securely transferred dedicated private key plus original authenticated `artifacts/aws-planning/known_hosts`. Those ignored files are deliberately absent from Git. Preserve private-key ACL restrictions and rerun Configure on that computer so local absolute paths are correct. Update the SSH `/32` to that computer's outward-facing address, then follow Status/Serve. Do not email or commit the key, disable host verification, or use a public/shared machine. No arbitrary computer/browser can access this private deployment without establishing trusted access first. This existing laptop is the tested presentation path.

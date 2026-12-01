# Progress and handoff

Updated: 2026-12-01 (America/Chicago). Read PROJECT_SPEC.md for accepted intent; this file records actual execution.

## Current milestone

Working Docker prototype at `C:/dev/projects/uca_cloud_computing_final_project`, branch `main`. Design foundation `014860f`, backend `fb29845`, typed API `58035c3`, frontend `848cab1`; subsequent focused commits add tools/telemetry, browser checks and deployment/runbooks. No remote configured. The user authorized optional EC2 deployment within USD 20 of credits: the dedicated stack is created and two-node K3s bootstrap is underway. No application cloud workload or quantitative results are claimed at this checkpoint. The official dollar estimate remains blocked by Pricing Calculator data availability. See the latest checkpoint and AWS_DEPLOYMENT_PLAN.md.

## Verified environment

- Git commit identity already configured for Fabrice Faustin; do not replace it.
- Windows Python 3.13 and uv available; Node v24.15.0 / npm 11.12.1 available.
- Docker engine 27.4.0 reachable outside the restricted command sandbox; no containers were running when checked.
- Host: 15.88 GiB usable RAM, 4 physical cores/8 logical processors. Guest reports Ubuntu 26.04.1 LTS (os-release VERSION_ID inconsistency is recorded below); private SSH and K3s v1.37.2+k3s1 are verified.
- Current saved VM settings: CSCI4335-VM01, 4096 MiB RAM, 2 vCPUs, NAT + host-only Adapter 2. Existing classroom port forwards are preserved. User rebooted and verified both nproc and Kubernetes node capacity report 2 CPUs, at private IP 192.168.56.10. Subsequent diagnostics showed recurring NotReady transitions and guest-wide soft lockups; current VM state is not reverified. The preceding Aborted shutdown status remains unexplained.
- Project location is outside the initial chat writable roots, so filesystem/Git/Docker operations may require tool escalation. The user explicitly requested this location and authorized local incremental commits.

## Milestones

- [x] Read course PDFs, proposal diagram, teacher feedback; agree architecture and functional semantics.
- [x] Initialize Git before implementation.
- [x] Capture durable specification, architecture, documentation policy, and agent/handoff instructions.
- [x] Shared backend models/migrations, immutable snapshots, auth and HTTP contracts.
- [x] Publisher confirms/retries and worker persistence/ACK/recovery, including actual process crash/restart.
- [x] Three-view frontend and export progress/downloads, including desktop/mobile browser workflow check.
- [x] Compose run path and meaningful real-service integration checks.
- [x] K3s manifests, monitoring dashboard, scenario/evidence tools (configuration rendered; NOT cluster-deployed).
- [x] Live AWS MCP, plan/credit/budget inspection, regional eligibility/quota checks, and two-node EC2 deployment design with validated usage inputs.
- [ ] Dollar estimate: official Pricing Calculator helper returned DataUnavailableException; no cost estimate produced.
- [ ] Actual VirtualBox deployment, repeated experiments, results/report/presentation.
- [ ] Optional real cloud deployment after budget/scope agreement.

## Next actions

1. User subsequently requested deployment and explicitly authorized up to USD 20 of credits on the Free plan, retaining the selected two-node/40-hours-each/seven-day scope (see latest checkpoint). Proceed within that authorization; the official estimate still fails with DataUnavailableException. Do not upgrade the plan, expand scope, or describe the allowance/shutdown timer as an automatic dollar cap. Monitor credits and running hours; preserve raw billing/operation evidence.
2. Preserve the existing local assets: guest source is ~/timesheet-lab at Windows commit f233113, image transfer/checksums/containerd import are complete, and Windows remains the authoritative Git checkout. The local VM is an unstable fallback; do not resume deploying into it unless the user chooses that path.
3. Review docs/AWS_DEPLOYMENT_PLAN.md after pricing succeeds: user selected two m7i-flex.large nodes, encrypted 40+20 GiB gp3, two auto-assigned public IPv4s, SSH/tunnels, 40 running hours per node over seven days, and BEFORE_DISCOUNTS. These are estimate inputs only. Confirm instructor acceptance before making EC2 the primary course environment; agree a gross usage allowance, expiry and keep/delete decision before launch. Infrastructure and EC2 placement overlays have not been implemented or provisioned.
4. In the chosen deployment, validate pod/service DNS, private underlay/VXLAN, persistent storage recovery, NetworkPolicy, resource use and observability. No cross-node traffic has been tested; AWS VPC/EBS behavior is still a plan.
5. Planned new EC2 cluster pins are K3s v1.36.6+k3s1 and KEDA chart/app 2.21.1, within KEDA 2.21's published tested Kubernetes 1.34-1.36 range. Recheck exact artifacts/checksums before installing. Existing classroom K3s 1.37.2 is preserved. Account for Flex CPU performance limits when interpreting throughput.
6. Calibrate workload and perform at least 3 fixed-1/fixed-2 trials plus recovery/scaling experiments with raw evidence. Current workload CLI supports one burst plus observation tail; schedule/implement the second burst at a fixed offset before claiming that experiment automated.
7. Produce the final implemented diagram, report, slides and live-demo script. Optional AWS still requires cost/scope/access agreement before provisioning.
## Evidence and limitations

- Backend: `uv sync --extra dev` resolved/locked 41 packages; `ruff check .` passes.
- `TEST_DATABASE_URL=.../timesheet_test`, `TEST_AMQP_URL=...`, `python -m pytest -q --tb=short`: **8 passed**, including 6 real PostgreSQL integration tests; RabbitMQ confirm/redelivery test uses a real broker. Disposable test DB is separate from application DB.
- Covered ownership/all-or-nothing selection, range clipping, edit-resistant snapshots, empty files, consolidated task count, concurrent duplicate persistence, publication failure retention, broker redelivery after result commit, and validation; two pure tests cover DST/CSV determinism.
- Integration services: PostgreSQL 17.7 and RabbitMQ 4.2.1 on Docker Desktop, Compose project `timesheet-lab`. These are development checks, not VirtualBox/K3s results.
- Initial sandbox network failures were resolved by running localhost integration checks with permitted tool escalation. Dependency warnings include Pika BlockingConnection deprecation and Starlette/httpx test client deprecation; APIs currently work, but review before upgrading to future major versions. Alembic configuration warning corrected.
- Frontend: TypeScript/Vite build passes after source formatting. `npx playwright test --reporter=line`: **1 browser workflow passed**, exercising signup, 3 jobs, one entry, selected subset (excluding another job), empty CSV, download, consolidated export; desktop/mobile screenshots visually inspected. Uses isolated headless Edge on Windows.
- Both Docker images build. Full Compose stack starts with migrations/API health sequencing. Three-request smoke burst completed and all 3 downloads matched deterministic snapshot rendering byte-for-byte. Raw smoke runs under `artifacts/runs/`; one interrupted earlier run is retained, not treated as success. Smoke timing is not class evaluation evidence.
- `python tools/verify_recovery.py`: **passed**. Actual worker exited 86 after result commit, Compose restarted it, real broker delivery had redelivered=true, one result remained with matching checksum. Broker stopped; API accepted 3 requests and stayed ready, all 3 intents remained pending; after broker restart all completed with matching checksums. Raw summary/log in `artifacts/recovery/`.
- `kubectl kustomize` base, static-two/autoscale/two-vm and monitoring render locally. Prometheus v3.2.1 promtool `check config --syntax-only` passes. Full offline check correctly cannot validate cluster service-account files; no cluster scrape/RBAC/network-policy behavior is verified. Queue dashboards use RabbitMQ per-object metrics filtered to exports (excluding DLQ/test queues), and publisher gauges are role-filtered.
- `tools/generate_openapi.py --check` passes; checked-in typed OpenAPI at docs/api/openapi.json. Local Markdown links checked and resolve. Root/backend/tools Ruff checks pass.
- No Kubernetes deployment, repeated scaling trials, report, presentation, or AWS experiment yet. Do not present expected outcomes as measurements.

## Runtime and handoff details

- When Compose is running, the local app is at http://127.0.0.1:8080 and API docs at http://127.0.0.1:8000/docs. Currently no Docker containers are running. The seeded disposable account is demo with default LAB_PASSWORD from tools/README.md. Browser test accounts are separate.
- `.env` contains the generated local JWT secret and is ignored by Git. Do not overwrite it casually. Compose lab-only DB/broker account is lab/lab, loopback-bound. No cloud credentials were requested or stored.
- Docker project is `timesheet-lab`; its containers are stopped during guided VM integration to conserve host memory. Raw runtime artifacts are ignored by Git and retained in the project directory. Named volumes are retained.
- Tools/local environments were initially built in the chat workspace staging area because of the project-root sandbox boundary, then synchronized into the requested repository. Staging `.venv` and node_modules are intentionally NOT copied; use uv sync/npm ci in the actual checkout for host-side development. Docker execution does not depend on those host environments.
- Important remaining prototype limits: no immediate JWT revocation; memory-only browser session; bounded inputs/no job-entry pagination; one producer may limit offered load; metrics storage ephemeral; permanent task failures have no user retry action yet; local-path storage and single DB/broker/control plane are not HA. See contracts/evaluation for exact semantics.

## Guided VirtualBox integration preflight - 2026-11-30

The user requests a step-by-step guided workflow: they perform setup actions, the assistant occasionally confirms UI state with computer use and requests guest command output as needed. Do not autonomously start/reconfigure VMs or proceed through multiple setup steps. Give one next action and wait for the user's report.

Read-only preflight confirmed VirtualBox 7.2.16, exactly one registered VM (CSCI4335-VM01), and none running. Visual inspection confirms powered-off state, 4096 MiB RAM, NAT, and two attached disks (20 GiB + 5 GiB); two disks do not mean two VMs. VBoxManage reports Intel i7-8650U, 4 physical cores/8 logical processors, hardware virtualization and nested paging supported. Nested hardware virtualization is not reported; K3s containers do not require a nested hypervisor.

Ubuntu installer found at C:/Users/fabri/Software/Disk Images/Linux/ubuntu-26.04.1-desktop-amd64.iso (about 6.04 GiB). SHA-256 601e30fbf5d97759367c632e2c33630665039b7e2158fd068403da3ccf1bda1f matches Ubuntu's published SHA256SUMS. Existing guest's installed OS release remains unverified.

Host has 15.88 GiB usable RAM, about 1.9-2.1 GiB currently available, and about 94.8 GiB free disk space. All six Docker development containers are still running. Immediate next user action: quit Docker Desktop completely to release its resource allocation, then recheck available RAM before booting a VM. Do not delete images/volumes or alter the classroom VM. No VM configuration was changed during this preflight.

## Guest inspection and clipboard attempt - 2026-11-30

After quitting Docker Desktop, host available RAM increased to 7.67 GiB; a smaller vmmemWSL process remained (~767 MiB). User booted the existing VM and logged in. Visual guest checks show containerd.service and k3s.service running, existing CNI/flannel interfaces, and about 8.8 GiB free on the 20 GiB root disk. Existing Kubernetes workloads/resources have not yet been inventoried.

Guest /etc/os-release reports PRETTY_NAME Ubuntu 26.04.1 LTS and resolute, but VERSION_ID visibly remains 25.04; verify this inconsistency before any OS upgrade or repository changes. Apt package candidates came from resolute. VBoxControl was initially unavailable and no VBoxClient process was found; session type was Wayland. User installed virtualbox-guest-utils and virtualbox-guest-x11 7.2.6-dfsg-4 via apt and logged out/in; installation completed, but shared clipboard still did not work.

User explicitly chose to stop clipboard troubleshooting and proceed with visual computer-use checks. Do not resume that detour unless requested. User runs guest commands manually; assistant reads visible output. Next: read-only node/version, all-namespace pod and resource inventory, then choose an isolated project deployment plan that preserves classroom workloads. No Kubernetes resources have been changed yet.

## Existing K3s inventory - 2026-11-30

Visual guest inventory confirmed node cloud-vm Ready/control-plane, K3s v1.37.2+k3s1 (f6973cb8), Go go1.26.10, internal NAT address 10.0.2.15. Current all-namespace pods are K3s system components; helm installer jobs are Completed and active system pods are ready. This is not a full audit of non-Kubernetes applications or inactive lab manifests.

No Kubernetes PVCs are present. Listed services: default/kubernetes (443), kube-system/kube-dns, metrics-server, and Traefik LoadBalancer at 10.0.2.15 with 80:31112/TCP and 443:31496/TCP. Guest free -h showed about 3.3 GiB total, 1.7 GiB used, 1.5 GiB available, no swap. Previously observed root disk has about 8.8 GiB available.

KEDA 2.21's published tested range is Kubernetes 1.34-1.36 (https://keda.sh/docs/2.21/operate/cluster/). This existing 1.37 cluster is outside that tested range; do not describe it as vendor-tested compatibility. Version 2.22 documentation is currently unreleased. Preserve the installed K3s; core fixed-worker/recovery deployment can proceed independently, but automatic-scaling installation requires deliberate compatibility validation or a separately chosen matching cluster. No downgrade or cluster reinstall is authorized by this inventory.

Next guided action: user normally shuts down Ubuntu, then take an offline pre-project snapshot before private-network/CPU configuration changes. Snapshot has not been taken yet. No Kubernetes resources have been changed. VirtualBox display scale was set to 150% to make terminal output legible; clipboard troubleshooting remains abandoned.

## Pre-project snapshot verified - 2026-11-30

User normally shut down the VM and created snapshot **Before Final Cloud Project** (actual name differs from the suggested Before-Cloud-Project). Computer-use inspection verified it under Lab4-Before-Change, with Current State below it and VM Powered Off. Do not restore/delete either snapshot as part of ordinary setup.

Read-only host inventory found existing VirtualBox Host-Only Ethernet Adapter at 192.168.56.1/24, link Up. Its VirtualBox DHCP server is enabled at 192.168.56.100 with pool 192.168.56.101-254. The host adapter's own DHCP flag is Disabled because its .1 address is static; this does not mean the VirtualBox DHCP server is disabled.

Next user-guided step: leave Adapter 1 as NAT; enable Adapter 2 as Host-only Adapter attached to VirtualBox Host-Only Ethernet Adapter, Cable Connected. This attachment has NOT yet been confirmed. Keep VM powered off until settings are verified. Stable guest/private node addresses and K3s interface selection will be configured later.

## Private interface configured and reachable - 2026-11-30

User enabled Adapter 2 as Host-only Adapter on VirtualBox Host-Only Ethernet Adapter, with cable connected; Adapter 1 remains NAT. Saved configuration and UI were verified. Manager briefly reported Aborted with no established cause (last log ended PoweredOff); a user startup attempt then succeeded normally. No rollback or reinstall occurred.

Guest interface mapping: enp0s3 = NAT 10.0.2.15/24; enp0s8 = host-only. Initial DHCP address was 192.168.56.101, reachable from Windows. Its NetworkManager profile is **Wired connection 1** (not Wired connection 2). User persistently modified this profile to manual IPv4 192.168.56.10/24, empty gateway/DNS, ipv4.never-default yes, and activated it. Visual inspection verified .10 and the NAT default route via 10.0.2.2/enp0s3; Windows ping to .10 succeeded (0-1 ms).

K3s node/advertise/Flannel interface selection has NOT yet been changed; do not assume Kubernetes is already using the private underlay. Current node registration previously showed NAT .15. Before joining another VM, explicitly inspect and configure that boundary while preserving existing config/secrets.

TCP 22 on the initial DHCP address was not accepting connections during a host check; SSH installation/service/firewall state is not established. Next guided step is read-only `systemctl status ssh --no-pager` inside Ubuntu, then prepare private SSH/SCP for repository/image transfer as needed. Continue user-operated guest commands with visual verification.

## Private SSH connection established - 2026-11-30

User installed openssh-server 1:10.2p1-2ubuntu3.8 from Ubuntu resolute-updates after ssh.service was initially absent. Installation output completed; host TCP check to 192.168.56.10:22 succeeded. Ubuntu created ssh.socket/service/key-generation units.

VM ED25519 public host-key fingerprint was read visually from `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` and independently matched over the private link: SHA256:4yQDU5h3Qn41+yVPKP4ScBRiQER82WxmXHyTZL8/KaA. Native Windows ssh-keyscan hit an unsupported sntrup key-exchange path; Git's installed ssh-keyscan succeeded. Native Windows ssh.exe itself successfully negotiated curve25519-sha256 and presented the matching key in an authentication-disabled diagnostic; no scanner workaround is needed in the ordinary login command.

User manually connected from Windows PowerShell with `ssh ffaustin@192.168.56.10` and reports successful login. Commands pasted into that SSH session execute inside Ubuntu; host clipboard now supports sharing text output. Authentication remains user-operated; no user password or private SSH key was collected. Continue step-by-step guidance, with visual checks when useful.

Next: inspect current node address and /etc/rancher/k3s configuration-file inventory without revealing kubeconfig contents/tokens; then deliberately pin node/advertise/Flannel networking to .10/enp0s8. This pinning has NOT been done. Repository/image transfer and any project Kubernetes deployment remain pending.

## K3s private-address checkpoint passed - 2026-11-30

User created /etc/rancher/k3s/config.yaml with node-ip/advertise-address 192.168.56.10, flannel-iface enp0s8 and tls-san .10, then restarted k3s. Initial node read still showed NAT .15; later checks confirmed k3s active/running, cloud-vm Ready with InternalIP 192.168.56.10, and all active system pods healthy (Helm install jobs Completed). Service activation reported 2026-12-01 04:18:42 UTC (2026-11-30 evening America/Chicago). No override removal or cluster object deletion was needed. Exact reason for the initial stale read was not established.

The verified settings are now versioned in infra/k3s/server.yaml, explained in infra/k3s/README.md. Node address update and healthy pods are observed evidence; cross-node VXLAN, remote authenticated Kubernetes API and application networking still need validation. Current hardware remains 1 vCPU/4096 MiB; next guided resource step is raising only vCPUs to 2 while powered off. No project application resources or second VM exist yet.

## Image export and saved CPU allocation - 2026-11-30

User increased the existing VM to 2 vCPUs and retained 4096 MiB RAM; read-only VBoxManage confirms these settings and the stopped state (reported Aborted). Guest CPU capacity/startup after the change is not verified yet. Do not assume the shutdown cause has been diagnosed.

With the VM stopped, user started Docker Desktop. Engine 27.4.0 is reachable and docker ps lists no running containers. Existing linux/amd64 images timesheet-lab/backend:0.1.0 and timesheet-lab/frontend:0.1.0 were exported without rebuilding to artifacts/timesheet-images.tar (126827520 bytes). Archive manifest contains both expected tags. SHA-256: 19ff3540748158a8a80c8624197646699e9267b6d643b633b3ba68ed2f289cf8. Image IDs and archive metadata are in ignored artifacts/timesheet-images.metadata.json. This is a host export, not a successful K3s import or deployment.

Next user action: quit Docker Desktop completely, then start the existing VM and reconnect via SSH. Verify 2 CPUs, node Ready/private address and system pods before source/archive transfer. Do not boot a second VM or deploy workloads as part of this checkpoint.

## Post-CPU-change guest verification - 2026-11-30

After Docker Desktop exited, Windows had 8.99 GiB available out of 15.88 GiB; Docker Desktop/backend processes were absent and a smaller vmmemWSL remained around 629 MiB. User booted the existing VM and reconnected over private SSH.

User-supplied guest output confirms nproc = 2 and Kubernetes node capacity = 2 CPUs. Node cloud-vm is Ready with InternalIP 192.168.56.10, K3s v1.37.2+k3s1. All active kube-system pods are ready/Running; existing Helm installer jobs are Completed. Restart counts increased after this reboot; no failed pod is shown. Guest memory: 3.3 GiB total, 1.6 GiB used, 1.7 GiB available, no swap. Low completely free memory (151 MiB) alone is not memory pressure because cache is reclaimable.

The next guided operation is Windows-to-guest SCP of a git archive of tracked source plus artifacts/timesheet-images.tar. Source packaging excludes local .env, Git history, raw evidence and host dependencies. Windows remains the authoritative Git checkout. Transfer/import/application deployment are not verified yet. Preserve existing guest files and perform extraction into a dedicated project directory after inspecting the transfer.

## Transfer/import passed; node stability under investigation - 2026-11-30

User copied timesheet-source.tar, timesheet-images.tar and timesheet-SHA256SUMS over private SCP. Both checksums verified OK. Root disk: 20G total, 10G used, 8.6G available. Source extracted into ~/timesheet-lab with --keep-old-files; images imported using sudo k3s ctr images import. Both printed digests match the Windows image export (backend ba2519339a0b23d3863229eddf14d1aa1f5054676c1e54f11ef2359fe1f1647f; frontend 776917e81aae0a03a70021076b8dbb643e11bf9fd3bd61e57186b11f8e39a8f1). Import took 133.2 seconds. No application deployment has been performed.

Guest output confirms local-path default StorageClass: rancher.io/local-path, Delete reclaim policy, WaitForFirstConsumer binding, expansion disabled. Node is schedulable with no taints, capacity/allocatable 2 CPUs and 3480360Ki memory; existing system pod requests 200m CPU/140Mi RAM. No memory/disk/PID pressure reported. These requests are scheduler accounting, not actual whole-VM consumption. Local-path storage remains tied to this VM/disk.

Despite a Ready snapshot, node events show repeated recent Ready/NotReady transitions. K3s journal at 05:36, 05:39, 05:41 and 05:44 UTC repeatedly reports container runtime is down, same-node remotedialer TCP timeouts, and missed controller heartbeats. Metrics API endpoint/503 errors follow. systemctl reports active since 05:25:21 UTC and NRestarts=0; this does not prove containerd crashed. Guest uptime 19 minutes, load averages 1.01/1.55/1.24.

Read-only host VBox log confirms NEM/Windows Hyper-V backend, reduced-performance warning, and timer catch-up failures with lag about 252, 66, 112, 104 and 126 seconds. Saved CPU execution cap is 100%, 2 vCPUs/4096 MiB, effective paravirtualization provider KVM. Host sample: 5948 MiB available, PagesInputPerSec=0, CPU 16%. These are instantaneous samples, not proof of the conditions during each outage. VM timing/scheduling is a strong lead, not a proven Hyper-V root cause. Do not disable Hyper-V/Windows security features or reinstall K3s from this evidence alone. Oracle documents potential Hyper-V coexistence performance issues: https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/Troubleshooting.html .

Next guided diagnostics: short vmstat sample, K3s containerd log tail (/var/lib/rancher/k3s/agent/containerd/containerd.log per https://docs.k3s.io/faq), and kernel clock/watchdog/hang/OOM/suspend messages. Project namespace/secrets/workloads, second VM and monitoring remain pending. Windows documentation now advances beyond the transferred f233113 source; synchronize later without overwriting guest secrets or prior lab files.

## Guest-wide soft lockups confirmed - 2026-11-30

User-provided vmstat sample shows roughly 84-100% busy CPUs in interval rows, often 54-70% system CPU, with 5-24 runnable tasks on 2 vCPUs. The first vmstat row is an average since boot, not an interval sample. Swap si/so are zero (swap is disabled); IO wait is generally 0-3%. This shows guest scheduling/CPU pressure during the sample, but cannot by itself identify its source.

Kernel output reports CPU#0 soft lockups at 05:26, 05:28, 05:33, 05:36, 05:44, 05:49 and 05:51 UTC; examples are 25, 38, 219, 60, 117, 252 and 48 seconds. Clocksource long-readout intervals and RCU starvation warnings also appear. systemd-resolved/logind/udevd/journald/oomd/snapd have watchdog failures around 05:49:51 UTC. An oomd watchdog failure is not evidence that an out-of-memory kill occurred. This extends beyond Kubernetes and rules out treating metrics-server errors as the sole issue. Source on soft lockup detection: https://docs.kernel.org/admin-guide/lockup-watchdogs.html .

Containerd tail primarily shows startup and image-import events, plus canceled metrics collection/inactive-stream errors around 05:49. No fatal containerd crash/restart is established by this tail. Imported image names are correctly docker.io/timesheet-lab/backend:0.1.0 and frontend:0.1.0.

Proposed next controlled test is temporary CPU reversal from 2 to 1 after user-operated shutdown, keeping RAM, disks, private networking and K3s configuration unchanged. Two-vCPU setup was the most recent configuration change before this boot; that timing is a testable hypothesis, not proof. Do not claim the earlier one-vCPU environment had a long verified stability baseline. If the test resolves instability, choose a deliberate path back to the required deployment capacity rather than silently using an under-capacity node. No host Hyper-V/security setting has been modified. No application resources have been deployed. The user remains in charge of VM lifecycle/configuration through the step-by-step workflow.


## AWS Agent Toolkit setup - 2026-12-01

User requested the official setup at https://raw.githubusercontent.com/aws/agent-toolkit-for-aws/refs/heads/main/setup-instructions/setup.md for the new AWS experience, selected Region us-east-2. User chose profile timesheet-lab and guidance High. AWS project display name is Future Unicorn; it is distinct from the local profile name. Do not ask for AWS passwords, access keys or tokens. User completed the browser login and project selection; aws login exited 0 and STS get-caller-identity succeeded under this profile. No credentials, numerical AWS project ID or principal ARN are committed here.

PowerShell and uv were already present. AWS CLI 2.43.0 was installed per-user using the official signed PowerShell installer, with MSI signature verification enabled. New executable: C:/Users/fabri/AppData/Local/Programs/Amazon/AWSCLIV2/aws.exe. Existing Program Files AWS CLI 2.26.1/default profile were preserved. Current Codex process PATH still resolves the older executable; use the explicit new path for toolkit/login commands. PATH has not been reordered or the old CLI uninstalled. Future automatic updater hooks need the correct new CLI/profile available before being trusted/enabled.

The official configure agent-toolkit --yes --region us-east-1 --profile timesheet-lab completed successfully from this repository. It detected Codex and Claude Code, installed 27 default AWS skills into ~/.agents/skills and ~/.claude/skills, and added aws-mcp to ~/.codex/config.toml and ~/.claude.json. Both new server entries retain their generated command/args and now have AWS_MCP_PROXY_PROFILES=timesheet-lab; other entries are preserved. Timestamped configuration backups are beside each original, outside Git. The toolkit uses us-east-1 independently of the selected application Region us-east-2. No application resource placement in us-east-1 is approved by that service requirement.

Verification: list-available-skills returned a valid catalog with 135 skills. First attempt hit Windows charmap encoding of U+2192; retry with PYTHONIOENCODING=utf-8, PYTHONUTF8=1 and UTF-8 console output succeeded. Local catalog/installer/rules staging is in the chat workspace aws-toolkit-setup/, not in the repository. These are setup evidence, not project performance results.

Official new-experience rules are appended under stable markers in AGENTS.md and CLAUDE.md, preserving project instructions and recording selected Region/profile/High guidance. Installer also created session-start updater hooks. Codex installer explicitly says its updater hook is inactive until manually trusted via /hooks; do not enable it automatically. This thread does not yet expose the newly configured AWS MCP tools; a fresh agent session is the next step, and live MCP tool invocation is not yet claimed verified. To add another AWS project later, authenticate a separate profile and add it to the space-separated AWS_MCP_PROXY_PROFILES list rather than replacing this profile.

No EC2, EBS, VPC, registry, paid service, IAM role/policy, budget or spend-limit resource was created by this setup. AWS plan/credits/spend limit, service eligibility and a concrete deployment estimate still need inspection/agreement. Instructor acceptance of EC2 as the final primary environment is not established. Preserve the existing VirtualBox snapshot/disks and transferred source/images; do not undo them merely because an AWS path is being prepared.

## AWS MCP connection verification - 2026-12-01

Read AGENTS.md, PROJECT_SPEC.md, full PROGRESS.md, ARCHITECTURE.md, deployment/evaluation documentation and affected manifests before edits. Working tree was clean at start, main at 503a9b5. Official AWS tools became available during discovery. MCP search_documentation(topic=agent_skills)/retrieve_skill loaded compute, billing and estimating guidance; MCP run_script successfully executed STS GetCallerIdentity, Free Tier, Budgets, regional EC2 and Service Quotas reads, with success entries in api_calls. This verifies live MCP access beyond the previous CLI/catalog checkpoint. No identity ARN, numerical project ID, credential or token is committed.

## AWS plan and spending-limit inspection - 2026-12-01

GetAccountPlanState returned FREE/ACTIVE, USD 100.00 remaining credits and expiration 2027-06-01T06:05:53.607Z. GetFreeTierUsage returned an empty list; this is not a full bill or proof of zero accrued charges. DescribeBudgets succeeded with no budgets returned. AWS documents AWS Settings project spend limits as a Paid-plan feature; no custom monthly stopping limit is evidenced for this Free-plan project. Credits, alerts and a spend limit are distinct. AWS Settings Billing UI was not inspected. No plan upgrade, budget/limit, notification, Cost Explorer enrollment or billing change was made. Confirm Region in AWS Settings > View all projects > Overview > Additional Info > Region and review AWS Settings > Billing before launch; local profile already selects us-east-2.

Selected-Region inventory: no instances, volumes, allocated Elastic IPs, NAT gateways or interface endpoints returned; one existing default VPC 172.31.0.0/16 is preserved. Standard On-Demand quota is 16 vCPUs. DescribeInstanceTypes marked m7i-flex.large (2 vCPU/8 GiB) and c7i-flex.large (2 vCPU/4 GiB) FreeTierEligible=true; t3.medium/large and m7i.large/xlarge returned false. Flex offerings were returned in all three us-east-2 AZ names. Canonical Ubuntu 24.04 amd64 AMI ami-0b01ed713590ef077 was available and Free-tier eligible. Catalog/quotas/read access do not verify RunInstances permission or actual capacity. This is not an all-service or all-Region spending audit.

## K3s-on-EC2 plan and pricing blocker - 2026-12-01

User explicitly selected BEFORE_DISCOUNTS public On-Demand pricing and the proposed two m7i-flex.large nodes, encrypted 40+20 GiB gp3, two public IPv4s, IP-restricted SSH/tunnels, no NAT/load balancer/managed data services, and 40 running hours per node over seven days. This selects estimate assumptions only; provisioning/spending remain unauthorized. Plan at docs/AWS_DEPLOYMENT_PLAN.md covers role isolation, private security-group paths, EBS/local-path failure limits, image reuse, K3s v1.36.6+k3s1 + KEDA 2.21.1, measurement limitations and cleanup. K3s/KEDA primary docs were checked. Flex's 40% CPU baseline and burst constraints can affect CPU comparisons; fixed-performance alternatives require a separate eligibility/plan/cost decision. No classroom VM change or infrastructure deployment occurred.

Official retrieved helper scripts are under ignored artifacts/aws-planning/estimator/. Price List enumeration completed: AmazonEC2 108413, AmazonVPC 60, AWSDataTransfer 545, awskms 9 billing tuples. Selected seven lines are preserved in docs/aws/cost-estimate-request.json. Derived compute/address usage is 80 hours each; 60 GiB storage for 168 hours is 13.808219178082192 GB-month using the 730-hour convention. Assumed internet egress is 1/5/20 GiB and standard KMS requests 10/100/1000; these are not measured traffic. Extra gp3 IOPS/throughput are zero. Validation command `python artifacts/aws-planning/estimator/scripts/validate_usage.py < docs/aws/cost-estimate-request.json` (via cmd input redirection on Windows) passed: OK, 7 lines checked.

Environment: Windows Python 3.13; official scripts ran with boto3 1.44.16 and CRT support via uv's ignored project cache. Initial restricted cache/DNS failures were resolved with a workspace cache and approved network execution. Local SDK execution was required by the retrieved helper workflow; AWS inventory used MCP. With AWS_PROFILE=timesheet-lab and AWS_DEFAULT_REGION=us-east-2, official render_report.py exited 1: DataUnavailableException, "Data is not available. Please try to adjust the time period. If just enabled Cost Explorer, data might not be ingested yet". Exact sanitized error is docs/aws/pricing-error.json. No dollar estimate or priced output was produced. Cause/recovery time beyond this service response is unverified; the skill prohibits a fabricated or hand-calculated fallback. Retry later or enter selected assumptions in AWS Pricing Calculator; do not infer this Free-plan project can run the lab continuously within credits.

Documentation navigation and the stale DEPLOYMENT.md image-transfer checkpoint are synchronized. PROJECT_SPEC.md and application code/manifests are unchanged. Handoff checks: official usage validator passes all 7 lines; 29 relative documentation links resolve; preserved JSON matches validated input and the pricing failure; git diff --check passes. No application tests were rerun for these documentation/JSON-only changes. Commit boundary: one local commit, `docs: verify AWS MCP and prepare EC2 plan with pricing blocker`, containing the plan, sanitized inputs/error, navigation and this handoff. Raw helper scripts/catalog/cache remain ignored. No unrelated/uncommitted source changes were present before this work; confirm final git status after commit. The next priority is completing pricing, then scope/cost/teardown agreement and instructor acceptance, then reviewable infrastructure/placement definitions before any deployment.

## EC2 deployment authorized and prepared - 2026-12-01

User requested moving forward carefully and explicitly authorized **up to USD 20 of AWS credits**, staying on the Free plan without Paid upgrade. Selected scope remains two m7i-flex.large nodes, 40 running hours per node, encrypted 40+20 GiB gp3 retained for seven days, two public IPv4s, one AZ in us-east-2 and restricted SSH/tunnels. This supersedes the preceding planning-only authorization boundary. Instructor acceptance remains unestablished; EC2 is an optional lab until that is resolved, not automatically the approved primary evaluation target. The user separately approved temporary cfn-lint 1.61.0 and cfn-guard 3.2.1 downloads into ignored artifacts; no system-wide tools/PATH changes.

Pre-launch recheck: MCP GetAccountPlanState remains FREE/ACTIVE with USD 100 credits, no active CloudFormation stacks or EC2 instances returned. Re-running official render_report.py still returned DataUnavailableException; no estimate is claimed. CloudTrail trail inventory returned none; event history/MCP operation logs do not provide durable trail retention, and no audit infrastructure was created. Canonical AMI/root device/free eligibility rechecked.

Prepared infra/aws/lab.yaml and project Guard rules, EC2 fixed-one/fixed-two/autoscale placement/monitoring/metadata-egress overlays, and pinned KEDA placement values. Shared scaler resources moved to infra/k8s/scaling with existing autoscale/two-vm paths preserved. The template restricts SSH to operator /32 and cluster ports to its two nodes, requires encrypted roots/IMDSv2, creates no instance IAM role or unpriced managed data service, and sets a two-hour per-boot guest shutdown timer with EC2 stop behavior. Retain policies prevent stack deletion/replacement from silently losing instances; explicit EC2 termination deletes their roots after evidence export. Neither the timer nor USD 20 allowance is a hard billing cutoff.

Checks so far: cfn-lint 1.61.0 reports no findings; Guard 3.2.1 SHA-256 matched the official release, all five project rules pass; AWS ValidateTemplate succeeded. Three EC2 overlays render after correcting a Kustomize load-boundary error. An ignored dedicated ED25519 key was generated and its ACL restricted; operator IP captured privately. No credentials/private key are in Git. Next: full rendered invariant/regression checks, CloudFormation change-set validation, then execute within the explicit user authorization if checks pass. No resources have been provisioned at this point.

## EC2 infrastructure created - 2026-12-01

Existing/EC2 manifest render and architecture checks pass via tools/verify_ec2_manifests.py, including no autoscaler in fixed overlays, equal worker limits/images, stateful/migration/monitoring placement, metadata egress policy, and unchanged shared scaler semantics. Ruff passes. Official image archive SHA-256 still matches 19ff3540748158a8a80c8624197646699e9267b6d643b633b3ba68ed2f289cf8. Local Git Bash syntax checking hit a Windows sandbox namespace restriction; remote Ubuntu bash syntax checking is used instead.

CloudFormation stack timesheet-lab-ec2-20261201: CREATE change set had only 15 Add actions, no modifications to existing resources. DescribeEvents returned no validation errors. Executed under the user's explicit deployment/USD 20 credit authorization; stack reached CREATE_COMPLETE. Infrastructure instance i-0816a6bf79eb85242 and compute instance i-0c50f15363d05f7c2 are running in us-east-2a, private addresses 10.80.1.235 and 10.80.1.43. EC2 status checks initially showed initializing. Actual creation evidence is distinct from K3s/application readiness.

SSH ED25519 host keys were obtained from authenticated EC2 console output and pinned to a dedicated ignored known-hosts file. Fingerprints: infrastructure SHA256:LOhMoPOMIpjgVMJhc0ZXeAqPM7oH4w1QZ9yvu7hL/K0; compute SHA256:0fVzz88iV6ggGyx6sO2MLxEF/xOndJ2fUT0gn7s9u9U. Strict host-key SSH succeeded; cloud-init reports done on both. Private key, public endpoint inventory and resource manifest remain under artifacts/aws-planning, never committed. Checksum-verified K3s v1.36.6+k3s1 is installed on both; both nodes are Ready at their private IPs with correct role labels. Ubuntu reports 24.04.5 LTS, kernel 7.0.0-1018-aws and containerd 2.3.7-k3s1.36. Active system pods are Running with zero restarts in this snapshot. Agent registration took a few seconds after service startup; an immediate node wait returned NotFound before registration, then the node became Ready. The join token was transferred privately and the local temporary copy deleted.

Both shutdown timers are enabled and scheduled for 2026-12-01 09:15:39 UTC (03:15:39 America/Chicago), two hours after boot. They are configured, not yet behaviorally proven to stop EC2. No application deployment or performance trial is yet claimed. Checkpoint validation: cfn-lint zero findings, all five Guard rules pass, eight existing/EC2 builds and placement assertions pass, Ruff passes, 34 documentation links resolve, source/image checksums verified, git diff --check passes. The locked backend dev environment was restored for tools; it is ignored. Next: commit the reviewed infrastructure boundary, transfer that tracked source plus images, then deploy/verify application and observability before handoff. Record final running/stopped disposition and remaining credits.

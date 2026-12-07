# Operator tools

For the fresh three-node AWS deployment, use
[CLOUD_DEMO.md](../docs/CLOUD_DEMO.md) and `demo-cloud.ps1`. The host-only
`kubernetes_operator.py` adapter scopes recovery and observation to recorded
instance/namespace/workload identities. `cloud_demo.py`, `cloud_runtime.py`,
`deploy_cloud_release.py` and `verify_cloud_demo.py` provide remote watchdogs,
readiness/allocation controls, installation and live acceptance. Application
accounts and the private traffic controller receive no Kubernetes authority.
The earlier `demo.ps1` below remains specific to the retained two-node lab.

[Gate 8 archive preparation](../docs/GATE8_REVIEW.md) documents
`archive_postgres.py` (read-only exported snapshot plus matching dump),
`verify_archive.py` (checksummed safe tar inspection/extraction) and
`rehearse_archive.py` (a concurrent-write restore test using an isolated copy).
These are operator tools; application JWTs receive no infrastructure authority.

[DEMO_REHEARSAL.md](../docs/DEMO_REHEARSAL.md) documents the Gate 6 acceptance harnesses. `python -m timesheet_lab.demo.rehearsal` replays the same recorded recipe for manual fixed one/two/four Compose capacity with equal observation windows. `rehearse_demo_controls.py` exercises real PowerShell traffic/publisher/interruption controls and in-flight graceful scale-in. `verify_demo_manifests.py` validates every overlay against pinned Kubernetes/KEDA schemas, placement/resources and selected network paths without a cluster. The usual presenter controls remain separate.

[DEMO_MONITORING.md](../docs/DEMO_MONITORING.md) adds the local Gate 5 Grafana overlay, `demo-observe.ps1` Start/Status/Stop, service-account bootstrap, actual browser capture and query/recovery audit tools. `demo-session.ps1 -Action Window` establishes the UI acceptance-time scope. Generate the provisioned dashboard with `backend/.venv/Scripts/python.exe tools/build_demo_dashboard.py`. These tools use the prepared local Compose project and keep credentials/evidence under ignored artifacts.

For the interactive rebuild, [DEMO_DATA.md](../docs/DEMO_DATA.md) documents the new API-only fixture preparation, safe resume, CSV verification and render calibration modules. They run locally against an isolated Compose stack. [DEMO_CONTROLS.md](../docs/DEMO_CONTROLS.md) documents the new thin demo-session.ps1 client and persistent private controller, verified locally in Gate 3. [DEMO_RECOVERY.md](../docs/DEMO_RECOVERY.md) adds separate demo-recovery.ps1 publisher/broker/worker scenarios with detached local restoration. These new helpers do not yet control the historical EC2 deployment.

For the existing EC2 presentation from Windows, follow the [live demo guide](../docs/LIVE_DEMO.md). `demo.ps1` configures authenticated current addresses, syncs helpers, checks readiness/timers, forwards browsers, runs repeated recovery/fixed/automatic scenarios, restores the baseline and downloads checksum-verified evidence. It uses the existing dedicated SSH key and does not require local AWS CLI or Kubernetes credentials. The Linux-side `demo_control.py` and `kubernetes_demo_support.py` preserve data and prevent overlapping operator mutations.

Run from repository root using the backend virtual environment (`backend/.venv/Scripts/python.exe` on Windows, `backend/.venv/bin/python` on Linux). Export DATABASE_URL to the application database and configure private API/broker forwarding as needed. These tools are not end-user HTTP endpoints.

```sh
# Entry point installed by uv sync in backend/:
timesheet-scenarios seed
timesheet-scenarios burst --requests 20 --label fixed-1
python tools/labctl.py --target compose scale 2
timesheet-scenarios burst --requests 20 --label fixed-2
```

Use the full path to the entry point or activate the backend environment. `LAB_PASSWORD` supplies the demo account password; default is a disposable local-only demo password. No credentials/tokens are saved in evidence. Seed reuses named jobs and only populates an empty job; it intentionally retains one job without entries. Use an isolated account/database for reproducible experiments.

## Explicit failures

```sh
python tools/labctl.py --target compose broker-outage --seconds 20
# In another terminal while broker is down:
timesheet-scenarios burst --requests 10 --label broker-outage

# Pause consumers first, accept an export through the API, then arm its TASK id:
python tools/labctl.py --target compose scale 0
python tools/labctl.py arm-crash TASK_UUID
python tools/labctl.py --target compose scale 1
```

The armed worker commits output, clears the one-shot flag, exits 86 before ACK, and restarts under Compose/Kubernetes policy. Inspect logs and restart count, and verify the saved checksum/row count. Changing target to `kubernetes` operates only in namespace timesheet-lab. Manual scaling refuses to compete with an existing ScaledObject; remove/pause autoscaling deliberately first. Broker outage restoration happens in finally, but a killed operator host still requires inspection/recovery.

`python tools/verify_recovery.py` automates a functional Docker check: pause workers, accept and arm one export, verify actual exit/restart/redelivery and one correct artifact, stop RabbitMQ, accept three requests, verify pending outbox and API readiness, restart broker and verify completion. It saves `artifacts/recovery/` and restores broker/one worker in finally. Run seed first and avoid overlapping experiments; this is a correctness check, not a performance comparison.

## Evidence

`python tools/verify_ec2_manifests.py` renders existing and EC2 overlays without a cluster and checks experiment placement, equal worker limits/images, fixed-versus-scaled modes, and metadata-egress policy. It needs kubectl and PyYAML (available in the pinned cfn-lint validation environment). This is a source check; it does not establish live firewall/NetworkPolicy enforcement.

On the isolated EC2 infrastructure node, run `sudo python3 tools/verify_kubernetes_recovery.py --output /home/ubuntu/ec2-evidence/recovery` for real crash/redelivery and broker-outage recovery. Run `sudo python3 tools/verify_kubernetes_scaling.py --repository /home/ubuntu/timesheet-lab --output /home/ubuntu/ec2-evidence/scaling` separately for a bounded 1->2->1 controller check; `--mode fixed-one` and `--mode fixed-two` select equal-workload fixed allocation comparisons. Both use operator Kubernetes access separately from disposable application JWTs, refuse competing autoscaling/unfinished work, save each run in a new child directory, use private random forwarding ports and wait for fixed-one readiness during cleanup. The scaling check discloses a two-second delay and forty header-only CSV tasks; completion/throughput and queue samples describe synthetic latency/concurrency, not CPU-throughput evidence. Keep `demo_control.py serve` running for Prometheus sampling at 127.0.0.1:19090; missing telemetry stays missing. See the [EC2 runbook](../infra/aws/README.md) for test/database isolation, cleanup and access requirements.

Each burst saves a unique folder under ignored `artifacts/runs/`: config, accepted request IDs/admission timing, JSONL queue/outbox/task samples, and a summary with per-task checksum validation. Downloaded bytes are compared with deterministic rendering of the accepted DB snapshot. Global queue measurements assume no overlapping experiments. Run-scoped DB counts remain scoped to accepted IDs.

Completion time uses the latest successful task timestamp minus the client workload start; synchronize clocks before multi-VM evaluation. `terminal_observed_seconds` records sampling observation separately. Throughput counts unique tasks, not requests/attempts. `p95_latency_seconds` uses nearest-rank request-acceptance-to-task-completion latency. A failed/timeout run retains partial evidence and exits unsuccessfully.

Use a common `--observe-seconds 180` (or a calibrated longer window) for resource comparisons, with `--timeout` larger. The workload CLI is one producer; inspect admission timings to ensure it is faster than workers. It samples during admission, adding overhead; quantify this and increase offered concurrency in a future iteration if producer-limited.

```sh
python tools/capture_metrics.py --start 2026-11-30T18:00:00Z --end 2026-11-30T18:03:00Z --output artifacts/runs/RUN/metrics
```

The metrics exporter saves raw Prometheus queries/responses for CPU, memory, desired/ready workers, queue depth and outbox. Missing series remain missing; do not turn them into zero. Integrate CPU cores and replica counts over the same window only after checking sample coverage. Logs and `artifacts/operator-events.jsonl` supply failure markers. CPU-/worker-seconds are resource proxies, not cloud charges.

## Offline system study reader

The canonical [system guide](../docs/SYSTEM_GUIDE.md) contains explained Mermaid diagrams. `render_system_guide.mjs` builds `artifacts/system-guide/index.html`, a standalone offline reader with embedded SVGs, chapter navigation and expandable diagrams. It also exports all SVGs and `diagram-manifest.json` for presentation reuse. Opening the generated HTML needs no AWS connection, CDN or JavaScript package installation.

To rebuild from repository root, use Node.js and the frontend's locked Playwright development dependency (installed Edge on Windows, or an installed Playwright Chromium on Linux). Install renderer-only pinned libraries into ignored artifacts, then run:

```powershell
npm install --prefix artifacts/system-guide-renderer --save-exact --ignore-scripts --no-audit --no-fund mermaid@12.4.0 marked@18.4.0
node tools/render_system_guide.mjs
```

The renderer serves only its Mermaid build assets on temporary loopback HTTP while rendering in a headless browser, then closes browser/server. The final document embeds the rendered SVG and needs none of that runtime. It does not start AWS, change application dependencies/images, use the private SSH key or deploy anything. Preserve the canonical Markdown and regenerate after editing it so the embedded source hash remains current.

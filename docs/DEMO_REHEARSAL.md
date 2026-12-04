# Local rehearsal and repeated comparisons

Gate 6 runs on the existing Docker Desktop lab with PowerShell, the application and Grafana. [DEMO_CONTROLS.md](DEMO_CONTROLS.md), [DEMO_RECOVERY.md](DEMO_RECOVERY.md) and [DEMO_MONITORING.md](DEMO_MONITORING.md) remain the presenter interfaces. The acceptance harnesses below exercise those interfaces and retain their evidence. Actual Kubernetes/KEDA behavior is verified in the later deployment gates.

[GATE6_RESULTS.md](GATE6_RESULTS.md) records the completed December 4 rehearsal, repeated comparisons and remaining cloud acceptance.

## Preparation

Use the prepared three-user fixture and the same private Compose project/environment/port overrides as the preceding gates. Preserve PostgreSQL, RabbitMQ, controller and monitoring volumes. Start the application/controller/monitoring overlay with one worker; verify a healthy idle baseline and publisher defaults. Start the detached observer for a bounded period. Keep rows-v1 at base 1 second, .02 second per actual CSV row, cap 18 seconds, legacy delay/iterations zero. The work model adds visible service time after real rendering.

Create a private rehearsal configuration under repository `artifacts/`. It contains all fields of the observer configuration plus:

```json
{
  "compose_env_file": "artifacts/YOUR_LAB/private.env",
  "compose_override": "artifacts/YOUR_LAB/compose.override.yaml",
  "prometheus_url": "http://127.0.0.1:49090"
}
```

Merge these with the project, API/controller/Grafana loopback URLs, operator/service-token/fixture files, observer state and recovery run directory from DEMO_MONITORING.md. Paths must reference this prepared local lab. Keep `grafana-admin.password` beside the config for actual browser captures. Never put credential values in command arguments, Git or public evidence.

The harness and recovery guardian share the project OS lock. Each verifies exact Compose labels and refuses concurrent recovery ownership. A controller remains responsible for application admission and independent CSV verification; capacity operations use the host operator's Docker access.

## Presentation walkthrough

Run the actual browser happy path and annual export alongside Grafana:

```powershell
node tools/capture_demo_dashboard.mjs --mode ui --output artifacts/YOUR_LAB/ui --grafana-password-file artifacts/YOUR_LAB/grafana-admin.password --fixture-file artifacts/YOUR_LAB/fixture-private.json --operator-token-file artifacts/YOUR_LAB/operator.token
```

Default loopback ports are those of the Gate 2–6 local lab; explicit application/Grafana/controller arguments support another prepared port layout. The helper logs in through the UI, downloads the exact new export and checks its persisted checksum. Use the fixture oracle to verify row/time/content semantics as well. Inspect the actual processing and completed screenshots.

Run each independent recovery scenario separately with DEMO_RECOVERY.md. The monitoring acceptance tool can also capture each scenario's actual outage and recovery view:

```powershell
backend/.venv/Scripts/python.exe tools/verify_demo_monitoring.py recovery --scenario publisher --config artifacts/YOUR_LAB/observer-config.json --output artifacts/YOUR_LAB/publisher
```

Repeat with broker and worker only after cleanup is verified. Let the durable outbox and queue graphs have visible observation time. The recovery guardian supplies its own bounded restoration deadline independently of the presenter terminal.

The following acceptance checks use the real PowerShell Start/Set/Publisher/Pause/Resume/Drain commands and ordinary controller API:

```powershell
backend/.venv/Scripts/python.exe tools/rehearse_demo_controls.py traffic --config artifacts/YOUR_LAB/rehearsal.json --output artifacts/YOUR_LAB/traffic
backend/.venv/Scripts/python.exe tools/rehearse_demo_controls.py publisher --config artifacts/YOUR_LAB/rehearsal.json --output artifacts/YOUR_LAB/publisher-pacing
backend/.venv/Scripts/python.exe tools/rehearse_demo_controls.py interruption --config artifacts/YOUR_LAB/rehearsal.json --output artifacts/YOUR_LAB/interruption
backend/.venv/Scripts/python.exe tools/rehearse_demo_controls.py graceful --config artifacts/YOUR_LAB/rehearsal.json --output artifacts/YOUR_LAB/graceful
```

Traffic starts normal, raises demand, manually allocates two/four consumers after observed backlog, returns to normal, repeats the burst and drains. Capacity annotations explicitly identify manual Compose allocation. Publisher pacing builds a durable backlog while gracefully paused, observes at least three applied publication cycles capped at two records with a three-second wait, then restores defaults and verifies drain. Interruption pauses known admissions with unpublished work, restarts the controller, checks the same session/request IDs remain paused, then resumes and verifies every artifact. Graceful scale-in starts several real long exports, reduces four consumers to one while busy, and correlates SIGTERM, task ACK after the signal, exit code zero and final persisted results. Its log followers observe only owned worker containers; private raw logs stay outside exported evidence.

These commands return only after their acceptance sequence finishes. The ordinary presenter helpers return control promptly and remain the way to narrate interactively. Closing an acceptance process does not cancel accepted exports; the bounded controller continues. After a forced host/process interruption, inspect Status and accepted work before restoring one consumer. Never purge the queue or delete results to reset a demonstration.

## Fixed one/two/four comparisons

```powershell
backend/.venv/Scripts/python.exe -m timesheet_lab.demo.rehearsal --config artifacts/YOUR_LAB/rehearsal.json --output artifacts/YOUR_LAB/comparisons --window-seconds 150 --repeats 3
```

Each repetition runs one, two then four consumers, returning to one on cleanup. All workers use the same backend image, .5-core/256-MiB limits and processing model. The frozen recipe contains six exports per user with staggered one-second combined arrivals: 18 requests, 34 processing tasks, fifteen separate requests and three annual consolidated requests. Each user's six requests cover a complete five-to-one cycle, with varied job subsets and monthly/quarterly/annual ranges. The harness checks actual choices, owner order, planned offsets, missed arrivals and independent output verification before accepting a comparison.

Every condition keeps its assigned workers for the same 150-second observation window, including the idle tail after completion. Worker startup/configuration inspection happens before this window. Throughput uses unique tasks divided by first acceptance to last result commit; p95 uses individual task acceptance-to-completion times. Record admission span and submission lateness separately. More workers cannot split a single consolidated task.

Raw Prometheus range responses retain native queue depth, observed resources/capacity and worker process CPU counters. Resource summaries integrate only finite adjacent two-second evaluation samples separated by at most three seconds, with no extrapolation at edges or across larger gaps. Coverage and partial integrals are reported together. Worker process CPU deltas retain each instance's first/last scrape and reject resets within a fixed comparison. Configured worker-seconds equal replicas multiplied by the common window; this is an allocation proxy. Docker container CPU and worker-process CPU cover different activity and should be labelled accordingly.

Local timings establish functional concurrency under the disclosed work model. They do not establish CPU-bound rendering speedup, cloud costs or automatic scaling. The laptop, Docker VM and control/observation processes share resources. Keep failed trials and configuration changes separate from the accepted repeated set.

## Static deployment checks and cleanup

[DEMO_KUBERNETES.md](DEMO_KUBERNETES.md) documents the planned one-to-four overlays, pinned schema verification, resource budgets and AWS-only acceptance matrix. Static validation renders files without a Kubernetes installation or cluster connection.

After accepted work is verified, restore publisher defaults, one model-none worker and legacy zero. Stop the observer gracefully, then stop only the owned Compose project without deleting volumes. Record final queue/DB/flag state, container/image identities, source hashes, test environment, failures, screenshots and private-file exclusions. Confirm clean Git status after local reviewable commits; publishing remains a separate action.

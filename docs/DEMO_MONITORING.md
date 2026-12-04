# Presenting the live Grafana view

Gate 5 verifies this dashboard with local Docker Compose. [Results](GATE5_RESULTS.md) record the actual checks. The historical EC2 dashboard remains available separately. Use [data preparation](DEMO_DATA.md), [live controls](DEMO_CONTROLS.md) and [independent recovery commands](DEMO_RECOVERY.md) to prepare the application first.

## Start monitoring

Add `-f infra/compose.monitoring.yaml` to the same Compose project, environment file and override arguments used for the application/controller. Keep those arguments for subsequent commands. The overlay pins Prometheus 3.2.1 and Grafana 11.6.0, retains their volumes and exposes only laptop loopback ports: Grafana 43000 and Prometheus 49090 by default. It enables RabbitMQ's native Prometheus plugin; first enabling it requires recreating the owned broker during an idle baseline.

Generate a private Grafana admin password file under ignored `artifacts/` and set `DEMO_GRAFANA_ADMIN_FILE` to its absolute path in the private Compose environment. Preserve an existing password/volume rather than assuming an environment change resets Grafana's stored administrator password. Never commit that environment or credential file. Start the prepared stack with `up -d`, then bootstrap an observer service credential:

```powershell
backend/.venv/Scripts/python.exe tools/bootstrap_demo_grafana.py --password-file artifacts/YOUR_LAB/grafana-admin.password --token-file artifacts/YOUR_LAB/grafana-observer.token
```

This creates/reuses a local Grafana Editor service account and writes its token privately. It needs annotation write access; it has no application or Docker authority. Default drilldown plugin preinstallation is disabled: these dashboards use built-in panels only.

Copy the recovery configuration described in DEMO_RECOVERY.md to `artifacts/demo-control/observer-config.json` and add:

```json
{
  "grafana_url": "http://127.0.0.1:43000",
  "grafana_token_file": "artifacts/YOUR_LAB/grafana-observer.token",
  "state_file": "artifacts/YOUR_LAB/observer-state.json",
  "interval_seconds": 2
}
```

Merge these fields with the existing project, loopback API/controller URLs, operator token, fixture and run-directory fields; this fragment alone is incomplete. Keep state/evidence under repository `artifacts/`. Start the detached observer:

```powershell
.\tools\demo-observe.ps1 -Action Start -ConfigFile artifacts/demo-control/observer-config.json -Seconds 3600
.\tools\demo-observe.ps1 -Action Status -ConfigFile artifacts/demo-control/observer-config.json
```

The host observer uses local operator Docker access for read-only SQL snapshots, container statistics and filtered logs. The controller and browser keep their existing permissions. It observes the exact Compose project and never sets replicas, stops services or admits exports. The independent recovery guardian owns fault restoration. Status reports source errors, annotation delivery and the actual observer PID. Start returns immediately; Stop requests graceful exit. Duration is bounded to 30–7200 seconds.

Open [local Grafana](http://127.0.0.1:43000/d/timesheet-demo/?refresh=2s), sign in privately and use **Timesheet exports · Live demonstration**. Default range is five minutes. For a clean scenario story, set the range start near that scenario's window marker; surrounding earlier runs remain visible until outside the range.

## Presenter sequence

1. Show the app and generate/download a normal export. Explain the user's operation.
2. From a healthy idle baseline, run `.\tools\demo-session.ps1 -Action Window`. It acknowledges an observed boundary, defaults to ten minutes and scopes subsequent prepared-user exports by acceptance timestamp. Put Grafana alongside the app, then generate another export. Watch requests/tasks appear, the worker become busy, and a unique result commit. A larger annual consolidated export leaves enough visible processing time with the disclosed rows-v1 model. The dashboard labels actual rendering and modeled wait separately.
3. Leave the application browser. Run publisher, broker and worker recovery independently using DEMO_RECOVERY.md. Each Start establishes a new bot scope. Let each graph breathe; inspect Status and Restore when ready. Wait for **Completed**, `passed` and `cleanup_verified` before the next scenario.
4. Run the interactive normal/burst/normal controls in DEMO_CONTROLS.md. Start and Set change request demand; they do not select worker capacity. Gate 5 uses one fixed local consumer. Gate 6 will rehearse manually allocated Compose capacity; actual one-to-four KEDA behavior awaits AWS acceptance.
5. Drain accepted work, restore publisher defaults, stop the observer and inspect the baseline before stopping the owned Compose project. Retain volumes/evidence.

Window duration accepts 30–1800 seconds with `-DurationSeconds`; each new Window or bot Start resets the current scope. Window rejects active sessions/recovery or unresolved global work. It observes all three prepared users within its time boundary, so keep their other activity idle during a UI demonstration. Bot views use exact accepted request IDs. The API's user-isolation rules are unchanged.

## Reading the panels

| View | Meaning and source |
| --- | --- |
| Requests / tasks accepted | Scoped PostgreSQL snapshot; separate mode may create several tasks per request |
| Results committed | Unique saved task results; delivery attempts are counted separately |
| Unpublished count / oldest age | Current-scope durable outbox records awaiting confirmation/marking; still observable when the publisher is stopped |
| p95 completion latency | Nearest-rank acceptance-to-completion time of completed tasks in this scope; unavailable before any complete |
| RabbitMQ ready / unacknowledged | Native broker queue metrics for `exports`; global queue assumes isolated demonstration traffic |
| Running / connected / busy | Docker running consumer containers, native broker consumers and worker `lab_worker_busy`; each describes a different observation |
| CPU / memory | Sum of scoped workers' Docker stats, CPU percent divided by 100 into cores, Docker CLI memory usage in bytes |
| Recovery evidence | Task-correlated crash-after-commit, redelivered receipt and duplicate-ACK log counts; durable result counts establish uniqueness |
| Last completion rendering / wait | Most recent observed task-work log in this scope; not a mean or CPU benchmark |
| Bot-verified files | Controller's completed checksum/fixture checks; UI downloads have separate browser/oracle evidence |
| Availability | Actual API readiness and Prometheus scrape success; a successful publisher scrape alone says nothing about publishing progress |
| Historical results | Global retained DB total, explicitly outside the current-run counts |
| Kubernetes capacity | Desired/available Deployment series; unavailable in Compose, AWS verification pending |

Prometheus scrapes every two seconds locally; observer execution includes Docker/SQL/log overhead and is not guaranteed to finish every two seconds. Both delivery and individual source timestamps must be fresh within ten seconds. Expired/missing observations disappear rather than becoming zero. Short events can fall between scrapes; correlated logs, committed records and annotations preserve their evidence. Do not infer duration from a single sampled spike. The current-stage panel falls back to a ready UI window if fresh DB evidence is unavailable; inspect observer age/source errors.

Actual event timestamps drive annotations: applied traffic/publisher settings, successful publication cycles, verified stopped/restored observations, UI acceptance/commit and crash/redelivery/ACK. A saved cursor plus deterministic hashed event tag reconciles retries after a lost acknowledgement. A new controller generation starts at its current cursor, avoiding an old-history flood. Bounded event retention or a long outage can leave a recorded event gap. Annotation catch-up yields to metric collection.

## Repeat verification

Use `tools/capture_demo_dashboard.mjs --mode ui` for the actual browser export flow (private fixture/operator/admin file arguments are supported). It saves the downloaded CSV and validates its persisted checksum; the independent fixture oracle supplies semantic verification. Dashboard mode captures a named real view; all files belong under ignored artifacts. The helper uses the frontend's locked Playwright package and installed Edge on Windows.

`backend/.venv/Scripts/python.exe tools/verify_demo_monitoring.py` accepts `recovery --scenario publisher|broker|worker`, `traffic` and `queries`, each with `--config` and `--output`. Recovery starts an independent guardian, captures fault/drain stages and always requests restoration. Query audit executes every panel target, checks absent Kubernetes series and compares annotation timestamps/identities with controller events. The admin password file for captures is expected beside that config as `grafana-admin.password`. These tools operate only the prepared local lab; verify an idle baseline before running them.

Primary interface references: [RabbitMQ detailed metrics](https://www.rabbitmq.com/docs/prometheus), [Grafana annotations API](https://grafana.com/docs/grafana/latest/developers/http_api/annotations/), [Prometheus staleness](https://prometheus.io/docs/prometheus/latest/querying/basics/#staleness), [Docker stats](https://docs.docker.com/reference/cli/docker/container/stats/).

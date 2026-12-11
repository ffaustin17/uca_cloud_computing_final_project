# Timesheet Lab

[Release packaging and deployment](docs/RELEASE.md): versioned source/images,
private installation state, verified updates and staged Kubernetes artifacts.

An individual CSCI 6397 cloud computing project exploring reliability and elasticity in event-driven document generation. Users manage jobs, record work, and asynchronously export job-specific or consolidated CSV timesheets.

The central mechanisms are a PostgreSQL transactional outbox, RabbitMQ competing consumers, immutable export inputs, idempotent result persistence, and Kubernetes worker scaling. Evaluation compares one versus two workers, broker and worker failure recovery, and fixed versus queue-driven allocation.

## Start here

- [Experimental evidence](evidence/report-20261210/README.md) - public run records, verified synthetic download, plots and offline reproduction of the report's results.
- [Accepted specification](docs/PROJECT_SPEC.md) - what we are building and why.
- [Current progress](docs/PROGRESS.md) - what actually exists and what to do next.
- [Project report](docs/report/README.md) - scenario-grounded report within ten pages, editorial reviews, sources and evidence reproduction.
- [Fresh cloud demo](docs/CLOUD_DEMO.md) - three-node EC2/K3s deployment and PowerShell/Grafana presenter controls.
- [Verified release](docs/GATE7_RESULTS.md) - frozen images/source, local install/update evidence and retained artifacts.
- [Gated demo rebuild plan](docs/DEMO_REBUILD_PLAN.md) - verify the interactive demo locally, package a release, then provision a fresh cloud lab.
- [Complete system study guide](docs/SYSTEM_GUIDE.md) - explained architecture, code, infrastructure, diagrams, demo reasoning and cloud tradeoffs.
- [Presentation concept and story](docs/PRESENTATION_STORY.md) - why this design, how it matches the shared explanations, and when alternatives fit.
- [Historical live presentation guide](docs/LIVE_DEMO.md) - earlier two-node helpers, rehearsals and technical narration.
- [Presentation creation handoff](docs/PRESENTATION_HANDOFF.md) - detailed PowerPoint brief, diagrams, evidence and full/short delivery routes.
- [Generated presentation record](tools/presentation/CONCISE_DECK.md) - 32-slide diagram-led presentation, editable source, narration transcript and PowerPoint export.
- [Architecture](docs/ARCHITECTURE.md) - system boundaries, data flow, networking, persistence, and deployment.
- [Documentation map](docs/README.md) - component and operational navigation.
- [Agent instructions](AGENTS.md) - working and handoff rules.

## Repository

| Path | Responsibility |
| --- | --- |
| `backend/` | Shared Python package; API, outbox publisher, export worker |
| `frontend/` | React/TypeScript application: Jobs, Time entries, Timesheets |
| `infra/` | Development infrastructure and Kubernetes deployment definitions |
| `tools/` | Reproducible workloads, controlled failures, evidence collection |
| `docs/` | Architecture, contracts, evaluation, deployment, progress |

## Run the application

With Python and Docker Linux containers available, create a private environment file once on a fresh checkout:

```sh
python -c "from pathlib import Path; import secrets; Path('.env').write_text('JWT_SECRET='+secrets.token_urlsafe(48)+'\nWORK_ITERATIONS=0\nWORK_DELAY_SECONDS=0\n', encoding='utf-8')"
docker compose --env-file .env -f infra/compose.yaml up -d --build --wait
```

Open http://127.0.0.1:8080 . Create an account, add a job, record time, then generate exports in Timesheets. API reference: http://127.0.0.1:8000/docs . Tokens are memory-only in the browser; reloading requires signing in again. Do not overwrite an existing `.env` when restarting the stack.

## Components and operations

- Backend [README](backend/README.md) and [architecture](backend/ARCHITECTURE.md).
- API [README](backend/src/timesheet_lab/api/README.md) and [HTTP contract](backend/src/timesheet_lab/api/API.md); checked-in [OpenAPI JSON](docs/api/openapi.json).
- Publisher [README](backend/src/timesheet_lab/publisher/README.md) and [interfaces](backend/src/timesheet_lab/publisher/API.md).
- Worker [README](backend/src/timesheet_lab/worker/README.md) and [interfaces](backend/src/timesheet_lab/worker/API.md).
- Frontend [README](frontend/README.md) and [architecture](frontend/ARCHITECTURE.md).
- [Deployment/runbook](docs/DEPLOYMENT.md), [evaluation protocol](docs/EVALUATION.md), [operator tools](tools/README.md).
- [Fresh EC2/K3s lab](docs/AWS_REBUILD.md): one infrastructure VM and two compute agents; [current cloud operator guide](docs/CLOUD_DEMO.md). The [earlier two-node runbook](infra/aws/README.md) is retained for its historical deployment. See [progress](docs/PROGRESS.md) for actual acceptance and remaining evaluation work.

Docker Compose is the local development and correctness environment. AWS EC2 with K3s is the selected Kubernetes demonstration/evaluation environment; the rebuild does not require VirtualBox or local Kubernetes. Instructor acceptance of AWS as the primary course environment remains unconfirmed. Kubernetes/KEDA/network-policy/monitoring source is provided; consult the progress document for actual deployment verification. The baseline has a single database, broker, and control plane; worker replicas do not imply replicated storage or physical-host high availability.

## Development and verification

From backend: `uv sync --extra dev --locked`, `uv run ruff check .`, `uv run pytest -m 'not integration'`. Real-service tests require a dedicated PostgreSQL database ending in `_test`; see the deployment guide before enabling them. From frontend: `npm ci`, `npm run build`, `npx playwright test` with the local stack running. The root Ruff configuration covers Python operator tools too.

Regenerate OpenAPI with the installed backend environment: `python tools/generate_openapi.py`; verify freshness with `--check`. Keep component docs/contracts aligned with code. Local focused commits are the working record; raw runs/browser artifacts and secrets are ignored by Git. No results should be described as measured until their evidence exists.

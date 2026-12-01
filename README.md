# Timesheet Lab

An individual CSCI 6397 cloud computing project exploring reliability and elasticity in event-driven document generation. Users manage jobs, record work, and asynchronously export job-specific or consolidated CSV timesheets.

The central mechanisms are a PostgreSQL transactional outbox, RabbitMQ competing consumers, immutable export inputs, idempotent result persistence, and Kubernetes worker scaling. Evaluation compares one versus two workers, broker and worker failure recovery, and fixed versus queue-driven allocation.

## Start here

- [Accepted specification](docs/PROJECT_SPEC.md) - what we are building and why.
- [Current progress](docs/PROGRESS.md) - what actually exists and what to do next.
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

Implementation and run instructions are added alongside the corresponding milestone. Check the progress document for verified commands and limitations; this initial commit establishes the agreed design, not a working deployment.

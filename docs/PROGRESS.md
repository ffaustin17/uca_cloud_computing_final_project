# Progress and handoff

Updated: 2026-11-30 (America/Chicago). Read PROJECT_SPEC.md for accepted intent; this file records actual execution.

## Current milestone

Repository initialized on `main` at `C:/dev/projects/uca_cloud_computing_final_project`. Initial architecture/specification/agent instructions are being committed before application implementation. No remote has been configured and no deployment has been claimed.

## Verified environment

- Git commit identity already configured for Fabrice Faustin; do not replace it.
- Windows Python 3.13 and uv available; Node v24.15.0 / npm 11.12.1 available.
- Docker engine 27.4.0 reachable outside the restricted command sandbox; no containers were running when checked.
- Host RAM/CPU and existing VM observations are captured in PROJECT_SPEC.md. Guest Ubuntu release, SSH, and K3s are unverified.
- Project location is outside the initial chat writable roots, so filesystem/Git/Docker operations may require tool escalation. The user explicitly requested this location and authorized local incremental commits.

## Milestones

- [x] Read course PDFs, proposal diagram, teacher feedback; agree architecture and functional semantics.
- [x] Initialize Git before implementation.
- [x] Capture durable specification, architecture, documentation policy, and agent/handoff instructions.
- [ ] Shared backend models/migrations, immutable snapshots, auth and HTTP contracts.
- [ ] Publisher confirms/retries and worker persistence/ACK/recovery.
- [ ] Three-view frontend and export progress/downloads.
- [ ] Compose run path and meaningful real-service integration checks.
- [ ] K3s manifests, monitoring dashboard, scenario/evidence tools.
- [ ] Actual VirtualBox deployment, repeated experiments, results/report/presentation.
- [ ] Optional real cloud deployment after budget/scope agreement.

## Next actions

1. Implement the shared backend and API with documented ownership/snapshot invariants.
2. Add publisher/worker contracts and execute PostgreSQL/RabbitMQ recovery tests.
3. Implement frontend, deployment, telemetry, and scenario CLI; update this file after each coherent milestone.

## Evidence and limitations

Initial milestone: design documentation only. No application tests, image builds, Kubernetes deployment, or quantitative experiments have run yet. Do not present expected outcomes as measurements.

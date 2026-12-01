# Progress and handoff

Updated: 2026-11-30 (America/Chicago). Read PROJECT_SPEC.md for accepted intent; this file records actual execution.

## Current milestone

Repository initialized on `main` at `C:/dev/projects/uca_cloud_computing_final_project`. Design foundation committed as `014860f`. Backend correctness milestone implemented and verified against real PostgreSQL/RabbitMQ; component documentation accompanies it. No remote configured; no Kubernetes/cloud deployment claimed.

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
- [x] Shared backend models/migrations, immutable snapshots, auth and HTTP contracts.
- [x] Publisher confirms/retries and worker persistence/ACK/recovery (core integration verified; process-level crash test still follows).
- [x] Three-view frontend and export progress/downloads (TypeScript/build verified; browser interaction pending).
- [ ] Compose run path and meaningful real-service integration checks.
- [ ] K3s manifests, monitoring dashboard, scenario/evidence tools.
- [ ] Actual VirtualBox deployment, repeated experiments, results/report/presentation.
- [ ] Optional real cloud deployment after budget/scope agreement.

## Next actions

1. Build/run the containerized full-stack path and verify actual process crash/recovery.
2. Add deployment, telemetry and scenario CLI.
3. Inspect guest Ubuntu/SSH/K3s and deploy the lab before recording evaluation results.

## Evidence and limitations

- Backend: `uv sync --extra dev` resolved/locked 41 packages; `ruff check .` passes.
- `TEST_DATABASE_URL=.../timesheet_test`, `TEST_AMQP_URL=...`, `python -m pytest -q --tb=short`: **8 passed**, including 6 real PostgreSQL integration tests; RabbitMQ confirm/redelivery test uses a real broker. Disposable test DB is separate from application DB.
- Covered ownership/all-or-nothing selection, range clipping, edit-resistant snapshots, empty files, consolidated task count, concurrent duplicate persistence, publication failure retention, broker redelivery after result commit, and validation; two pure tests cover DST/CSV determinism.
- Integration services: PostgreSQL 17.7 and RabbitMQ 4.2.1 on Docker Desktop, Compose project `timesheet-lab`. These are development checks, not VirtualBox/K3s results.
- Initial sandbox network failures were resolved by running localhost integration checks with permitted tool escalation. Dependency warnings include Pika BlockingConnection deprecation and Starlette/httpx test client deprecation; APIs currently work, but review before upgrading to future major versions. Alembic configuration warning corrected.
- Frontend TypeScript/Vite build passes; browser interaction and production image checks are pending.
- No image builds, Kubernetes deployment, repeated scaling trials, report, presentation, or AWS experiment yet. Do not present expected outcomes as measurements.

# Documentation map

## Project and handoff

- [Public experimental evidence](../evidence/report-20261210/README.md): report claims mapped to recorded runs, checksums, plots and a standalone verifier.
- [PROJECT_SPEC.md](PROJECT_SPEC.md): static scope, functional semantics, cloud mechanisms, evaluation requirements.
- [PROGRESS.md](PROGRESS.md): living milestone status, checks, limitations, handoff instructions.
- [Project report](report/README.md): scenario-grounded manuscript within ten pages, editorial reviews and traceable recovery/scaling evidence; [accepted production plan](REPORT_PLAN.md).
- [CLOUD_DEMO.md](CLOUD_DEMO.md): fresh three-node AWS operator guide, private forwarding, independent recovery and interactive one-to-four worker scaling.
- [AWS_REBUILD.md](AWS_REBUILD.md): approved replacement scope, fixed VM allocations and bootstrap history.
- [RELEASE.md](RELEASE.md): committed-source packaging, portable private install/update/verify, recovery and staged Kubernetes commands; [Gate 7 acceptance](GATE7_RESULTS.md).
- [GATE8_REVIEW.md](GATE8_REVIEW.md): verified local archive/restore preparation, pending AWS access, exact legacy scope and unpriced replacement candidates.
- [DEMO_REBUILD_PLAN.md](DEMO_REBUILD_PLAN.md): gated Compose development/rehearsal, release packaging, archival and fresh AWS K3s verification; interactive demo redesign without CI/CD or local Kubernetes.
- [GATE1_BASELINE.md](GATE1_BASELINE.md): actual local source, real-service and browser baseline checks, isolation and cleanup; the local VM proposal is withdrawn.
- [DEMO_CONTROL_CONTRACT.md](DEMO_CONTROL_CONTRACT.md): private controller API, live configuration acknowledgement, bot scheduling and planned operator fault boundaries.
- [DEMO_DATA.md](DEMO_DATA.md): seeded Alice/Bob/Charlie histories, API-only preparation/resume, independent CSV verification and calibration commands.
- [DEMO_CONTROLS.md](DEMO_CONTROLS.md): local live-session/publisher commands, setup, bounds and interruption handling.
- [DEMO_RECOVERY.md](DEMO_RECOVERY.md): separate publisher/broker/worker recovery commands, presenter checkpoints and detached local restoration.
- [DEMO_MONITORING.md](DEMO_MONITORING.md): current-view Grafana panels, UI observation windows, detached read-only observer and applied/observed annotations; [Gate 5 results](GATE5_RESULTS.md).
- [DEMO_REHEARSAL.md](DEMO_REHEARSAL.md): local presentation/control acceptance and repeated one/two/four-container comparisons; [Gate 6 results](GATE6_RESULTS.md) and [planned deployment checks](DEMO_KUBERNETES.md).
- [GATE4_RESULTS.md](GATE4_RESULTS.md): actual recovery, interrupted-client, cleanup and regression evidence.
- [GATE3_RESULTS.md](GATE3_RESULTS.md): real-service live pacing, pause, drain, restart and lease-expiry evidence.
- [GATE2_RESULTS.md](GATE2_RESULTS.md): verified fixture counts, rendering/model calibration, actual two-consumer overlap, tests and evidence.
- [SYSTEM_GUIDE.md](SYSTEM_GUIDE.md): extensive end-to-end study guide with explained diagrams, terminology, actual deployment and alternative cloud designs.
- [PRESENTATION_STORY.md](PRESENTATION_STORY.md): conceptual overview and presentation order, comparison with the shared architecture discussion, and when to choose alternative designs.
- [PRESENTATION_HANDOFF.md](PRESENTATION_HANDOFF.md): standalone engineering PowerPoint build brief, demo-inclusive 20â€“25/12â€“15 minute routes, visual design and speaker-note requirements.
- [Final presentation and saved-deck record](../tools/presentation/CONCISE_DECK.md): 32-slide scenario-to-design-to-demo-to-AWS sequence, editable diagrams, full narration and local fallback; original 43-slide preparation deck preserved.
- [PRESENTATION_LEARNING_COMPANION.md](PRESENTATION_LEARNING_COMPANION.md): beginner-friendly explanations for all 32 slides, diagram walkthroughs, expanded talk-throughs and demo observations.
- [LIVE_DEMO.md](LIVE_DEMO.md): historical two-node laptop/EC2 instructions and rehearsals; use CLOUD_DEMO.md for the replacement deployment.
- [LIVE_DEMO_RESULTS.md](LIVE_DEMO_RESULTS.md): measured repeated rehearsals, workload disclosure and evidence references.
- [ARCHITECTURE.md](ARCHITECTURE.md): logical/physical design and failure boundaries.
- Root [AGENTS.md](../AGENTS.md): repository working agreement.

## Component documentation contract

Each of the shared backend, API, publisher, worker, and frontend must have a README and architecture/navigation document. Backend application contracts must distinguish HTTP operations from message interfaces, metrics, configuration, lifecycle, and failure behavior. API documentation must include ownership rules, examples, status codes, and generated OpenAPI where applicable.

## Components

- Shared backend: [README](../backend/README.md), [architecture](../backend/ARCHITECTURE.md).
- API: [README](../backend/src/timesheet_lab/api/README.md), [architecture](../backend/src/timesheet_lab/api/ARCHITECTURE.md), [HTTP API](../backend/src/timesheet_lab/api/API.md).
- Publisher: [README](../backend/src/timesheet_lab/publisher/README.md), [architecture](../backend/src/timesheet_lab/publisher/ARCHITECTURE.md), [interfaces](../backend/src/timesheet_lab/publisher/API.md).
- Worker: [README](../backend/src/timesheet_lab/worker/README.md), [architecture](../backend/src/timesheet_lab/worker/ARCHITECTURE.md), [interfaces](../backend/src/timesheet_lab/worker/API.md).
- Frontend: [README](../frontend/README.md), [architecture](../frontend/ARCHITECTURE.md).
- [Generated OpenAPI](api/openapi.json): typed HTTP request/response contract.
- [Deployment](DEPLOYMENT.md): Docker quick start, verification, K3s/VM setup and limitations.
- [AWS deployment plan](AWS_DEPLOYMENT_PLAN.md): verified Free-plan checks, authorized two-node EC2 scope, usage inputs, pricing blocker and deployment/cleanup boundaries; [EC2 implementation/runbook](../infra/aws/README.md).
- [Evaluation](EVALUATION.md): repeatable experiments, measurement definitions, evidence.
- [Operator tools](../tools/README.md): workloads, explicit failure control, telemetry export.

Report verification honestly; source/configuration availability is different from a deployed and measured system.

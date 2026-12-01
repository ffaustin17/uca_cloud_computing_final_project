# Documentation map

## Project and handoff

- [PROJECT_SPEC.md](PROJECT_SPEC.md): static scope, functional semantics, cloud mechanisms, evaluation requirements.
- [PROGRESS.md](PROGRESS.md): living milestone status, checks, limitations, handoff instructions.
- [ARCHITECTURE.md](ARCHITECTURE.md): logical/physical design and failure boundaries.
- Root [AGENTS.md](../AGENTS.md): repository working agreement.

## Component documentation contract

Each of the shared backend, API, publisher, worker, and frontend must have a README and architecture/navigation document. Backend application contracts must distinguish HTTP operations from message interfaces, metrics, configuration, lifecycle, and failure behavior. API documentation must include ownership rules, examples, status codes, and generated OpenAPI where applicable.

Component links and exact execution commands will be added as those components are implemented. Report all verification honestly; source/configuration availability is different from a deployed and measured system.

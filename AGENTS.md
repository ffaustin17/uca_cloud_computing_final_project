# Agent working agreement

Read these files before changing this repository:

1. [Project specification](docs/PROJECT_SPEC.md): durable intent and accepted requirements.
2. [Progress and handoff](docs/PROGRESS.md): actual state, verification, next steps, blockers.
3. [Architecture](docs/ARCHITECTURE.md) and the README/ARCHITECTURE/API files for affected components.

This is an individual CSCI 6397 cloud computing prototype. The architecture and measured cloud behavior are the product. Preserve the outbox, manual acknowledgement, idempotent persistence, immutable snapshot, and user-isolation boundaries. Do not replace the broker with in-process background tasks.

## Workflow

- Work in small, reviewable commits. The user explicitly authorizes local commits. Inspect the diff and run relevant checks before each commit; never commit credentials, generated environments, or fabricated measurements.
- Keep `docs/PROJECT_SPEC.md` stable unless an accepted requirement changes. Record actual progress, commands, results, limitations, and the next concrete action in `docs/PROGRESS.md` as work proceeds.
- Keep READMEs, architecture navigation, HTTP/event contracts, and examples synchronized with code. Label planned behavior as planned. Never describe an untested deployment as verified.
- Use professional docstrings/comments to explain invariants, transaction boundaries, concurrency, retry/ACK decisions, failure windows, and non-obvious choices. Avoid narrating obvious syntax.
- Run meaningful tests for ownership, snapshots, export modes, outbox recovery, duplicate deliveries, worker failure after commit, and real PostgreSQL/RabbitMQ integration. SQLite is not evidence of PostgreSQL concurrency semantics.
- Keep one backend package and separate API/publisher/worker processes. Worker count means consumer pods, not VM count.
- Pin dependencies/images and record build/deployment instructions. Docker Compose is development/integration infrastructure; the final evaluation target is VirtualBox Ubuntu + K3s.
- Keep application user operations separate from operator scenario control. Never give an application JWT cluster privileges.
- Do not deploy paid cloud infrastructure or claim cloud results without recording the agreed scope, cost bounds, and actual evidence. Public publishing/pushing is separate from authorized local commits.
- Do not change VM configuration or existing user workloads casually. Check current state and preserve unrelated work.
- If blocked, finish independent work and record the precise blocker and reproduction. Do not silently replace a required mechanism with a mock.

## Before handing off

Update `docs/PROGRESS.md` with the last completed milestone, tests and their environment, uncommitted changes, known failures, and the next steps in priority order. Confirm `git status` and report commit boundaries. Read local child instructions if introduced later.

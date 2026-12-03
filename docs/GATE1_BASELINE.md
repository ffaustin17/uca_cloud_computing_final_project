# Gate 1 local baseline results

Executed December 3, 2026 against source commit 2680e51. Gate 1 checks the existing implementation and defines the new controller contract; redesigned behavior remains planned.

## Environment inventory

| Item | Observed value |
| --- | --- |
| CPU | Intel Core i7-8650U, four physical cores/eight logical processors |
| Windows usable RAM | 15.88 GiB |
| Available RAM before Docker startup | 7.89 GiB; availability varies with active applications |
| Free C drive space at inventory | 94.94 GiB |
| Python / uv | 3.13.1 / 0.11.2 |
| Node / npm | 24.15.0 / 11.12.1 |
| Docker engine / Compose | 27.4.0 Linux engine / 2.31.0-desktop.2 |
| VirtualBox | 7.2.16r174877 |
| Existing classroom VM | CSCI4335-VM01, powered off, configured two vCPU/four GiB with NAT and host-only adapters |

The existing VM's configured guest type is Ubuntu 25.04; its installed guest OS was not booted or reverified. VBoxManage and hardware queries required execution outside the restricted shell. No VM settings or networks were changed. Helm is not on PATH; a pinned installation needed for Kubernetes deployment belongs in the AWS bootstrap. The user subsequently excluded further VirtualBox/local Kubernetes work.

Docker Desktop initially was off. Starting it resumed four unrelated containers under their existing restart policies. No test/operator mutation targeted those containers; later read-only inventory observed them exited. Existing timesheet/timeflow projects and volumes were preserved. After stopping the Gate 1 stack, docker ps returned no running containers and the Docker Desktop session started for verification was stopped with docker desktop stop. AWS was not contacted or changed.

## Test isolation and images

Built fresh source images under timesheet-lab/gate1-backend:20261203 and timesheet-lab/gate1-frontend:20261203. The migration, API, publisher and worker containers all used backend image identity sha256:54a985892e5605e9b711284905f0953bca50fa76208809bfa63a2d4aaa5d761b. Existing 0.1.0 image tags were preserved.

Used Compose project timesheet-gate1-20261203 with new postgres-data/rabbitmq-data volumes and the following loopback ports:

| Service | Host port |
| --- | --- |
| PostgreSQL | 45432 |
| RabbitMQ AMQP / management | 45672 / 45673 |
| API / frontend | 48000 / 48080 |

Integration fixtures targeted only gate1_test and exports.test in this isolated broker. Browser traffic used the separate application database timesheet. Generated JWT configuration is in ignored artifacts, never in source/output. The original local database port 5432 belonged to an unrelated project when Docker resumed it, so reusing the default ports would have been inappropriate.

Evidence/configuration is under ignored artifacts/gate1-baseline-20261203/: compose.override.yaml, private.env, integration.txt, browser.txt, happy-path.json, compose-status.json and browser-run/artifacts/browser/. The existing artifacts/browser/ screenshots and CSV were preserved by launching the browser test from a separate working directory and overriding its runner output path.

## Source and dependency checks

- backend/.venv/Scripts/ruff.exe check .: passed.
- backend/.venv/Scripts/python.exe tools/generate_openapi.py --check: snapshot current.
- From backend, .venv/Scripts/python.exe -m pytest -m "not integration" -q: two passed, six deselected, 12.20 seconds.
- uv pip check against backend/.venv: all 41 installed packages compatible.

No dependencies, lockfiles or application source were changed.

## Real service integration checks

Built/started the isolated Compose stack from infra/compose.yaml plus the ignored override, using its private environment file and explicit project name. Created gate1_test in that PostgreSQL instance. Set TEST_DATABASE_URL and TEST_AMQP_URL only in the test process to the isolated endpoints, then ran pytest -m integration -q from backend.

Six passed, two deselected in 11.69 seconds. Tests cover ownership boundaries, immutable range-clipped snapshots, empty selections, consolidated task count, concurrent duplicate persistence, actual AMQP publication/redelivery and durable intent after publication failure, plus invalid input rejection. These tests use real PostgreSQL and RabbitMQ. The direct worker-function recovery test does not establish an external process crash/restart; that remains a Gate 4 scenario.

Three deprecation warnings remain: one Starlette/httpx TestClient warning and two Pika BlockingConnection warnings. They did not fail the checks and were not changed during baseline establishment.

## Frontend and browser checks

npm run build passed: TypeScript and Vite 7.3.8 built 44 modules. The existing Playwright workflow passed in headless Edge with LAB_UI_URL=http://127.0.0.1:48080 and LAB_BROWSER_TIMEZONE=America/Chicago: one test, 19.1 seconds total, 15.2 seconds test time.

The browser created its own account, three jobs and an eight-hour entry, generated separate and consolidated exports, verified selection/empty output, downloaded a CSV and captured desktop/mobile screenshots.

An additional read-only check verified the downloaded one-row Acme CSV contains November 2, 09:00-17:00 with -06:00 offsets and 28,800 seconds. Its SHA-256 is 74b2a24364c7f0fbe1203a5b513d2cb0249fe2df36a7877ef2b872c864e8488c and its bytes match persisted output. All three application tasks have one result each, with zero unfinished tasks and pending outbox records. Frontend and API readiness returned HTTP 200.

The first ad hoc cross-check incorrectly expected checksum uniqueness and failed because separate and consolidated output can contain identical rows/bytes. Corrected the evidence check to verify result uniqueness by task ID. The corrected check passed with two matching byte sequences across distinct exports; no application fix was needed. The correction is retained in happy-path.json.

## Withdrawn local VM proposal

The initial Gate 1 write-up proposed a local VM allocation. The user rejected further VirtualBox/local Kubernetes setup on December 3 because earlier attempts were unreliable and time-consuming. That proposal and its memory preconditions are withdrawn. No VM or disk was created, started or reconfigured.

The final observed available RAM was 8.36 GiB after Docker shutdown settled. This is inventory evidence, not a requirement to boot local VMs. Future local gates use isolated Docker Compose projects and preserve other workloads.

Gate 6 verifies application rehearsal/fixed-worker behavior with Compose and validates cloud artifacts statically. Genuine K3s/KEDA, pod scheduling, cross-node networking/storage and one-to-four automatic scaling are AWS-only acceptance checks in Gates 9-10. Local timing remains separate from AWS performance evidence.

## Contract and handoff

[DEMO_CONTROL_CONTRACT.md](DEMO_CONTROL_CONTRACT.md) defines the private HTTP control channel, actor permissions, session lifecycle, desired/applied revisions, live publisher settings, traffic scheduling, command idempotence, interruption behavior and independent operator fault restoration. Those interfaces remain unimplemented until Gate 3.

Gate 1 remains complete under the corrected environment scope: isolated Compose baseline checks passed, the stack was stopped with volumes retained, application source remained unchanged and the controller contract is recorded. Next is Gate 2: fixture generation and processing calibration. No local Kubernetes prerequisite remains. Live controls, actual AWS Kubernetes verification, replacement resources, latest old-lab exports and backup restoration remain later gates.

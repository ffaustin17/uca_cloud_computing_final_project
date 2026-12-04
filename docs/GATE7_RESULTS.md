# Gate 7 release acceptance — December 4, 2026

Gate 7 is complete. The frozen release is **gate7-r4**, built from committed
source `5b17763934a660014183ca6d2125ad5c742c2130`. Fresh installation, real update,
data/credential preservation, failure recovery, backup restoration and shutdown
passed locally. Kubernetes artifacts and command ordering passed static checks.
AWS, VirtualBox and local Kubernetes runtime were untouched.

## Frozen release

Bundle location: `artifacts/gate7-20261204/r4/bundle/`.

| Identity | Value |
| --- | --- |
| Source commit | `5b17763934a660014183ca6d2125ad5c742c2130` |
| Backend image ID | `sha256:677f32d78445c9337a88440421fdd9b4344eba35753a41471ee54edb4eaf40db` |
| Frontend image ID | `sha256:083f60de1fca88988a03044e243360092b0386d1616f15c354ed7b9c464d8128` |
| Manifest SHA-256 | `5861a01aed5e84ee958fa91eb83a4e270bffff6b11a2550481aaae74b5c8467c` |
| Inventory SHA-256 | `a834ae28cd721469143e80ddfa292b140f47c9022b1563f3fb0ce798ada5b3ec` |
| Schema head | `0001` |

The bundle has 23 files totaling 642,249,984 bytes. Its images archive is
639,576,576 bytes; tracked source tar is 2,109,440 bytes. Seven Linux/amd64 image
aliases include backend, frontend, PostgreSQL, RabbitMQ, Prometheus, Grafana and
kube-state-metrics. It also contains portable deployment scripts, the Compose
template, monitoring assets and four rendered Kubernetes variants. The source
archive comes from `git archive`, with 250 tracked members. K3s, Helm and KEDA
remain pinned node-bootstrap prerequisites. Build tools, lockfile/configuration
hashes and every image identity are in the manifest. No bundle was hand-edited.

The inventory detects corruption; it is not a signature. [RELEASE.md](RELEASE.md)
documents trusted transfer, private state, installation/update/verification,
same-schema rollback and migration/restore limits. Closure documentation is a
later commit; it does not change the frozen source or images.

## Acceptance evidence

- **Full regression:** 103 passed, six existing dependency warnings, 17.63 seconds
  on Windows/Python 3.13.1 with Docker Desktop 27.4.0. Fourteen tests use real
  PostgreSQL/RabbitMQ, isolated as gate7_test and exports.test. Eight release unit
  tests cover integrity/path/collision refusal, migration failure/resume,
  schema-change refusal, interrupted secret initialization, API-only credentials
  and mounts, migration/controller ordering and complete shutdown. Ruff/format,
  OpenAPI freshness and diff checks passed.
- **Fresh r4 installation:** project timesheet-release-gate7-d, ports 48420..48427,
  loaded archived images, ran migration before starting the application, seeded
  Alice/Bob/Charlie through the API and activated the persistent controller.
  Three users, ten jobs and 2,268 entries; six requests across both export modes
  yielded thirteen independently oracle-checked monthly files. Application,
  controller, monitoring and database identities matched the release.
- **Real updates:** project A ran r1 → deliberately failed r2 migration → repaired
  and explicitly resumed r2 → rollback r1 → roll-forward r3 → update r4. All
  thirteen original files, credentials, volume names, controller identity and
  application-data fingerprint survived. Original JWTs passed through r3; before
  r4, a fresh pre-update JWT baseline was issued as the original thirty-minute
  tokens approached expiry. Those pre-update JWTs also survived r4. Every checked
  foreign-owner download returned 404. The application-data hash remained
  `21b968443e86cce745affca3a476c227bf7384571b8f8915a95457408b8405bd`.
- **Migration failure:** an unknown Alembic revision was injected only into the
  disposable Gate 7 database. The actual deployment CLI stopped at migration,
  retained r1 as the verified release, preserved application data and left
  API/frontend/publisher/worker/controller stopped. Repairing the injected marker
  and resuming the identical target completed successfully. The early dump with
  that deliberately invalid marker remains failure evidence.
- **Final backup restoration:** restored the actual r4-update custom-format dump
  into gate7_restore_test. Schema 0001 and the complete application-data
  fingerprint matched active r4. Backup SHA-256:
  `633daaa0e7d4f9dfc2dbc8f12d6684fb1cec8e46e8518387b55c9ec768188cc7`.
- **Monitoring and isolation:** final r4 installations A/D each had five healthy
  Prometheus targets, the provisioned timesheet-demo Grafana dashboard and working
  frontend/API proxy. Their database/broker/JWT credentials were independent.
  Actual controller environments contained no database, broker or JWT signing
  credentials. API-only seeding mounted only its fixture-artifact directory.
- **Static deployment:** all four final Kubernetes variants and generated phase
  objects passed pinned Kubernetes/KEDA schemas, image alias/pull-policy,
  placement/resource/network-policy and migration-before-application checks.
  No cluster operation ran. Node imports, rollout, network/storage enforcement
  and genuine KEDA behavior remain Gate 9/10 acceptance.
- **Private exclusion:** scanned every final bundle byte against 36 actual
  generated private values across all four installations; zero matches. Source
  members exclude artifacts, local environments, credentials and AWS configuration.
  A real project-name collision was refused before generating credentials.

Application behavior is the rehearsed Gate 6 implementation plus public build
identity. Candidate-to-candidate application image changes also bake the source
and release metadata; these are real image/configuration rollouts without a
claim of a new business feature or new throughput measurement.

## Corrections retained

Initial restricted-sandbox broad tests stalled in Starlette TestClient's AnyIO
portal. Interrupted attempts are retained; the complete run with working local
loopback access passed. Review caught excess backend credentials on the Compose
controller and a broad private seeder mount; r3 corrected both and passed fresh
install/update. The first shutdown audit then caught controllers still running:
Compose's default stop excludes opt-in profiles. R4 includes all profiles and
checks the actual project running-container count before reporting success.
The corrected bundled stop and independent retention audit both passed.

Commit boundaries: 09206f7 implements packaging/version/private deployment;
931663a adds initialization recovery and real artifact acceptance; 6bd9a28 fixes
controller/seeder capability boundaries; 5b17763 fixes verified all-profile stop
and is the frozen release source. R1/r2/r3 are superseded and retained. No public
push occurred.

## Final retention and next gate

All four owned rehearsal projects are stopped with five volumes each retained.
The original timesheet-gate2-20261203 lab remains stopped with all five volumes
and its Gate 6 evidence untouched. Independent audit: **zero running containers**;
the pre-existing Docker engine stays running. Final A/D each have thirteen
correct results and zero unfinished/unpublished work. Private journals, fixture
credentials, JWTs, logs and database dumps stay ignored under
artifacts/gate7-20261204/. Sanitized evidence hashes are in its public-inventory.json.
The retained Gate 6 recordings/screenshots and measured runs remain the fallback.

Gate 8 is next: export the old-cloud evidence and backup under the recorded
allowance, verify archive/restore, inventory exact old resources and review the
replacement configuration, credit/spending bounds and retirement scope. Cloud
execution requires the concrete agreed scope. No new infrastructure spending or
old-resource destruction was performed here.

# Gate 7 release acceptance — December 4, 2026

Gate 7 acceptance is in progress. Everything here is local Docker Compose or
offline artifact validation. No AWS, VirtualBox or local Kubernetes runtime was
used. Gate 6's stopped lab, data and evidence remain untouched.

## Release boundaries

Initial implementation: 09206f7. Candidate gate7-r1 was built from that exact
tracked Git archive; generated environments and private runtime files were never
build inputs. Its application tags were removed before loading the archived
images into a fresh owned project. Transfer used a copied bundle directory.

Candidate gate7-r2 comes from 931663aee759c22af9e4698e3435e1867ebbe295. It adds
atomic/resumable initial secret creation, explicit build-tool provenance and
acceptance tools. Application code is the same as r1; the new app image identity
reflects baked release/source metadata. This tests a real image/configuration
rollout and installer revision, with no claim of a functional application upgrade.

R2 is superseded as the final release. Review caught shared backend credentials
being passed to the API-only Compose controller and an overly broad private
seeder mount. Neither process used the extra credentials. The r3 candidate
restricts credentials to application/migration roles and mounts only fixture
artifacts into seeding; verification checks the actual running controller
environment. This correction must pass a new clean installation and update.

Each bundle includes the tracked source tar, seven exact Linux/amd64 image
aliases in images.tar, portable standard-library deployment tools, Compose
template, monitoring assets and four rendered Kubernetes variants. Manifest and
inventory SHA-256 values freeze content. K3s/Helm/KEDA are explicit separately
pinned bootstrap prerequisites. The inventory detects corruption; it is not a
signature. [RELEASE.md](RELEASE.md) documents operations and recovery limits.

## Observed acceptance

Superseded candidate gate7-r3 is frozen from
6bd9a28bf5d4917a8f04abb8656faa9cc1c78e72. R3 clean installation and update both
passed. Application behavior remains the rehearsed Gate 6 code plus public
version reporting; installer credential/mount boundaries are corrected.

| Identity | Value |
| --- | --- |
| Backend image ID | `sha256:2028c486146bbce72d41be041a8073dbc80f29ad0f36dbc6c78ead569f10675e` |
| Frontend image ID | `sha256:02a4b44c8e048b3a1cff3861e5003d49b66d2297dae5dc59bf0a73434debebe2` |
| Manifest SHA-256 | `2ac580f7324079bf00c3425ba5f761de38711b8031ef885b1b07491325a97138` |
| Inventory SHA-256 | `773d9141cf5489ff1414e60be2c8f711e8d7ba46f36a15bf93d88073ebac0f94` |
| Schema revision | `0001` |

Bundle: artifacts/gate7-20261204/r3/bundle/. Images archive: 639,580,160 bytes;
tracked source tar: 2,109,440 bytes. The complete bundle has 23 files totaling
642,252,997 bytes. Both public build identities and actual container images
matched r3 at verification.

- Fresh r1 project timesheet-release-gate7-a, loopback ports 48120..48127:
  migration completed before app startup; three users, ten jobs and 2,268 entries
  seeded through the API; persistent controller activated. Actual image IDs,
  database revision 0001 and both HTTP build identities matched the release.
- Six monthly requests across Alice/Bob/Charlie and both export modes produced
  thirteen independently oracle-checked files. Existing bearer tokens downloaded
  every result; cross-owner download attempts returned 404.
- Real migration failure: injected an unknown Alembic revision only in the new
  disposable Gate 7 database. The actual r2 deployment CLI failed at migration,
  preserved the r1 verified pointer and application-data fingerprint and kept
  API/frontend/publisher/worker/controller stopped. Repaired the injected version
  marker and explicitly resumed the identical r2 target. Migration/application
  startup/verification completed in order. All thirteen original downloads,
  old JWTs, ownership boundaries, credentials, controller identity and volume
  names survived. Schema remained 0001.
- Full backend regression after the credential-boundary correction: 102 passed, six existing
  dependency warnings, 21.73 seconds. Includes fourteen real PostgreSQL/RabbitMQ
  integration tests, with gate7_test and exports.test isolated from fixture data.
  Seven release unit tests cover tamper/path/collision refusal, migration failure
  and explicit resume, schema-change rejection, initial-secret interruption and
  Kubernetes migration/controller ordering and controller/seeder credentials/mounts.
- Ruff/changed-file format and OpenAPI freshness checks passed. All four r1
  release variants and generated phases passed pinned Kubernetes/KEDA schemas,
  image alias/pull-policy, placement/resource/network-policy and migration-order
  checks. These are static results; no cluster rollout or KEDA behavior is implied.
- Final r2 static validation also passed for all four variants and their staged
  objects. Scanned every bundle file (642,239,565 bytes, including source/image
  archives) against the nine actual generated private values: no matches. All
  249 tracked source archive members exclude generated environments, private
  directories and local AWS configuration.
- Observed sequence in project A: r1 install → intentionally failed r2 migration
  → repaired/explicitly resumed r2 → same-schema rollback r1 → roll-forward r3.
  All thirteen original files, original JWTs, credentials, controller identity,
  volumes and application-data fingerprint survived every successful transition.
  Data hash: `21b968443e86cce745affca3a476c227bf7384571b8f8915a95457408b8405bd`.
- Final valid update backup restored into disposable gate7_restore_test. Schema
  revision and full application-data fingerprint matched the active r3 database.
  Backup SHA-256: `352fa6a4b4211a76a2c9a98cbaeb857adffdbf9cbd74d76e4497f0e7158e48ab`.
  The earlier fault-injection dump remains failure evidence, with its deliberately
  invalid Alembic marker; it is not the retained known-good restore baseline.
- Fresh r3 project timesheet-release-gate7-c, ports 48320..48327: independent
  credentials/volumes, correct migration ordering, API-only fixture seeding,
  controller activation and thirteen oracle-checked monthly files passed.
  A real project-name collision was refused before generating credentials.
- All four final r3 Kubernetes variants and phase objects passed the same pinned
  static checks. All 23 r3 files, including archives, passed the nine-value private
  exclusion scan; all 250 tracked source members exclude generated environments
  and private paths. No final bundle was hand-edited.

Initial broad tests stalled inside the restricted sandbox's Starlette TestClient
AnyIO portal. Both interrupted attempts are retained. The complete rerun with
working local loopback access passed; the stall was not counted as acceptance.

## Remaining acceptance

R3 monitoring/credential audit passed. The stopped-state audit found opt-in
controllers still running: Compose's default stop excludes their profile. R4
will include all profiles and assert actual owned running-container count zero.
Eight release unit tests, including shutdown refusal on a remaining container,
pass. The corrected stop has already been exercised against the owned r2/r3
projects. Final r4 clean installation/update, identity/static checks and stopped
retention are pending. R3 is retained as superseded evidence.

## Retention and next gate

Raw/private deployment logs, fixture credentials, acceptance JWTs and database
dumps stay under ignored artifacts/gate7-20261204/. Sanitized evidence contains
counts, public identities and checksums only. No credential is committed or
published. No cloud resources were changed and no public push was made.

Gate 8 separately requires old-cloud evidence/archive export, an isolated backup
restore, exact replacement identities/resources and reviewed spending/retirement
scope. Gate 9/10 must establish real Kubernetes installation, network/storage
behavior, KEDA scaling and cloud measurements.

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
- Full backend regression after final source changes: 101 passed, six existing
  dependency warnings, 17.14 seconds. Includes fourteen real PostgreSQL/RabbitMQ
  integration tests, with gate7_test and exports.test isolated from fixture data.
  Six release unit tests cover tamper/path/collision refusal, migration failure
  and explicit resume, schema-change rejection, initial-secret interruption and
  Kubernetes migration/controller ordering.
- Ruff/changed-file format and OpenAPI freshness checks passed. All four r1
  release variants and generated phases passed pinned Kubernetes/KEDA schemas,
  image alias/pull-policy, placement/resource/network-policy and migration-order
  checks. These are static results; no cluster rollout or KEDA behavior is implied.
- Final r2 static validation also passed for all four variants and their staged
  objects. Scanned every bundle file (642,239,565 bytes, including source/image
  archives) against the nine actual generated private values: no matches. All
  249 tracked source archive members exclude generated environments, private
  directories and local AWS configuration.

Initial broad tests stalled inside the restricted sandbox's Starlette TestClient
AnyIO portal. Both interrupted attempts are retained. The complete rerun with
working local loopback access passed; the stall was not counted as acceptance.

## Remaining acceptance

Fresh r2 install, failed migration/resume, update/rollback/roll-forward data and
credential preservation, private backup restore, final artifact inventory and
stopped retention are still pending. Update this record from actual evidence.

## Retention and next gate

Raw/private deployment logs, fixture credentials, acceptance JWTs and database
dumps stay under ignored artifacts/gate7-20261204/. Sanitized evidence contains
counts, public identities and checksums only. No credential is committed or
published. No cloud resources were changed and no public push was made.

Gate 8 separately requires old-cloud evidence/archive export, an isolated backup
restore, exact replacement identities/resources and reviewed spending/retirement
scope. Gate 9/10 must establish real Kubernetes installation, network/storage
behavior, KEDA scaling and cloud measurements.

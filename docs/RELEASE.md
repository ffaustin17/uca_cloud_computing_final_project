# Versioned release packaging

Gate 7 builds transferable Linux/amd64 application images from a clean committed
Git tree. The source tar, Compose template, four rendered Kubernetes variants,
monitoring assets and portable deployment tools have a SHA-256 inventory. The
manifest identifies the commit, schema head, image IDs, lockfile hashes and tools.
The exact built images are saved, including PostgreSQL, RabbitMQ, Prometheus,
Grafana and kube-state-metrics. K3s, Helm and KEDA are separately pinned node
bootstrap prerequisites. This is an application release, with no operating-system
or full offline cluster installer. Image tags pin the output; archived image IDs
and checksums freeze the actual resolved content of upstream version tags.

## Build

Use a clean checkout with Docker/buildx/Compose, kubectl, Python 3.12+ and PyYAML
6.0.3. Commit reviewed changes first. From the project root:

```powershell
uv --offline --cache-dir artifacts/uv-cache run --no-project --with PyYAML==6.0.3 python tools/package_release.py --version gate7-r1 --output artifacts/gate7-20261204/r1
```

Build contexts come exclusively from `git archive HEAD`, never generated local
environments or private files. The builder refuses dirty Git state, existing
output directories and existing application release tags. Keep the complete
`bundle` directory and record its manifest and inventory hashes separately. The
inventory detects corruption; it is not a digital signature. Only run deployment
scripts from a trusted release. Never edit an existing bundle to repair it: fix
source, commit and produce a new version.

## Fresh local installation

Transfer the bundle to a separate directory. Keep private runtime state outside
the bundle in a directory accessible only to its operator. Windows permissions
inherit from the parent directory; use a user-private location. On POSIX the
installer creates its private directory/files with restrictive modes.

```powershell
python C:/path/to/bundle/deploy.py install --deployment C:/private/lab --project timesheet-release-rehearsal --port-base 48120
python C:/path/to/bundle/deploy.py verify --deployment C:/private/lab
python C:/path/to/bundle/deploy.py status --deployment C:/private/lab
```

Eight loopback ports starting at the base serve PostgreSQL, AMQP, RabbitMQ
management, API, frontend, operator controller, Grafana and Prometheus. With the
example base: app 48124, controller 48125, Grafana 48126 and Prometheus 48127.
Passwords and tokens are generated independently in private files. The runtime
Compose file and command log contain credentials and remain private. The bundle
contains no application credentials. Named volumes and containers carry an
installation ownership label. A colliding project is rejected before mutation.

The installer loads archived images and checks exact Docker IDs, starts the two
stateful services, runs a disposable migration, starts the application, prepares
Alice/Bob/Charlie through the ordinary API, then activates the persistent operator
controller. Publisher, API, worker and controller share one backend image but run
as separate processes. Controller tokens remain separate from application JWTs.
The controller receives API fixture credentials and its operator tokens. Database,
broker and JWT signing credentials stay with application/migration roles. The
API-only seeder mounts only its private fixture-artifact directory. Verification
checks the running controller environment for this credential boundary.
Grafana is provisioned with the existing dashboard. Its initial admin password is
in `grafana.token`; operator/publisher tokens are separate. Fixture credentials
are in `artifacts/fixture.json`. The installer does not create a Grafana service
account or operator recovery configuration; presenter tooling setup is a separate
operator step using the existing runbook.

Verification checks both public HTTP build identities, running container image
IDs/health, preserved secret fingerprints and the actual Alembic head. API
`GET /version` and frontend `/version.json` expose only release and source commit.
Development images report `development`/`unknown`.

## Update, interruption and rollback

Stop presenter traffic, finish any recovery scenario and drain the workload first.
Use a new immutable bundle against the same private directory:

```powershell
python C:/path/to/new-bundle/deploy.py update --deployment C:/private/lab
python C:/path/to/new-bundle/deploy.py verify --deployment C:/private/lab
```

The installer closes admissions, drains accepted work, stops consumers safely,
records a private PostgreSQL custom-format dump, runs migration before starting
new application containers and compares an all-row data fingerprint. Existing
credentials, results, snapshots, controller journal and monitoring volumes stay
in place. The active release pointer advances only after verification succeeds.
An update may be a metadata-only repackaging of the same source; record this
explicitly rather than treating it as a functional upgrade.

An interrupted install/update retains its pending target and phase. Resolve the
recorded error privately and repeat the same action with `--resume` and the
identical bundle. Never delete the private journal or regenerate passwords to
recover. Application startup does not follow a migration failure. Inspect
`commands.private.log` and the journal; logs/backups can contain private data.
If interrupted before a pending target is recorded, inspect the recorded phase
and restore the previous healthy application before retrying. Use `status` to
identify the last verified release and pending operation.

For the same schema, roll back by invoking `update` with the previous trusted
bundle, then verify it. This preserves new data and is subject to the same drain,
backup and fingerprint checks. Schema-changing updates are rejected by this
generic helper. They require a migration-specific compatibility/backup/restore
procedure and acceptance evidence. Never automatically run Alembic downgrade or
restore an old dump over newer accepted work. A database restore is a separate
operator decision with a defined recovery point and potential data loss.

```powershell
python C:/path/to/bundle/deploy.py stop --deployment C:/private/lab
```

Stop includes every Compose profile and verifies that no owned container remains
running before reporting success. It retains containers and volumes. No release command removes volumes, prunes
Docker, provisions cloud infrastructure or manages unrelated workloads.

## Planned Kubernetes rollout

Prepare static phases with no cluster access:

```powershell
python C:/path/to/bundle/deploy-kubernetes.py --output C:/private/rollout-plan --overlay demo-static-one
```

The generated `commands.json` is an ordered operator procedure, not an automatic
cloud deployment. Foundation → stateful readiness → unique migration Job and
successful wait → application readiness → fixture Secret → controller activation.
First install keeps publisher control disabled until API fixture preparation and
creation of `demo-control-secrets` with `fixture-json`, `operator-token` and
`publisher-token`. Preserve `lab-secrets` using the historical deployment
helper's credential contract; do not invoke that helper's old overlay rollout.
It must contain independent database/broker/JWT/Grafana credentials and DSNs.
Seed accounts through the private forwarded API using the packaged backend
source or image. Application JWTs never receive cluster privileges.

On both nodes import `images.tar` using `sudo k3s ctr -n k8s.io images import`,
then verify content/platform and aliases before applying. App/system manifests
use the bundled aliases and pull policy Never. Verify role labels, persistent
storage, KEDA prerequisites, network policy and headroom. For updates stop new
admissions, drain, quiesce all app/controller workloads and retain a checked
database backup before migration; preserve Secrets/PVCs. If migration fails,
stop there. Retain failed Job output. Reconcile a failed Job deliberately before
retrying; never reuse a successful old migration as evidence of a new migration.

Only the generated phase objects and command ordering are locally validated.
Actual node imports, installation/rollout, KEDA decisions and cloud measurements
remain Gate 9/10 work. Static manifests do not establish cloud readiness.

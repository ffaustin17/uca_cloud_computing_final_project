# Evidence for reliability and scalability in event-driven document generation

These records support the project report's December 2026 experiments. They were
collected on December 1, 6 and 7 and exported from retained evidence on December 10.
No experiment was rerun to create this public package. The accompanying repository
contains the application, infrastructure, workload fixture and verification code.

## Claim-to-record index

| Report material | Public evidence | Recorded observation |
| --- | --- | --- |
| Workload and browser path, Section 5.1 | [browser-check.json](browser-check.json), [actual synthetic download](browser-export.csv) | 738 rows; downloaded bytes match the captured browser checksum |
| Recovery table and Figure 04 | [recovery-runs.json](recovery-runs.json) | Publisher/broker/worker scenarios verify 21/13/10 tasks; outbox maxima 21/13 during publisher/broker interruption |
| Commit-to-acknowledgement recovery | Target-task events and final database results in [recovery-runs.json](recovery-runs.json) | Exit +0.077 s, redelivery +1.978 s, acknowledgement +2.180 s; one checksum-correct 284-row target result |
| Elasticity, Figure 05 | [scaling-sessions.json](scaling-sessions.json), [queue-series.json](queue-series.json) | 76/79 requests and 147/150 verified tasks; Ready counts 1, 2, 3, 4, 3, 2, 1 |
| Earlier comparison, Figure 06 | [allocation-trials.json](allocation-trials.json) | Three trials per condition; mean completion 88.87/44.77/53.11 s; fixed-one/fixed-two duration ratio 1.985 |
| Placement, allowed/denied paths and integration | [deployment-checks.json](deployment-checks.json) | Three nodes; two worker pods per compute agent at four replicas; denied probe paths; 13 integration tests passed |
| Failure/correction history | [recovery-outcomes.json](recovery-outcomes.json) | Selected and nonselected outcomes with recorded stage changes; only the three identified clean runs populate the report's recovery table |
| Source integrity and projection | [provenance.json](provenance.json) | Original archive/member digests and SHA-256 hashes of every exported data/plot file |

The application source for the evaluated release is commit
`5b17763934a660014183ca6d2125ad5c742c2130` (gate7-r4). Cloud operator/configuration
corrections are recorded in commits `e546316` and `1a50ed2`. The repository's
[cloud architecture](../../docs/ARCHITECTURE.md), [deployment record](../../docs/AWS_REBUILD.md),
[fixture](../../docs/DEMO_DATA.md) and [progress](../../docs/PROGRESS.md) provide context.

## Inspect the observed behavior

![Recorded queue demand and desired/Ready workers](elasticity.png)

The shaded interval marks the observed burst profile. Queue samples and replica
samples were collected independently. The diagram preserves the recorded samples;
missing observations are not filled. This is the second three-node session, beginning
December 7 at 13:41 UTC.

![Earlier fixed and automatic worker comparison](earlier_comparison.png)

Bars show means and whiskers show observed minima/maxima across three trials per
condition. This earlier two-node workload used forty header-only tasks with a
two-second modeled delay, distinct from the later nonempty-history workload.

## Verify without cloud access

From the repository root, with Python 3.12 or newer:

```powershell
python tools/report/verify_public_evidence.py
```

The verifier needs only the standard library and these committed files. It checks
file hashes, recomputes all nine trial means/rates and the duration ratio, counts
verified tasks, checks final recovery state and target-task checksum identity,
computes nanosecond-log event intervals, derives Ready transitions, and checks the
738-row CSV against its captured checksum. It checks the records' internal consistency;
it does not connect to or infer the current condition of the cloud deployment.

To regenerate the report's plots using the public data and the report drawing tools:

```powershell
python tools/report/verify_public_evidence.py --figure-data artifacts/public-report/figure-data.json
python tools/report/build_figures.py --evidence artifacts/public-report/figure-data.json --output-dir artifacts/public-report/figures
```

The drawing tool additionally uses ReportLab, Times New Roman font files and Poppler;
its paths document the Windows runtime used for the submitted report. Plot data can
also be read directly from the JSON files in other analysis tools.

## Scope and retained provenance

The exporter uses explicit field selections. It publishes task/request identifiers,
timestamps, counts, checksums, selected control values and recorded verification
outcomes. Credentials, access tokens, connection URLs, actual host/node identifiers,
user identifiers and free-form private logs are excluded. Node placement uses role
aliases. The CSV contains the fictional work history seeded for Alice, including
fictional job labels and notes from the fixture.

These are selected fields from retained experiment records, not complete raw
operational archives. `provenance.json` identifies the original archive digests and
member digests so the projection can be compared with retained originals. The
maintainer-only [exporter](../../tools/report/export_public_evidence.py) requires those
local archives; a fresh clone can run the public verifier without them.

Publisher and broker observations verify acceptance and eventual correct outputs
through the selected process interruptions. The worker trial targets the after-commit,
before-acknowledgement failure window. Scaling sessions use modeled service time and
different admission totals, establishing functional elasticity. Earlier trials support
their separate controlled concurrency comparison. These records do not establish
production CPU throughput, node/disk-loss availability or managed-service billing savings.

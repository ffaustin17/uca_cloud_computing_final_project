# Progress and handoff

Updated: 2026-12-10 (America/Chicago). Read PROJECT_SPEC.md for accepted intent; this file records actual execution.

## GitHub publication December 6 2026

The user authorized the credential review and initial push. Published main to
https://github.com/ffaustin17/uca_cloud_computing_final_project with all existing
commit history preserved; the first remote head is 3154d4d61ae2a9cbdfa53443452201f39003f22d.
The GitHub repository is public. Native git push succeeded and main now tracks
origin/main. No other branch, tag, release or image asset was published.

Official Gitleaks v8.30.1 was downloaded into ignored artifacts and verified
against its release checksums (Windows archive SHA-256
d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e).
Default-rule all-history scan: 59 commits, no leaks. An independent comparison
read all 508 reachable Git blobs (8,010,119 bytes) against 48 retained private
patterns, including local credentials and the dedicated SSH private key: zero
matches. No private artifacts, actual .env, .pem or .key paths were found in the
reviewed history. The initial known-value pass flagged only RELEASE_PLACEHOLDER
in two package_release.py versions; reviewed this fixed credential-free template
sentinel, excluded it explicitly and retained both reports. No real credential
exception or history rewrite was needed. Redacted logs and scan reports remain
under ignored artifacts/publish-20261206/.

This handoff adds documentation only. Run the scanner on the handoff commit,
push it and verify exact local/remote main equality and clean Git status. No
application tests are needed for the unchanged application. AWS resources and
the frozen gate7-r4 bundle remain unchanged. Next: use the published source for
the fresh AWS deployment once sign-in/resource scope are ready; private runtime
files stay local and tested image artifacts require separate delivery.

## GitHub remote configured December 6 2026

The user supplied https://github.com/ffaustin17/uca_cloud_computing_final_project.git
for source delivery. Configured origin fetch/push URLs to that address without
changing local branches or history. git ls-remote origin succeeded and advertised
no refs: the repository is reachable and empty. The first restricted-network
attempt failed with getaddrinfo thread startup; the local-shell retry succeeded.
No commits, tags, releases or image assets were pushed. Tracked-file/history
credential review and the initial push remain next publication steps. Only this
progress record changed in the working tree; a local documentation commit follows.
No application test is needed for remote configuration/documentation. No AWS action.

## Current milestone

The report's evidence is published on GitHub with an offline verifier. Reference
[5] visibly displays the repository URL, whose README links the public evidence.
Published index/provenance/verifier blobs match the reviewed local files.
The report retains the user's hard ten-page cap, including references.
It grounds the event-driven reliability/scalability argument in a familiar
timesheet-export experience, preserving conceptual examples while trimming
repeated implementation detail. Earlier nine- and twelve-page editions remain preserved.
See [report navigation](report/README.md) and [REPORT_PLAN.md](REPORT_PLAN.md).
The earlier cloud-readiness statements below are historical December 7 evidence;
no current AWS state is inferred and no resources were accessed or started for
this report task.

## GitHub evidence published and verified December 10 2026

Published commit 507795c8f64cb4d21cec973575f30bbcf7dfe744 to origin/main by
fast-forward, bringing the twelve previously local commits and the new evidence/
citation commit onto GitHub. No force push or history rewrite. The repository is
public. GitHub connector reads of main returned matching Git blob SHAs for the
evidence index (6587d630b3f100ce8f54a8e29536066160a7f9ae), provenance manifest
(c9b65f629faa951e127bb278cd17b3eaf4fc3a1d) and standalone verifier
(786ba93784f139e35ee9550d2c8a84124edac1e1). Public navigation starts at
https://github.com/ffaustin17/uca_cloud_computing_final_project/tree/main/evidence/report-20261210.

Publication checks: Gitleaks scanned all 73 commits with no findings. A separate
known-value pass checked 620 reachable blobs (11,916,515 bytes) against 52 local
private patterns from 75 private files: no matches or forbidden paths. The sole
reviewed nonsecret exclusion remains RELEASE_PLACEHOLDER, the release-template
sentinel. No raw private archives, credential files or runtime environments were
published. The selected data/fictional CSV and two plots total about 534 KB.

An isolated fresh-clone-shaped directory containing only the public evidence and
verifier passed without private archives. Both empirical plots regenerated from
public measurements are byte-identical to the report plots. All eight report tools
pass Ruff checks. Source/table data remain unchanged; no new measurement or cloud
operation was introduced.

The revised DOCX/PDF passes --max-pages 10, canonical-prose matching, fifteen distinct
reference URLs, six figures, two tables, typography and geometry checks. Pages 1-9
are byte-identical to the previously inspected ten-page edition; the changed page
10 was visually inspected with the explicit GitHub URL and fits cleanly. Final
files are under artifacts/report-github-evidence-20261210/final/. The delivery ZIP
also contains the public evidence tree and verifier/drawing tools for offline use.
The source register records the GitHub publication check separately from the earlier
HTTP checks of the same reference URLs.

Commit boundary: 507795c contains the public evidence, tools, revised citation and
navigation. A follow-up documentation commit records verified publication and final
handoff. Next: user review of the updated ten-page report; no evidence-publication
blocker remains. Any resumed cloud rehearsal still needs a current-state check.

## GitHub evidence package prepared December 10 2026

The user requested the GitHub repository as the project's own evidence citation,
including evidence in that repository. This authorizes publication of the reviewed
evidence and synchronized project sources. The repository is public; refreshed
origin/main and confirmed twelve local commits are ahead with no remote-only commits.
The outgoing source/history requires credential review before its fast-forward push.

Prepared evidence/report-20261210/ with nine controlled allocation summaries, three
selected recovery runs including observations/checks/verified-download records,
target-worker events, both scaling sessions with per-task verification and samples,
queue series, placement/network/integration results, nonselected recovery outcomes,
and an actual 738-row download from the fictional fixture. Retained source archive/
member hashes and exported file hashes are recorded in provenance.json. Explicit
field selection excludes credentials, URLs, host identities, user IDs and free-form
private logs; node names use role aliases. Complete operational archives remain local.

verify_public_evidence.py checks the committed records without private archives,
recomputes 88.87/44.77/53.11-second means, 1.985 duration ratio, 21/13/10 recovery
tasks, 147/150 scaling tasks and the commit/crash/redelivery/ack timing. It verifies
file integrity and the browser download checksum. build_figures.py accepts this
public-derived data; both empirical plots reproduce byte-for-byte. Public evidence
directory Gitleaks scan passed. Export/verification/drawing tools run successfully;
Ruff checks pass. No application/cloud changes or new experiments.

Reference [5] names the GitHub repository and displays its URL explicitly. Updated
repository/report navigation and added a claim-to-record evidence index. The revised
Word/PDF build is under artifacts/report-github-evidence-20261210/. Next: finish
render/page validation, audit the outgoing history for private values, publish by
fast-forward and verify the public files and repository head before final delivery.

## Scenario-grounded ten-page report December 10 2026

The user imposed a maximum of ten pages and clarified that expansion should ground
concepts and scenarios, especially the abstract/introduction. Updated PROJECT_SPEC.md
and REPORT_PLAN.md with this accepted constraint. The abstract now opens with two
sentences about choosing a timesheet period and receiving the correct file despite
concurrent exports or failure. The introduction begins with a familiar application
workflow, an employee exporting a month of hours for payroll, and the expected user
experience before explaining synchronous month-end contention and timeout uncertainty.

The 2,884-word body/abstract/caption manuscript keeps concrete examples of accepted
but undispatched work, commit-before-acknowledgement recovery, edits during queueing,
bursts exceeding ordinary worker capacity, repeated clicks after lost responses and
uploaded objects surviving failed database updates. Shortened repeated mechanisms,
version lists, process internals, operator detail and troubleshooting narration.
Preserved all six figures, both allocation/recovery tables, numerical evidence,
fifteen source identities, cloud/network/storage/control boundaries, workload-model
disclosures, limitations and managed-service future work. Main prose remains 12 point.
References start on a dedicated final page; citations stay with their preceding word.

Current deliverables live under artifacts/report-ten-page-20261210/final/, with a
six-file Timesheet_Report_Submission.zip one directory above. SCENARIO_REVISION.md
records the editorial choices; LINE_EXPANSION_REVIEW.md is labeled historical for
the twelve-page edition. Earlier report files remain untouched in their own folders.
No new experiments, application changes, cloud operations or measured claims.

Verification: Documents rendering uses the same isolated LibreOffice/Poppler setup
and cleanup-only workaround recorded below. The rendered document has ten pages,
including all references. The strict --max-pages 10 submission check passes, along
with exact canonical-prose/PDF agreement, six numbered captions, two tables, fifteen
reference links, page numbering, geometry, black Times New Roman/Consolas typography
and caption-only italics. All final pages are visually reviewed for figure/table
continuity, captions, reference placement, clipping and overlap. Ruff and diff checks
cover the document-generator change. No application tests were needed for prose,
navigation and document-formatting changes.

Local commit boundary: after bb935a0, the scenario-grounding revision records the
new ten-page text, accepted cap, reference-page/citation formatting, editorial notes
and synchronized navigation/progress. No public push. Next: user editorial review
of the ten-page edition. Cloud-demo rehearsal remains a separate task with an
actual-state check before any operations.

## Sentence-flow expansion completed December 10 2026

The user requested a sentence-by-sentence reading-context review and explicitly
selected explanatory flow over the original 8-9-page range. Recorded that accepted
change in PROJECT_SPEC.md and REPORT_PLAN.md. Reviewed all 188 original body,
abstract and caption sentences across 37 prose paragraphs. The assessment retains
67 ideas, recasts 31, expands 77, moves 5 and merges 8. Each decision and its reason
is recorded against the original sentence in docs/report/LINE_EXPANSION_REVIEW.md.
Short sentences are retained where their meaning and relation are complete.

The revised manuscript has 4,102 body/abstract/caption words and 44 prose paragraphs.
Expansions explain synchronous timeout/retry uncertainty, queue buffering, dual-write
ordering, atomic outbox intent, confirmation/republication, at-least-once processing,
idempotent persistence, retry exhaustion/redrive policy and immutable inputs. The
prototype/cloud sections connect images to processes/pods/nodes, requests to limits,
browser forwarding to Services/overlay paths, and PVC persistence to node locality.
The control-loop and results sections now explain metric units, desired versus Ready
capacity, stabilization, workload verification, modeled service time and the inference
supported by each experiment. Mixed-topic retry/snapshot, publisher/worker, operator/
observability, component-scaling and storage/managed-service passages have distinct
paragraph purposes. Figure 04 now labels acknowledgement of the redelivery directly.

Current outputs: artifacts/report-flow-review-20261210/final/ contains the twelve-page
Word/PDF, sentence-review Markdown and evidence index/data/CSV; a separate ZIP bundles
these six files. The original five deliverables in artifacts/report-20261210/final/
were compared with their saved SHA-256 values and are unchanged. Both editions use
the same measured evidence, fifteen source identities, six figures and two tables.
No experiment, AWS state or new measured result was added. Source identities/table
values/citation order were checked for equality or consistency with the baseline;
the earlier verified URL/source register remains the reference-check record.

Verification: native Documents rendering completed with exit zero using the same
isolated renderer and cleanup-only Windows workaround documented below. Inspected
all twelve full pages; after final refinements, inspected changed pages 3 and 4 again.
The other ten final images match inspected pages byte for byte. Tables stay intact,
captions remain below figures, the conclusion stays together, and no clipping or
overlap was observed. Submission audit passes, including a new exact canonical-prose
match against rendered PDF text, twelve page numbers, six captions, two tables,
fifteen reference links, black text, Times New Roman/Consolas and caption-only italics.
Ruff check/format-check pass for all six report tools; git diff --check passes.

The authoring/figure/packaging/audit tools now accept separate output directories so
revisions preserve earlier deliverables. A maximum-page audit is optional, matching
the accepted expanded scope. No application code or deployment changed, so application
tests and cloud operations were unnecessary. The review ledger, unchanged-evidence
checks, render images and artifact hashes are retained under the new artifact folder.

Local commit boundary: after the baseline report commit 28b66ef, the sentence-flow
revision records expanded text, its review ledger, isolated-output support and this
handoff. No public push. Next: user editorial review of the expanded edition; the
cloud-demo rehearsal remains a separate task requiring an actual-state check.
No required report-revision work remains.

## Report completed December 10 2026

Canonical text, tables, figure placements and fifteen references are in
docs/report/manuscript.json. The final 2,708-word body/caption/abstract draft was
tightened from the saved 3,720-word broad manuscript. Original grayscale figures
cover architectural progression, three-node placement, KEDA/HPA reconciliation,
the recorded commit-to-redelivery sequence, queue/worker elasticity and the earlier
controlled allocation comparison. Two tables document VM allocations and selected
recovery interventions. Earlier and redesigned evidence remain distinctly labeled.

Generated editable Word, matching PDF, evidence index and sanitized JSON/CSV live
under ignored artifacts/report-20261210/final/. The separate submission ZIP
contains these five files, excluding private raw archives and renderer/runtime
files. The evidence index records both archive SHA-256 values, exact selected run
locators and all fifteen source checks. Reference [5] distinguishes public source
from local retained experiment records. Publisher/broker/worker selections verify
21/13/10 tasks; redesigned sessions verify 147/150; earlier means recompute to
88.87/44.77/53.11 seconds and a fixed-one/fixed-two duration ratio of 1.985.

Verification: all fifteen primary/project URLs returned HTTP 200 and were reviewed
for identity, version and claim relevance. Citation/reference coverage is bidirectional
and numbered by first use. The submission audit passes: nine pages, six sequential
bottom figure captions, two tables, fifteen PDF/DOCX reference links, exactly Times
New Roman and Consolas in authored runs, black text, caption-only italics, no em
dashes/internal draft markers, page numbering and in-page text geometry. Ruff check
and format-check pass for all six report tools; git diff --check passes.

Rendered with the Documents renderer and Poppler using bundled Windows Python and
an isolated official LibreOffice 25.8.7 administrative image. Verified MSI SHA-256
ecdb65e76f5e91dc198b8c8dce5b5d6e1eb12fea6023553e52b591afd10b619d.
No normal application installation or VirtualBox work. A native temporary-profile
cleanup race occurred after one successful conversion; the final renderer invocation
ignores only temporary-directory cleanup errors and completed with exit zero.
Inspected all nine pages, then corrected first-use VM terminology and reviewed both
changed pages; the other seven final page images are byte-identical to inspected
pages. Tables stay intact and all six figures/captions are readable without overlap.
Pass checkpoints, source register, review log and final artifact hashes are retained
under artifacts/report-20261210/.

Limitations are explicit: modeled service time, short actual rendering, small trial
counts, fixed VM capacity, single infrastructure failure domain, node-local state,
untested database/node-loss failover, and proposed managed-service/cost comparisons.
No application or infrastructure code changed, so no new runtime tests/cloud trials
were needed. No current AWS readiness or additional measured result is claimed.

Local commit boundaries: 01eb2cc records the accepted plan/evidence foundation;
the subsequent report commit records manuscript, six tools, navigation and this
handoff. No public push. Next: user editorial review or resume the cloud-demo task
after checking actual AWS state and remaining agreed runtime/cost scope. No report
blocker or required generation work remains.

## Report coverage and broad draft December 10 2026

Read the user's report-specific typography/prose instructions and the Documents/PDF
skills. Recorded the accepted scope and sequential gates in REPORT_PLAN.md, and
added only the accepted report-target clarification to PROJECT_SPEC.md. The course's
original approximate 6-8-page guidance is preserved separately from the user's
8-9-page authoring preference.

Verified both retained evidence archive hashes, independently recomputed the nine
earlier allocation-trial means and observed speedup (88.87/44.77/53.11 seconds;
fixed-one/fixed-two ratio 1.985), and checked the two redesigned sessions' 76/79
requests and 147/150 verified tasks. Raw recovery evidence confirms the selected
publisher/broker/worker scenarios verified 21/13/10 tasks. Worker logs record
commit, injected exit, redelivered receipt and duplicate acknowledgement in order.
The earlier workload and redesigned system remain separately identified.

Saved a 3,720-word broad manuscript before narrative tightening under ignored
artifacts/report-20261210/01-broad-manuscript.txt. It covers synchronous constraints,
the evolving asynchronous design, polling trade-offs, prototype transaction/input
semantics, images/VMs/Kubernetes, access/network/storage, reconciliation, methods,
all recovery/scaling evidence, limitations and managed-service/cost future work.
Draft source markers and figure candidates are internal, not submission material.
tools/report/audit_evidence.py derives the numerical exhibits from the retained
archives without AWS access. A public read-only AWS skill lookup supplied current
compute guidance; official mechanism documentation is being verified directly.

The bundled Windows Python supplies docx/reportlab/pypdf/PDF extraction but has no
Office renderer, and neither Word nor LibreOffice was found installed. An official
LibreOffice MSI is downloading into ignored task artifacts for checksum-verified,
isolated extraction; no application installation or existing-workload mutation.
Document/PDF rendering and final visual review remain required before delivery.

At this earlier checkpoint, next steps were: save the narrative revision, finish the technical/source ledger and primary
reference checks, create original figures from audited values, tighten prose,
produce DOCX/PDF, inspect all pages and perform the final submission audit.
Local commit boundary: report plan, accepted target clarification and raw-evidence
audit tool/progress. No application tests or new cloud experiments are required
for these source/report-only additions; no public push.

## Historical cloud setup handoff December 7 2026

The user delegated remaining setup/configuration and verification to the agent,
requesting attention only for demo readiness or a real blocker. Resumed December 7
after the approval-review usage interruption. The fresh three-node K3s/KEDA cluster
is running again. Independent publisher/broker/worker recovery, real-service
integration, network enforcement, two automatic scaling cycles and the browser
presentation path pass. Final presenter Status reports ready=true and an idle
fixed-one baseline. The USD 25/20-hour-per-node/seven-day scope
remains; the current infrastructure guard stops it December 7 at 15:17:05 UTC
(09:17:05 Central). Old nodes remain stopped and untouched.
[CLOUD_DEMO.md](CLOUD_DEMO.md) describes the thin client and host-only authority.

## Cloud demonstration acceptance completed December 7 2026

Live evidence establishes functional demo readiness for the replacement lab:

| Check | Actual result |
| --- | --- |
| API/data oracle | Both export modes across Alice/Bob/Charlie passed; deployed gate7-r4 identities match the frozen application source |
| Publisher recovery | e4dcb693-8f92-47f7-b7f9-e63208aa24fd: passed, 21 verified tasks, cleanup verified |
| Broker recovery after probe fix | d6fb47ab-fe8b-478a-834c-410c00ecbf51: passed, 13 verified tasks, cleanup verified |
| Worker crash after commit/before ACK | 19a8065c-a9fb-462d-b5ab-00ba0ee942b8: passed, task-specific commit/crash/redelivery/duplicate-ACK proof, one nonempty target result, cleanup verified |
| PostgreSQL/RabbitMQ integration | 13 passed, six existing warnings, 28.69 seconds in cloud-integration-gate9; separate timesheet_cloud_gate9_test DB and exports.test queue |
| Compute-node isolation probe | PostgreSQL 5432, AMQP 5672 and metadata 169.254.169.254:80 blocked after successful name resolution; allowed application paths exercised by recovery/integration |
| Automatic scaling | 20261207T133052-scaling: passed, 76 requests/147 verified files; 20261207T134118-scaling: passed, 79 requests/150 verified files |
| Placement | Four Ready workers observed, two on each compute node; actual node capacity/allocatable values and per-pod resources retained |
| Browser presentation path | Ordinary export and annual consolidated export passed; 738-row annual CSV checksum matches persistence, both live stages painted in Grafana, no browser console errors |
| Final readiness | Three Ready nodes, available deployments, two Ready stateful services, three Bound PVCs, external metrics, healthy observer/annotations and enabled guards; one Ready worker, no autoscaler/claim, empty queue/outbox and zero unfinished tasks |

Both automatic runs observed Ready counts 1/2/3/4, then return to one before
cleanup. The controller submitted authenticated mixed exports on the normal,
burst and normal-return profiles. Timing-dependent admission counts differ;
these are functional elasticity rehearsals, not equal-input throughput trials.
The disclosed rows-v1 model remains base 1s/.02s per row/cap 18s. No CPU-throughput
or high-availability claim follows from these runs. Scaler cleanup removes the
actual HPA/ScaledObject; the attempted post-run policy snapshot honestly contains
zero objects. The exact applied policy remains in the frozen deployment plan.

Visual inspection found valid but empty Compose-specific queries in the first
cloud capture. Kubernetes uses RabbitMQ per-object metric names and app labels;
Prometheus now preserves exporter pod labels so kube-state-metrics joins cAdvisor
correctly. CPU, working-set memory, queue and process-scrape queries now have real
series. Prometheus was reloaded in place, preserving history. The dashboard's
CPU query uses a two-minute rate window: final idle testing exposed intermittent
empty thirty-second rates with too few distinct cAdvisor source observations.
An observed two-minute window had seven points and a real idle CPU rate; no
missing measurement was replaced with zero. Query acceptance also waits for
fresh, error-free telemetry matching the newly acknowledged UI view, rather
than accepting the previous view's observer checkpoint. The dashboard's
default annotation query selects story milestones; detailed publication events
remain stored. Startup model displays the last actual observation within one
minute, while resource observations retain their original measurement timestamps.

Grafana's disposable database invalidated its previous service token after
restart (401). The host observer can renew only its own rejected Editor token
using the private retained admin password. A 403 remains a permission failure.
Three focused tests cover healthy/rejected/forbidden token responses. No token
or admin credential was passed to the app or private traffic controller.

First browser attempt failed to sample the processing stage. The capture now
uses the acknowledged server boundary instead of the client's later timestamp.
The next attempt reached the download but hit a cancelled old
Grafana refresh body during navigation. The harness ignores only unreadable
cancelled responses and still requires a successfully decoded live stage. Both
attempts remain saved. browser-ui-final passed login, exports, screenshots,
738-row download/checksum, Generating export and Export complete, with zero
console errors. Browser artifacts are under artifacts/aws-rebuild-20261206/.

Raw recovery/controller checkpoints, both scaling runs, actual range-query
responses, integration logs, final readiness, placement and operator file hashes
are retained privately on the server and downloaded into ignored cloud-evidence.
Every deployed operator source hash matches the workspace. The original frozen
release bundle and app images remain unchanged. The installer now records the
readiness, label-preservation and Kubernetes dashboard deployment overrides;
its revised clean-install path has static verification but was not reprovisioned
from scratch a second time. No public push, old-resource retirement or extra
managed AWS service occurred.

Local checks: 26 operator/observation tests passed (one existing TestClient
deprecation warning), Ruff, Node syntax, PowerShell parsing and actual Windows
PowerShell Status passed. Fourteen Kubernetes/KEDA overlays passed pinned native
and CRD schemas after the probe change; actual Prometheus config passed promtool.
The temporary test Jobs/policies/disposable database were removed. Closed the
Windows browser-verification SSH process only after checking its PID, target,
known-hosts path and private controller forward. All four verification ports
are free so the presenter can run Serve without a port conflict. Remote systemd
forwards, observer and application remain running for the guided demo.

Local e546316 contains the scoped Kubernetes operator/recovery/observation,
thin presenter client, tests and guide. The next local boundary is
`feat: finalize cloud deployment and monitoring acceptance`, containing the
installer/acceptance harness, monitoring/browser fixes and synchronized navigation
and this final evidence record. Only reviewed source/tests/docs are committed;
private runtime files stay ignored. Final lint, syntax, link, staged secret-scan
and clean-status checks accompany these commits; no public push. Next: begin
the user's guided demo with tools/demo-cloud.ps1, keep the
09:17:05 Central guard deadline visible and stop all three fresh nodes afterward.
Later project work remains instructor environment acceptance, report/presentation
refresh and representative repeated equal-input cloud resource evaluation.
Old stopped-node/disk retirement and December 13 replacement teardown remain
separate exact-resource actions; the expiry tag does not delete anything.

## Resumed cloud acceptance December 7 2026

AWS CLI credentials had expired. Refreshed the existing timesheet-lab profile
through the user's school browser session and verified the expected project.
AWS reports ACTIVE/FREE and USD 117.624077 remaining credits. Read-only inventory
found all five old/new project instances stopped. Started only the three approved
replacement IDs, retaining the original disks, private addresses and verified
SSH keys. Authenticated EC2 inventory supplied new public addresses; rebound the
original pinned keys and refreshed the private client configuration. All three
K3s nodes became Ready; private forwards and observer restarted through systemd.
The original per-boot two-hour guards remain active. No new infrastructure,
plan upgrade, public push, old-instance mutation or legacy-data deletion.

The interrupted broker run b3a7ef92-c0f4-4fab-8905-8b7f90d5b529 retained ownership.
Cleanup-only Recover verified all 13 accepted tasks, empty queue and one consumer,
then released the claim through normal controller checks. Its outcome remains
Failed with cleanup_verified=true because the controller restarted before the
run finished. The first retry a8ec3529-f7b4-43aa-83a8-2b79208655c4 reproduced the
cleanup timeout and retained that failed acceptance before successful cleanup.
Added safe timeout-boundary diagnostics and corrected acceptance cleanup to use
Recover for a terminal CleanupFailed guardian, whose process cannot consume a
Restore request. Recovery still uses the original claim, UID scope and OS lock;
no fault replay or admission bypass.

Actual Kubernetes events identified repeated readiness failures: RabbitMQ's
Erlang diagnostics command was killed after the default one-second probe timeout.
Three successful operator measurements took 1.684, 3.115 and 1.598 seconds including
kubectl overhead. Set timeoutSeconds=5 in the canonical manifest and cloud
installer; record the latter as a deployment override, preserving the frozen
bundle and application image/source identities. Patched only the owned StatefulSet
template. Its unready old pod prevented ordinary ordered rollout, so replaced
that exact owned pod once, retaining the StatefulSet UID and PVC. The new pod
became Ready in twelve seconds. A subsequent clean broker run
d6fb47ab-fe8b-478a-834c-410c00ecbf51 passed all assertions and cleanup;
acceptance: 20261207T132521-recovery-broker. Original failed checkpoints/logs remain.

Local operator/observation tests: 23 passed with one existing Starlette TestClient
deprecation warning. Ruff passed before the final diagnostic assertion was added;
repeat the final relevant checks before commit. The earlier stalled Windows test
processes were already stopped after ownership verification; they are not pending
cleanup. The old browser-test tunnel had exited; started a new owned hidden SSH
tunnel using original host keys and loopback-only listeners. Credentials stay in
ignored private files. Work remains uncommitted pending completed acceptance and
diff review; no cloud scaling or browser happy-path success is claimed yet.

The following was the intermediate checkpoint, superseded by the completed
acceptance above. Next at that checkpoint: finish independent worker recovery, isolated PostgreSQL/RabbitMQ integration
and network enforcement checks, then real normal/burst/normal KEDA scaling,
browser UI export and final baseline/query audit. Save host-tool hashes and actual
evidence, close the owned test tunnel, review and commit in small boundaries.

## Autonomous deployment and acceptance in progress December 6 2026

User instruction changed from one-command-at-a-time setup to autonomous completion.
No repeat approval is needed for necessary work within the agreed scope. No new
public push, paid upgrade, managed service or old-resource retirement is authorized
by that delegation. The three fresh VM instance IDs/host keys remain unchanged.

Transferred the reviewed bootstrap and validated guest IDs/checksums. Installed
the server, relayed its join token in memory to root-only files on both agents,
and installed distinct timesheet-compute-1/timesheet-compute-2 identities. All
three nodes Ready, Ubuntu 24.04.5, containerd 2.3.7-k3s1.36. Installed checksum-
verified Helm 3.22.1 and KEDA 2.21.1 on infrastructure; operator, webhook and
external-metrics deployments became healthy. Initial readiness hit kubeconfig
creation timing and generated Windows CRLF in an operator shell script; explicit
KUBECONFIG/readiness wait and line-ending normalization resolved those before
acceptance. No application code or local VM/Kubernetes setup changed.

The full 636 MB release transport was too slow over the laptop uplink. Stopped
only the three owned upload processes after verifying their process ancestry;
partial files remain on the new hosts. Selected unchanged OCI blobs from the
verified original archive: backend-only transport 105,717,760 bytes, SHA-256
8e06b5164b22942aeaf4b65764d8c26b0fdcb8e980d23dcc297a5441990e73e6;
backend/frontend transport 126,822,400 bytes, SHA-256
2b00e6ede8e5228854cd069ce96fc3aa16f06460dc889ff2340d68d7fb1ce9e0.
Imported backend on both compute nodes and apps on infrastructure. Pulled five
public data/monitoring images directly by exact frozen manifest digest and
verified all infrastructure aliases/root digests. Local frozen bundle unchanged.
The remote metadata/source copy deliberately omits full images.tar; do not run
the old full-bundle validator against that reduced transport.

Verified/extracted frozen source into /home/ubuntu/timesheet-lab with its source
marker; installed isolated /opt/timesheet/operator-venv using exported locked
requirements with package hashes. New host tools are a separate source overlay,
not changes to the frozen application images. Installer created an owned namespace,
independent application credentials, stateful services, successful migration,
application roles, API-only Alice/Bob/Charlie fixtures and controller Secret,
then activated publisher control. Three PVCs are Bound. Root-only systemd forwards
bind app 18080, Grafana 13000, Prometheus 19090 and controller 19010 to loopback.
The observer has a separate Grafana Editor service token and cluster scope binding
instance/namespace/workload UIDs and exact image refs. No app JWT/controller gained
cluster authority. Runtime scope/credentials/logs stay private and ignored.

New cloud dashboard puts desired/Ready replicas, connected and busy consumers in
the main graph, with Kubernetes cAdvisor CPU/working-set queries. Independent
PodMetrics telemetry retains actual measurement timestamps. A temporary owned,
hidden localhost SSH tunnel and private browser-test credentials are prepared for
headless verification; close only this test tunnel before the user starts Serve.
First Grafana capture: browser-evidence/cloud-recovery*.png, no console errors.

Live API acceptance passed ordinary owned exports in both modes for all three
personas against the independent month-range CSV oracle. Deployed public version
identities match gate7-r4/5b17763934a660014183ca6d2125ad5c742c2130. Dashboard query
audit passed including real worker replica series. First publisher rehearsal
0ae946d3-fd6f-4f5f-b905-da9bb8b5c55a hit CleanupFailed/TimeoutError after services,
downloads and queue had recovered; controller ownership was subsequently released
through its existing idle checks, without clearing data or bypassing admission.
Its failure and the acceptance timeout are retained. Retry
b71acd0b-d991-4cfd-91de-765034d74035 passed all checks with 21 verified tasks and
cleanup_verified=true. Added precise release-refusal evidence and one bounded
cleanup replay requiring the same owner; faults are never repeated by this retry.
All-three recovery acceptance is currently running before the scaling test.

Local focused checks: eleven new operator tests pass (scope/image drift, foreign
pod owners, exec restriction, previous/current crash-log proof, resource units and
bounded owner-checked cleanup retry). Earlier twenty combined operator/telemetry
tests passed outside the Windows sandbox with one existing TestClient deprecation
warning; the restricted test-client run hung and needs its exact owned process
stopped, without touching unrelated Python processes. Ruff and compilation pass
for new Python tools. PowerShell client parses and live Status returns healthy
cluster facts. No final recovery/scaling or browser-UI acceptance is claimed yet.

Next: inspect ongoing recovery; correct any failure while restoring the recorded
baseline; run isolated PostgreSQL/RabbitMQ integration checks, UI/browser download,
actual normal/burst/normal KEDA scaling and final query/baseline checks. Preserve
all failures/raw evidence, verify exact deployed host-tool hashes, review/commit
the scoped operator/tooling changes, download evidence and stop the owned test
tunnel. Track the 22:05 UTC timer; if another session is needed, stop/start only
the approved fresh nodes and rebind existing authenticated host keys to refreshed
addresses within the same allowance. Do not silently disable or extend guards.

## Guest timer verification and bootstrap staging December 6 2026

The user ran the strict SSH timer command on infrastructure and then both
compute nodes. All returned Loaded enabled and Active active (waiting), with
Trigger 2026-12-06 22:05:16 UTC. Their activation timestamps were 20:05:28,
20:05:26 and 20:05:27 UTC respectively. At the user's last paste the compute
timers reported about 1h32 remaining; do not treat that as a current countdown.
This verifies authentication and configured waiting timers. Actual timed poweroff
and EC2 stop behavior are not yet demonstrated on these fresh instances.

Checked the tracked bootstrap-node.sh before the next transfer: 3,446 bytes,
Unix line endings, optional unique fourth node-name argument present, SHA-256
7f9c60e0483524d8acc6f31520c433a46565cf874aef181e3179e6ce9c50caf0.
Local JSON evidence stays ignored in artifacts/aws-rebuild-20261206/.
The upcoming strict SCP loop stages only this script at /home/ubuntu on the
three recorded fresh public addresses. It does not execute it or copy keys.
No remote copy/bootstrap was performed by the agent in this step. New application
source/images and remote operator adapters remain undelivered.

Next: user copies script and returns done/errors; verify remote checksum/guest
identity, install the infrastructure K3s server, protect/deliver its join token,
then install uniquely named compute agents. Keep the 22:05 UTC stop boundary
visible while working and recheck timer/remaining approved hours before further
sessions. JSON parse and git diff --check precede local commit
docs: record VM timer verification and bootstrap transfer step. Application
code is unchanged; no application tests or public push. Confirm clean status.

## SSH host identity preparation December 6 2026

The user supplied a table with system/instance/storage checks all ok for all
three new instances, followed by these actual addresses:

| Role | Public IPv4 | Private IPv4 | EC2-console-matched ED25519 fingerprint |
| --- | --- | --- | --- |
| Infrastructure | 3.135.197.170 | 10.81.1.229 | SHA256:9AKchRcGKH3HgDQymNVDqarxw0A+Gi99LYmVDYhS+8Y |
| Compute 1 | 3.147.128.132 | 10.81.1.234 | SHA256:q8dUOXHg2nR+BACddTDKksXksQUioPF4Eope74pmtXA |
| Compute 2 | 3.131.37.27 | 10.81.1.214 | SHA256:yYCWOrW8hG4c91+X1PGE97+vLQn2Xz2h9HyiM4EWFFE |

Read-only GetConsoleOutput calls were bound to the exact recorded instance IDs.
The Windows CLI could not serialize a Unicode arrow in the boot logs with its
active code page; the existing isolated boto3 1.44.19/CRT runtime read them
successfully without changing global settings or exporting credentials. The
Windows ssh-keyscan reached TCP 22 and Ubuntu's SSH banner but failed with
unsupported sntrup761x25519-sha512@openssh.com KEX. Git's existing bundled scanner
successfully returned each ED25519 public key; its SHA-256 matched the trusted
console fingerprint. No network/SSH configuration was changed. The current
operator public IPv4 still matched the prepared /32 restriction.

Only after all three matches, wrote the dedicated ignored
artifacts/aws-rebuild-20261206/known_hosts and verified-hosts.json. Raw console
outputs and verification helper stay private/ignored there. No existing known
hosts file or private key was changed, copied or displayed. No SSH authentication
or remote command has yet been performed by the agent. Public IPs are first-boot
observations and must be refreshed after stop/start.

Next presenter step: use the strict SSH command in AWS_REBUILD.md to inspect
the infrastructure lab-session-stop.timer and paste its output. Then check
remaining timers, guest identities and protected bootstrap/delivery. Application
code is unchanged. JSON parse and git diff --check precede local commit
docs: record verified AWS SSH host identities; no application test/public push.
Confirm clean Git status. The provisioned runtime guard is not yet guest-verified.

## Replacement launch and endpoint retry December 6 2026

The user executed the exact reviewed change set and received no CLI error.
Their subsequent describe-stacks call could not connect to the Ohio CloudFormation
endpoint. Read-only checks from the same workstation then resolved the endpoint,
connected to TCP 443, and returned stack CREATE_COMPLETE. The original connection
failure was not reproduced; no DNS, proxy, VPN, firewall or AWS settings changed.
Do not infer the precise cause of the earlier failure or re-execute the launch.

Live resource inventory identifies:

| Role | New instance ID | First observed EC2 checks |
| --- | --- | --- |
| Infrastructure | i-056613d34e1084498 | running; system/instance/storage ok |
| Compute 1 | i-0d018d71640c271cd | running; system/storage ok; instance initializing |
| Compute 2 | i-0607b627635c6fe73 | running; system/instance/storage ok |

All three instance resources are CREATE_COMPLETE. Raw resource inventory and
health data remain ignored under artifacts/aws-rebuild-20261206/. These are VM
health results, not application/Kubernetes readiness or measured demo results.
No SSH/bootstrap/application change was performed. New VM compute/address time
and disks now consume the approved allowance; shutdown-timer installation and
behavior still require verification after access. Old resources were not changed.

Next presenter step: query health for these exact three IDs until all checks
are ok; then verify SSH host keys/addresses and the per-boot shutdown guard.
Only documentation/worksheet state changed. JSON parse and git diff --check
precede local commit docs: record fresh AWS instances and connectivity recovery;
no application tests or public push. Confirm clean Git status after commit.

## Replacement change-set review December 6 2026

The user created review-three-nodes-20261206 for the new stack
timesheet-demo-20261206 and supplied its returned Id. Read-only review of that
exact ARN, ending db36362f-87d8-479e-9d36-b7c6418a6079, shows CREATE_COMPLETE and
ExecutionStatus AVAILABLE. All sixteen resource changes are Add, including
exactly Infrastructure, ComputeOne and ComputeTwo as EC2 instances. There are
no Modify/Remove actions or replacements of existing resources.

Scoped DescribeEvents returned successful CREATE_CHANGESET completion and no
VALIDATION_ERROR events. This reports the returned findings, not a guarantee
of runtime permissions/capacity or successful VM bootstrap. GetTemplate for
the change set matches the reviewed local rebuild.yaml exactly after outer
whitespace removal. Local file SHA-256:
7d24533aeeb40088b0742091a25a55b921ecbe2eebd13c3b66221d963d76e925.
Private raw change-set/template/events and summary remain ignored under
artifacts/aws-rebuild-20261206/. No plan execution, new EC2 start or old-resource
mutation was performed by the agent.

Next presenter step: execute this exact reviewed change-set ARN under the
existing USD 25 authorization, then return done/output. Next check is actual
stack creation/status and resource IDs before SSH or bootstrap. The budget
does not need reconfirmation. Only scope/runbook/progress JSON/docs changed;
validate the JSON and git diff --check, then commit locally as
docs: record reviewed AWS replacement change set. No application code changed
and no application test or public push is required. Confirm clean Git status.

## Approved replacement preparation December 6 2026

The user raised the proposed replacement allowance to USD 25 and confirmed it.
This authorizes the recorded three-node envelope, not a Paid upgrade or added
managed services. Runtime remains 20 hours per node; disks remain seven days.
The earlier USD 20 proposal and pending-approval language below are historical.

Prepared infra/aws/rebuild.yaml as a separate fresh stack on 10.81.0.0/16,
with one infrastructure/server and two compute agents, 40+20+20 GiB encrypted
gp3, operator /32 SSH, private node-group traffic, IMDSv2/hop limit 1, no instance
profile and the two-hour guest stop timer. The original lab.yaml is unchanged.
Retain policies and DeleteOnTermination=true remain explicit: terminate recorded
instances before deleting the dedicated network stack. Actual retirement of
the old stack is still a separately sequenced step, with root data loss recorded.

Bootstrap accepts an optional fourth node-name argument. It validates the name
and preserves historical defaults; fresh compute agents use timesheet-compute-1
and timesheet-compute-2 with the shared lab-role=compute placement label. This
prevents both agents attempting to register as the same timesheet-compute node.
No old node was bootstrapped or modified. Frozen application images are unchanged.

The pinned Canonical AMI was rechecked as available, eligible and x86_64. The old
stack is CREATE_COMPLETE; no stack with the new name was returned. No dedicated
CloudTrail trails were returned, so durable audit retention is not configured;
default event history is limited. No paid logging was enabled. Prepared ignored
artifacts/aws-rebuild-20261206/parameters.json with the current operator /32,
existing public SSH key, selected AZ/AMI and December 13 cleanup tag. No private
key was copied or displayed. Refresh /32/date if access or launch timing changes.

Validation so far: cfn-lint 1.61.0 passed; five lab.guard and three rebuild.guard
rules passed; AWS ValidateTemplate accepted the structure; Git Bash syntax
check passed outside the restricted Windows sandbox. The first pinned-tool
attempt was blocked by sandbox cache permissions; the normal-user cache lacked
the pinned cfn-lint package, so the previously authorized isolated version was
retrieved. An initial new Guard count clause used invalid syntax; assigning the
count to a variable fixed it before the passing run. Service change-set findings
and all actual VM/cluster behavior remain untested. No cloud resources changed.

Two negative policy checks passed: an added fourth VM and a 200 GiB compute
root were rejected by the intended rules. The initial verification harness
expected Guard exit code 2; this build returns 19 for noncompliance, so the
harness now checks nonzero status plus the specific failed rule. Uppercase and
overlength node names were rejected before privileged bootstrap actions. Forty
relative documentation links resolve, the review worksheet parses, and git
diff --check passes. Changes are limited to the new infrastructure template/
policy, optional bootstrap node naming and synchronized scope/runbook docs;
application behavior and frozen bundle are unchanged. Local commit boundary:
feat: prepare approved three-node AWS demo infrastructure. Confirm clean Git
status after commit; no public push is authorized by this budget confirmation.

Next presenter step: create the CREATE-type review change set using AWS_REBUILD.md,
then return its Id. Inspect terminal status, Add-only resource changes and scoped
DescribeEvents validation before launch. No repeat budget approval is needed.
Next engineering work: source/image delivery on all three nodes, unique bootstrap,
live new-demo installation/operator adapters, then real KEDA one-to-four acceptance.

## AWS access and replacement review December 6 2026

The user updated AWS CLI to 2.43.3 and authorized aws login for timesheet-lab.
The first browser opened the wrong Chrome identity; manual remote login through
the school Chrome profile succeeded. STS identity and lookup of the two exact
legacy instance IDs verified the expected project. No authorization code or
credentials belong in Git. Private sign-in artifacts stay ignored.

The user supplied read-only CLI output showing an ACTIVE FREE plan, credits
118.369888 USD, expiration June 1, 2027 at 06:05:53 UTC, and an applied Standard
On-Demand quota of 16 vCPUs in us-east-2. The eligible-type listing includes
m7i-flex.large (2 vCPUs, 8 GiB). Live offerings include us-east-2a/b/c; this does
not reserve capacity or prove a future launch will succeed.

Read-only regional EC2 inventory confirms the two old m7i-flex.large instances
remain stopped. Infrastructure root is vol-0a89c5227b1c8b9f2 (40 GiB) and compute
root is vol-0a1bd27c1a85ee398 (20 GiB), both encrypted gp3 with
DeleteOnTermination=true. No owned snapshots or allocated Elastic IPs were
returned. Keep unrelated/default-network resources outside retirement scope.

The user accepted a cost-estimation window of 20 running hours per replacement
VM and seven days of storage, with stopping between sessions and deletion after
the demo. Proposed topology is one infrastructure/server and two compute/agent
m7i-flex.large nodes: six vCPUs total, 24 GiB memory, encrypted gp3 roots
40+20+20 GiB. This supplies four vCPUs of worker-pool capacity for four 500m
worker requests while leaving node-service headroom. Worker count remains pod
count, independent of the three fixed VMs. Paid upgrade is not authorized.

The latest user direction accepts retiring the old cluster and generating fresh
demo fixtures. Legacy database migration/restore is not required to proceed;
the December 3 raw remote evidence remains uncollected, and the old roots would
be lost on termination. Previously collected local archives are preserved.

Pricing work uses the current official AWS estimation scripts, an isolated
boto3 1.44.19 runtime with the login-provider CRT dependency, public On-Demand
rate preference, and live service-code enumeration. Private inputs/output are
under artifacts/aws-cost-20261206/. Catalog enumeration succeeded (including
108,413 EC2 line items), and all seven selected usage lines passed the official
usage validator. The official report succeeded with BEFORE_DISCOUNTS. Its full
report and partial-window caveat are recorded in GATE8_REVIEW.md; one KMS line
was explicitly excluded after the pricing API returned zero for chargeable
catalog usage. The report's default monthly heading does not change its inputs:
this is 60 total VM-hours over a seven-day December window. It includes assumed
1/5/20 GiB egress and legacy-root overlap of zero/two/seven days; the latter
high case is conservative estimation, not approval to extend legacy retention.

First enumeration attempt failed because the isolated SDK lacked botocore[crt];
adding that login-provider dependency fixed the repeat. No credential export
or alternate authentication was needed. No instance was created, started,
terminated or changed; no billing/plan setting changed. Proposed new credit
allowance is USD 20, pending the user's scope decision. Documentation changes
are the only tracked changes; no application test is needed for unchanged runtime
code. JSON validation, full diff review and git diff --check passed. Commit
boundary: docs: record authenticated AWS scope and priced replacement window.
Confirm clean status after the local commit; nothing from this review is pushed.

Next: agree the concrete credit allowance, teardown window and exact retirement
scope; adapt/review the fresh
three-node deployment before launch, then verify actual K3s/KEDA behavior.

## Gate 8 local preparation December 4 2026

User authorized Gate 8, then explicitly chose "Finish local prep; leave AWS access
pending" after authentication checks. Existing timesheet-lab profile still selects
us-east-2. CLI 2.26.1 has no get-account-plan-state command and does not support
the profile's login_session provider. Read-only identity check with boto3 1.44.3
returned LoginRefreshRequired. Cached access metadata expired December 1 at
17:53:39 UTC. No sign-in flow, CLI update, project plan upgrade or cloud mutation
was performed. Public AWS MCP knowledge tools were accessed through the existing
proxy with anonymous documentation access; compute/billing/estimation skills were
searched/retrieved. No current credits, plan, quota, volume IDs or instance state
are inferred from the old records.

Verified both retained December 1 tar hashes against the original handoff:
e86170ad71f2643cb898f76c3c3c1f4641b838ecdc08d2bcb6782668b4807610 and
818ce33e3f57208b2b9a5caba83be06b981b8949ca0f2b3dc2083ff1e632b7fd.
Their latest member times are December 1 07:53:43/08:37:37 UTC. Neither contains
December 3 rehearsal paths or a database dump. Do not substitute the pasted
December 3 summaries or local Gate 7 data for the remote archive.

Added tools/archive_postgres.py: operator-only read-only repeatable-read exported
snapshot shared with pg_dump, canonical all-table fingerprint, stored CSV checksum
verification, schema/unfinished/outbox/flag counts and private dump manifest.
Kubernetes mode checks the recorded instance identity. Docker mode is restricted
to owned disposable Gate 8 containers. tools/verify_archive.py checks independent
SHA-256, traversal/links/collisions/size bounds and fresh-directory extraction.
tools/rehearse_archive.py restores a known private backup into an isolated copy,
injects a concurrent committed write after snapshot export and verifies the dump
restores the earlier snapshot exactly. It never starts/changes source workloads.

Eleven new unit tests pass. Real tracked-command rehearsal passed on PostgreSQL
17.7 in timesheet-gate8-restore-20261204193746: schema 0001, thirteen valid result
checksums and data fingerprint 21b968443e86cce745affca3a476c227bf7384571b8f8915a95457408b8405bd
matched the original despite the concurrent write to the disposable source copy.
Captured dump SHA-256 d876cbb1f1205eae1dc1b8863da96ac53ad34a4a8a4cd3d88a93c52a41118b82.
This is local mechanism evidence only. The earlier scratch rehearsal also passed;
both owned test containers were stopped with volumes retained. Final retention
and document/capacity handoff checks follow. No application/schema/image change.

Archive tools/test boundary committed as 80031f0. [Gate 8 review](GATE8_REVIEW.md)
and [machine-readable worksheet](aws/gate8-review.json) retain the original scope
and pending live checks. The intended two-VM candidate has infrastructure 2 vCPU/
8 GiB and compute c7i.xlarge 4 vCPU/8 GiB. Current public Free-tier-marked types
include m7i-flex.large, while c7i.xlarge is absent from that list. Therefore the
review also describes a three-VM candidate with two eligible-marked m7i-flex.large
compute nodes, totaling four nominal worker-pool vCPUs and sixteen GiB. These are
proposals, with no topology choice, Paid upgrade or spending approval. Region
offerings/effective eligibility/quota/current plan still need live verification.
The proposed twenty-hours-per-new-node/seven-day-storage envelope is unapproved;
scripted counts yield forty/sixty new instance-hours and sixty/eighty GiB root
storage for the two alternatives. No estimate or unit price was fabricated.

The original authenticated remote archive and replacement cost/retirement review
are deliberately pending under the user's latest instruction. Resume with a
working sign-in only when requested; then inspect current credits/usage/identities
before the bounded infrastructure-only archive session. Validate and restore the
actual remote dump before choosing resources or retiring anything. This session
did not start/stop/terminate AWS instances, change network rules, change a plan,
refresh sign-in or update the AWS CLI. Local private evidence is under
artifacts/gate8-20261204/. The final documentation/retention check follows below.

Final local retention check passed: zero running containers, both owned Gate 8
PostgreSQL containers exited, both volumes retained, pre-existing engine still
running and the entire gate7-r4 bundle checksum inventory unchanged. Review JSON
parses and eighty-one local documentation links resolve. Changed Python Ruff/
format and diff checks pass. Closure changes are the Gate 8 review/worksheet and
documentation navigation only; commit them locally and confirm clean Git status.
There is no remaining local-preparation failure. Gate 8 remains incomplete until
the pending authenticated remote work and concrete resource/cost decision finish.

## Gate 7 closure December 4 2026

Release bundle: artifacts/gate7-20261204/r4/bundle/. Manifest SHA-256
5861a01aed5e84ee958fa91eb83a4e270bffff6b11a2550481aaae74b5c8467c;
inventory SHA-256 a834ae28cd721469143e80ddfa292b140f47c9022b1563f3fb0ce798ada5b3ec.
Build input is the exact tracked Git archive. Seven Linux/amd64 image aliases,
source, portable deployment scripts, monitoring and four Kubernetes variants are
checksummed; no credentials or generated environments are included. All 23 files
passed a 36-value actual-private-secret scan.

Full pytest: 103 passed, fourteen real PostgreSQL/RabbitMQ integrations and
eighty-nine other tests including eight release checks, six existing warnings,
17.63 seconds on Windows/Python 3.13.1/Docker Desktop 27.4.0. Test database/queue:
gate7_test and exports.test. Ruff/format, OpenAPI and diff checks pass. Final
fresh r4 install D and updated A each verified thirteen oracle-correct files,
owner boundaries, public versions/image IDs, schema 0001, Grafana and five
Prometheus targets. Final backup restored into gate7_restore_test with exact
schema/data fingerprint. Pre-update JWTs, credentials/controller/volumes stayed
intact; earlier original JWT checks through r3 are retained before normal expiry.

Real failure evidence: unknown Alembic revision prevented application startup
and retained verified pointer/data; explicit identical-target resume succeeded.
Same-schema rollback/roll-forward passed. Corrected controller credential scope,
fixture-only seed mount and all-profile shutdown after audits caught those bugs.
Both the final bundled stop and independent audit confirm zero running containers.
No remaining Gate 7 acceptance failure. Same-schema generic updates are supported;
schema-changing updates require a migration-specific plan. Kubernetes artifacts
are statically verified; actual cluster rollout/KEDA/network/storage remain later.

Commit boundaries: 09206f7 packaging/version/private rollout; 931663a initialization
recovery/acceptance; 6bd9a28 API-only controller/seeder; 5b17763 verified all-profile
shutdown/frozen source. Closure changes are documentation only and follow in a
local commit; confirm clean Git status after committing. No public push. Private
logs/credentials/backups and superseded candidates remain ignored. Four rehearsal
projects each retain five volumes; original Gate 6 lab/evidence remain unchanged.

Final handoff checks verified 52 sanitized-evidence hashes, compared 48 actual
private values (including raw JWT forms) with zero matches and checked 111 local
documentation links. Closure changes affect README.md and four documentation
files only; no application, manifest or image content changed after source freeze.

Next, in priority order: Gate 8 old-cloud evidence/backup archive and local restore,
exact resource inventory, replacement sizing/cost/credit/shutdown/retirement review;
then authorized Gate 9 deployment from the frozen release and Gate 10 cloud
acceptance. Do not assume local Compose results establish cloud behavior or a
new spending allowance. The historical checkpoints below record the iteration.

## Gate 7 implementation checkpoint December 4 2026

R3 clean install/update, thirteen files per installation, preserved data/tokens,
backup restore, Grafana and five monitoring targets each passed. The final
shutdown audit caught an installer bug: Compose's default stop excludes the
opt-in demo controller profile, so controllers remained running while the helper
reported stopped. Correct stop to include all profiles and assert actual owned
running-container count zero. Supersede r3 as final, add a regression and build
r4. Retain failed retention audit as evidence; do not claim stopped closure until
the corrected operation and independent audit pass. No AWS/VM action.
Corrected all-profile stop passed against projects B/C and asserted no owned
running containers. Only A was restarted for the final update. Full regression:
103 passed, six existing warnings, 17.63 seconds on gate7_test/exports.test.
Eight release unit tests, Ruff/format, OpenAPI freshness and diff checks pass.

First committed candidate 09206f7 packaged as gate7-r1 from its Git archive, then
copied to a separate transfer directory. Removed only its unused application
tags before install, proving the archive load restores them. Fresh owned project
timesheet-release-gate7-a (loopback 48120..48127) passed migration-before-app,
API-only three-user/ten-job/2,268-entry seeding, controller activation, actual
image IDs and both HTTP identities. Six monthly requests yielded thirteen
independently correct files; all old-token downloads and cross-owner 404s pass.
Full pytest: 100 passed, six known dependency warnings, 24.65 seconds, using
gate7_test and exports.test in the new project. Retained Gate 6 stayed stopped.

Four packaged Kubernetes variants plus their ordered phases pass pinned native
and KEDA schema, image-alias, resource/policy and migration-order checks. No
cluster command was executed. Initial restricted-sandbox broad tests stalled in
Starlette TestClient's AnyIO loopback portal; interrupted those processes and
reran successfully with local loopback access. Logs retained; no application
failure was hidden. Added a secret-creation interruption/resume regression test
and portable atomic token writes; six release unit tests now pass. Next candidate
will include these fixes, explicit build-tool versions and acceptance tools.
Final pre-candidate full regression: 101 passed, six known dependency warnings,
17.14 seconds on the isolated PostgreSQL/RabbitMQ test database/queue. Changed
Python Ruff/format, OpenAPI freshness and diff checks pass.

Pending: final candidate clean install and update; real migration failure/resume;
same-schema rollback/roll-forward, old-token/data/controller/volume preservation,
backup restoration and final stopped retention. Gate 7 remains in progress.

The real r2 migration-failure injection and explicit resume passed: the r1 active
pointer/data were retained, application roles stayed stopped, repaired schema
marker resumed to r2, and all thirteen original downloads/JWTs, owner checks,
credentials/controller/volumes survived. Same-schema rollback to r1 also reached
verified. A review then caught a Compose-rendering capability leak: the generic
backend environment was being added to the API-only controller, and seeding
mounted the whole private runtime directory. Neither process used those extra
credentials, but this violated the intended boundary. R2 is superseded as a final
release. Restrict credentials to API/publisher/worker/migration and mount only
fixture artifacts into the API-only seeder. A regression now checks both. Build
and clean-install/update a new r3 candidate before calling Gate 7 complete.
Regression after the boundary correction: 102 passed, six existing warnings,
21.73 seconds on the same isolated test database/queue. Seven release unit tests
pass, including the credential/mount boundary. Changed-file Ruff/format and
OpenAPI freshness pass. Superseded r2 project B is stopped with volumes retained.

The user authorized the release-packaging gate. Added [RELEASE.md](RELEASE.md)
with build/transfer/install/update/verification, failure recovery, same-schema
rollback limits and source-only Kubernetes stages. One backend image continues
to serve separate API/publisher/worker/controller processes. Credentials and
runtime journals/logs/backups stay outside bundles. Updates preserve volume and
credential identities and advance the active pointer only after verification.
Five new unit tests pass; the PostgreSQL fingerprint integration test awaits a
new isolated runtime. Ruff changed-file checks/format pass and OpenAPI was
regenerated. Source-only Kubernetes preparation never contacts a cluster.

Next: commit reviewed implementation, build an exact committed-source candidate,
then rehearse fresh install and real updates/failure/resume in new owned Compose
projects. Keep retained timesheet-gate2-20261203 stopped and untouched. Do not
claim cloud rollout/KEDA behavior from local checks. No public push.

## Gate 6 completed December 4 2026

Nine accepted fixed comparisons replayed the same eighteen requests/34 tasks, with one/two/four consumers and identical .5-core/256-MiB limits/model. Completion means 78.9521/45.0557/31.4408 seconds; all 306 files passed independent fixture/time/checksum and unique persistence checks. Request/choice order and planned timing matched, zero missed arrivals/errors. Artifact recipe checksums matched across all nine. Common observation window 150 seconds, configured allocation 150/300/600 worker-seconds. Strict scrape-window CPU means .9867/1.7533/2.2767 process CPU seconds over approximately 147.98-second per-instance sample spans. Docker gauge coverage 78.7–94.7% remains explicitly partial. The late annual task yields an arrival-plus-model lower bound near 31 seconds; local timing reflects disclosed modeled waits.

Real UI monthly/annual exports passed; the 738-row annual download matched independent semantics/checksum. Corrected browser capture awaits real Grafana stage frames and foreground paint, then showed Generating export/Export complete. Independent publisher/broker/worker outages verified 21/13/10 files. Real PowerShell normal/burst/normal/second-burst admitted 186 requests and verified 351 files, manually allocating 1→2→4→2→4→1. Publisher pause plus two-record/three-second pacing verified eleven requests/twenty files and three capped cycles. Restart preserved eight known IDs in the paused journal/session, then explicit resume/drain verified seventeen requests/32 files. Busy four-to-one scale-in verified nine requests/fifteen files; all three removed consumers sent a current-task ACK after SIGTERM and exited zero. Final audit matched 227 unique hashed annotations to actual event times and checked every target, absent Kubernetes series and two-second datasource resolution.

Final full pytest: 94 passed (81 unit/control/fixture and thirteen real PostgreSQL/RabbitMQ integrations), 31.77 seconds, six known dependency warnings. Test DB/queue: gate6_test and exports.test. Ruff/changed-file format, OpenAPI, Node, four PowerShell/two Bash/one infrastructure Python syntax checks pass. Bash syntax used a read-only network-disabled container; deployment command failures were tested without a cluster. All fourteen configurations passed pinned native/KEDA schema, placement, equal-worker, selected policy and resource checks. Native schema decoding/provenance is explicit UTF-8 plus hashes. Thirty-three running application files matched the checkout. Active experiment image remains sha256:63894a567a2ce10eb69da2f39f0f1ead345ee74bc4b5cad5d8cde714b4bac1f5; host-only acceptance helpers are tracked separately.

Retained failures/corrections: first strict comparison caught planned-time journal latency (~142 ms); first UI screenshot caught a previous paint despite correct export; initial publisher acceptance cap drained before Pause, fixed by giving the bounded checkpoint room; initial restart harness expected the durable controller ID to change, replaced with actual process start/restart-event proof; resource counter accounting now uses actual scrape timestamps rather than evaluation times. All failed trials and accepted data remain. Current-view races correctly reject old-view observations and recover on the next sample. No remaining Gate 6 acceptance failure. No schema/application dependency or frontend-source change.

Final retained baseline: three users, ten jobs, 2,268 entries, 1,155 valid-checksum results, zero unfinished/unpublished work or armed flags, empty application queue, publisher defaults and one model-none worker with legacy zero. Observer and all owned containers stopped; no running containers, volumes retained, pre-existing engine left running. Raw/sanitized evidence and source-linked inventory stay ignored under artifacts/gate6-20261204/; private files/raw worker logs are excluded from public inventories. No public push. Initial implementation aedc4ba fixes timing/adds fixed acceptance and tests; d650715 adds planned static configuration/schema checks. Control/capture/accounting and final closure commits follow.

Next: Gate 7 source-matched release packaging and clean Compose install/update verification. New demonstration overlays are source-only; remote adapters/secret delivery, real KEDA one-to-four behavior, scheduling, cross-node networking/storage and policy enforcement remain later AWS acceptance. Four worker requests already total 2,000m CPU; Gate 8 must account for system/KEDA/rollout headroom, archive/backup and spending scope. Existing course environment acceptance and representative report/evaluation remain open.

## Gate 6 closure December 4 2026

Commit boundaries: aedc4ba adds the fixed-allocation acceptance harness, accurate arrival-time bookkeeping and tests; d650715 adds planned one-to-four/controller overlays plus schema/resource/isolation validation; e527b8f verifies real PowerShell controls, interruption/graceful scale-in, Grafana stage capture and precise counter-window accounting, with synchronized runbooks/results. This final documentation-only boundary closes retention. No public push.

Confirmed all owned containers exited, no running containers, observer stopped, all volumes retained and pre-existing engine left running. Last DB baseline has 1,155 checksum-valid results and zero unfinished/unpublished work/flags; prepared users/jobs/entries remain 3/10/2,268. Publisher defaults, model none and one consumer were observed before stop. Final known-credential scan and 110 local-document links passed. The ignored public-evidence manifest hashes sanitized measurements/screenshots/failures and source/configuration files at e527b8f, excluding credentials and private raw logs. There are no remaining Gate 6 failures; sampling gaps and unsuccessful initial checks remain documented. Uncommitted closure changes are PROGRESS.md and GATE6_RESULTS.md only; confirm clean Git status after commit. Gate 7 has not started.

## Gate 6 work checkpoint December 4 2026

The user authorized the complete autonomous local rehearsal. Rechecked a clean checkout, stopped owned containers, retained volumes, pinned Gate 5 image and adequate host memory; no unrelated running containers. Reused timesheet-gate2-20261203 and prepared private Gate 6 configuration/evidence under artifacts/gate6-20261204/. Actual UI login/monthly/annual export succeeded with zero browser errors; the 738-row annual CSV passed independent oracle/checksum verification. Separate publisher/broker/worker guardians verified 21/13/10 artifacts and cleanup, with real screenshots retained. These initial walkthroughs used the retained Gate 5 image.

Added a local-only fixed-capacity acceptance harness: exact deterministic three-owner recipe (18 arrivals, 34 tasks, fifteen separate/three consolidated requests), explicit manual Compose capacity, equal resource windows, actual CPU/memory/native queue observations and partial-coverage reporting without filling gaps. An initial workload completed correctly but failed the tight planned-time check: recording the first plan timestamp after a journal fsync shifted it by ~142 ms. Pair wall/monotonic clocks before journal application so submission delay stays in submitted_at. A regression test injects a slow journal and verifies that boundary. The failed attempt and all its accepted work remain retained.

Full regression on gate6_test and exports.test: 92 passed, 36.86 seconds, six existing dependency deprecation warnings. No schema/dependency change. New tests cover the request mix, missing-resource coverage, planned timing and deployment command/credential failure boundaries with no live cluster calls. Backend image timesheet-lab/gate6-backend:20261204 identity sha256:63894a567a2ce10eb69da2f39f0f1ead345ee74bc4b5cad5d8cde714b4bac1f5 is active locally. First corrected fixed-one trial: all 34 artifacts verified, 79.0523 seconds from first acceptance to last commit, zero missed arrivals/observation errors. Remaining repetitions and control/scale-in/interruption checks are pending.

Static preparation adds source-only one/two/four/automatic demonstration overlays, private persistent controller/configuration, narrow publisher token mount and ingress paths. All fourteen configurations passed native Kubernetes v1.36.6 OpenAPI and checksum-verified KEDA 2.21.1 CRD schema checks. Initial validator Windows decoding was corrected to explicit UTF-8. Resource review: four worker CPU requests total 2,000m before node/system overhead; future node sizing must account for this. This is configuration evidence only. No cluster deployment, cloud readiness or KEDA timing is established. Remaining acceptance, cleanup and commit boundaries will be recorded on closure.

## Gate 5 verification December 3 2026

Added current-view UI windows and exact bot scopes, finite typed operator observations with independent source timestamps, bounded-label metrics, publication-cycle identities and a worker busy gauge. A separate read-only host observer samples the owned Docker project/SQL/logs and reconciles timestamped Grafana annotations with deterministic hashed tags. The controller gains no DB/Docker authority; application JWTs and publisher tokens cannot invoke operator observation endpoints. Existing snapshot/outbox/confirm/manual ACK/idempotent result boundaries remain.

Actual browser export beside Grafana passed, including a 738-row annual consolidated Alice CSV checked against persisted checksum and independent fixture expectations. Publisher/broker recovery verified 21/13 artifacts across eight requests each. Worker recovery verified ten artifacts and same-task commit/crash/redelivery/duplicate ACK; the final repeat passed after correcting a nonmonotonic Docker restart-count-delta assertion. Normal/burst/normal verified 24 artifacts across eleven requests. Final query audit executed every target, checked absent Kubernetes series, verified two-second local datasource resolution and matched 148 annotations within one millisecond with unique event identities. Observer interruption verified stale measurements disappear. Actual screenshots were inspected; sample gaps and earlier failed attempts are retained honestly.

Final full pytest: 85 passed (72 unit/control/fixture, thirteen real PostgreSQL/RabbitMQ integrations) in 26.52 seconds, six existing dependency deprecation warnings. Tests use gate5_test and exports.test only. Ruff, changed-file format, OpenAPI freshness, PowerShell/Node syntax, actual promtool/Compose checks, static overlay/resource/placement checks and 99 changed-document links pass. Five historical operator files flagged by a broad formatter remain untouched. No schema/dependency/frontend change. Headless Edge exercised the actual unchanged UI image.

Resolved failures include incompatible default Grafana drilldown preinstallation, virtualized/canvas browser waits and exact-request completion, normalized colon tags, slow independent sampling/annotation catch-up, and a repeat recovery false-negative when manual stop/start reset the restart counter. The latter run still verified all ten files and cleanup; its Failed result is retained separately from the later successful repeat. A final read-only closure helper initially omitted Docker exec stdin and passed after correction. No application data was removed to hide failures.

Before shutdown: three prepared users, ten jobs, 2,268 entries, 313 valid-checksum results, no unfinished/unpublished tasks or crash flags, one idle consumer and an empty application queue. Final backend timesheet-lab/gate5-backend:20261203 identity sha256:003d29e5bb498021f2aa34d67203a4f39dd46ce0886d2d318048badc58f6433c; one worker WORK_MODEL=none with legacy zero. Private files and raw evidence stay ignored under artifacts/gate5-20261203/. Source-linked public manifest excludes environments/tokens/passwords/configuration. No public push. Commit boundaries and final stopped state follow in the closure entry.

Next: Gate 6 full local rehearsal, manual one/two/four Compose allocation and static Kubernetes/KEDA/resource checks. Real automatic one-to-four behavior, remote adapter delivery, cross-node networking and deployment remain AWS gates. Course EC2 acceptance, representative evaluation/report, archive/cost review and later retirement remain open.

## Gate 5 closure December 3 2026

Local commit boundaries: 7ff8cbb implements scoped telemetry, the read-only observer, runtime signals and repeat-safe recovery proof; f5f8ff5 provisions the dashboard/local monitoring and adds browser/query audit tools plus synchronized runbooks. This documentation-only closure records final retention. No public push. Final source-linked manifest under artifacts/gate5-20261203/public-evidence-manifest.json hashes the verified source/evidence and excludes credentials/configurations.

Shutdown verification observed all owned containers exited, no running containers and observer stopped; retained all volumes and left the pre-existing Docker engine running. No unrelated workloads changed. Final app baseline is three users, ten jobs, 2,268 entries, 313 checksum-valid results, zero unfinished/unpublished work or crash flags, publisher defaults and one worker with model none/legacy zero. Promtool validated the actual mounted configuration. Final changed-document link check passed 106 references. Uncommitted closure changes are only PROGRESS.md and GATE5_RESULTS.md; confirm clean Git status after their commit. No remaining Gate 5 acceptance failure; earlier failed attempts and measurement gaps stay recorded. Next action is Gate 6 when requested.

## Gate 4 completed December 3 2026

Commit boundaries: 29e35b0 adds recovery claims/paused preparation, scoped operator SQL and task-correlated worker crash/ACK events plus real result-commit failure/redelivery checks. a116c54 adds the detached host guardian, thin demo-recovery.ps1 commands, Windows checkpoint read/write safeguards, guardian tests and synchronized runbooks/contracts/navigation. The following documentation-only commit records final cleanup and gate tracking. No public push. Confirm clean Git status after closure.

Each scenario claims controller ownership from a fresh healthy idle baseline, validates original Compose project/service container IDs, starts a paused scoped bot session, persists a restoration deadline before mutation, then admits bounded real requests over time. Application/controller credentials gain no Docker/DB authority. Ordinary traffic/publisher mutations and overlapping guardians are rejected while recovery owns the lab. The guardian runs detached from the short-lived presenter client; Status/Restore/Stop/Recover reconnect by run ID. It uses the operator's local Docker socket, fixed one-worker capacity and the same backend image; no new VM or service stack is introduced.

Final acceptance: publisher c5826055-fb64-43f2-8d75-fa12b4a1be20 accepted eight requests while the publisher was stopped and verified 21 artifacts after timed restoration; broker 36c4ff42-0524-4bad-bfca-a8b35768a0e5 survived actual starting-client termination, accepted eight requests during RabbitMQ outage and independently restored/verified thirteen artifacts. Worker e0e48370-9367-46a3-bc28-5cd0f38ec1b1 produced the same 284-row annual task's commit/crash/redelivered receipt/duplicate ACK sequence, observed restart increase, one saved target result, cleared flag and ten verified artifacts across eight requests. Presenter Restore acted before its ninety-second deadline. Explicit replay test 19635400-2e63-405b-8f9a-c17b712beaa9 killed the actual guardian of a bounded two-request publisher scenario, then Recover restored the saved original container/claim and verified three artifacts. Overlap rejection is retained. rows-v1 base 1/per-row .02/cap 18 and legacy zero stayed fixed; these are functional recovery checks with disclosed modeled wait, not throughput/KEDA/cloud measurements.

Full regression: 73 passed (61 unit/control/fixture and twelve real PostgreSQL/RabbitMQ integration), 16.08 seconds, six known Starlette/httpx/Pika deprecation warnings. Fixtures reset only gate4_test and exports.test. Ownership, snapshots, modes, failed publication/backoff, duplicate persistence, commit-before-ACK recovery and failed-result-commit no-ACK behavior pass on real services. New tests verify claims/release/restart, project scoping, ordered task-specific proof, bounded schedules, lock/error separation, Windows read/write sharing and preservation, refused unarmed faults, fallback service restoration, released-run protection and drain/completion races. Recovery tests still pass after separating core/guardian test files. Ruff/format, application OpenAPI freshness, Compose configuration, PowerShell parse/actual commands and documentation links pass. No schema/dependency change; unchanged frontend build/browser checks were not repeated.

Retained failures and fixes: Windows checkpoint read/write sharing initially broke preparation/status; added bounded retries. An overbroad OS-error handler mislabeled a journal failure as lock rejection and overwrote a baseline; now only lock acquisition produces AlreadyOwned. For run 9284d77f-0f9b-42a9-9412-59a43777d798, explicitly started the original publisher and repaired its journal from an earlier recorded baseline after revalidating every exact container ID/project/service; its one artifact verified and cleanup completed, while that scenario remains Failed. The earlier broker preparation failure admitted zero work and cleaned up. A fully drained worker could complete between status and Drain; now drain precedes removing the fault barrier and same-session completion is idempotent. Its earlier failure/Recover timeline is retained. Windows Python launcher and actual process PIDs differ; actual-client/guardian termination tests now target recorded real process IDs. A final read-only report script missed its armed-task field, raised KeyError, and passed after correction. No final acceptance failure remains; historical failures are not erased or counted as passing initial trials.

Before shutdown: three users, ten jobs, 2,268 entries, 212 saved results with valid persisted checksums, zero unfinished/unpublished work and zero armed crash flags. Controller Completed with no operation/fault, publisher defaults, one idle worker and empty application ready/unacknowledged queue. Restored WORK_MODEL=none/legacy zero and verified worker runtime configuration. Stopped only timesheet-gate2-20261203, retained all volumes/evidence, observed docker ps empty, left the pre-existing engine running. No unrelated workload, AWS, VirtualBox or local Kubernetes action. Final image identity is in GATE4_RESULTS.md.

Sanitized state/timelines, scoped DB observations, filtered worker proof, controller snapshots, actual-PID interruption/replay records and a source-linked hash inventory remain ignored under artifacts/gate4-20261203/. Private fixture/token/environment/configuration files are excluded. The guardian survives client loss; host/Docker loss or forced guardian death requires explicit replay after access returns. Missing/replaced original containers and uncertain admissions require investigation; cleanup never deletes accepted work/results. Uncommitted closure changes are documentation only; confirm no remaining changes after committing them.

Next priorities: (1) Gate 5: current-run Grafana request/task/outbox/worker/recovery views and applied/observed annotations, including fresh operator observations while the publisher process is stopped; (2) Gate 6: full local Compose rehearsal/static Kubernetes checks; (3) release packaging, then the Gate 8 archive/backup/cost review before replacement. The historical EC2 deployment/helper remains unchanged. Remote watchdog deployment, NetworkPolicies and real 1–4 KEDA behavior remain later AWS acceptance work. Instructor environment acceptance and representative evaluation/report remain open.

## Gate 3 completed December 3 2026

Implementation commit 7bab789 adds the controller, durable one-writer revision/admission journal, API-only bot engine, scoped token-file authentication, thin Python/PowerShell client, optional Compose overlay and publisher runtime subscriber. Default profiles are 30/10/3 seconds per active user, staggered over the interval, with a configurable five-to-one separate/consolidated cycle. Arrivals continue independently of accepted work. Session duration/request/outstanding-work bounds drain admission; metrics expose missed slots and offered/accepted/completed/verified counts. Operator events are observations only; the controller has no infrastructure credentials or database connection. No schema/dependency change.

Publisher defaults are one-second post-cycle wait and cap 100 eligible records. Live changes interrupt waits and finish an in-flight record before application; one-row SKIP LOCKED selection, persisted retry eligibility, mandatory persistent sends, confirms and publication commits remain. An independent observer refreshes DB backlog/timestamps during graceful pause or long publication waits. Last broker-check time is separately tracked, preventing a stale connection result from establishing a fresh session baseline. Overrides have bounded leases and fall back locally to startup defaults during control loss. Worker transaction/ACK behavior is unchanged.

Real Compose checks: normal/burst/normal and publisher pause/pacing/drain produced 14 requests/28 verified artifacts; accepted requests accumulated durably while publication paused, and batch two/interval two drained gradually. Pause held offered count stable. Restart with pending work retained all twelve request IDs and paused admission; explicit Resume added one request, then Stop completed verification of thirteen requests/27 artifacts. A five-second publisher pause expired while the controller was stopped, confirmed through publisher metrics; reconnection reported the command expired. The final image's five-second session deadline automatically drained seven requests/twelve verified tasks. Earlier deadline evidence remains separately retained. All tests used one consumer, WORK_MODEL=none and real CSV rendering; no KEDA/cloud/CPU-throughput claim.

Final pytest: 54 passed (44 unit/control/fixture and ten real PostgreSQL/RabbitMQ integration), 16.83 seconds, four known dependency warnings in the Starlette/httpx and Pika categories. The dedicated gate3_test database and exports.test queue isolate destructive fixtures. New tests cover auth scopes, one-writer lock, revisions/replay/conflicts, freshness/bounds, cached lease expiry/new controller generation, restart/uncertain admission, unexpected child errors stopping traffic, and real capped publication/pause boundaries. Existing ownership, immutable snapshots, output modes, duplicate persistence, failed publish retry and commit-before-ACK redelivery still pass. Ruff, application OpenAPI freshness, Compose configuration, PowerShell syntax and actual PowerShell command/export checks pass. The unchanged frontend was not rebuilt/retested.

The initial sandboxed Windows asyncio test stalled in socketpair setup; interrupted it after collecting the stack and reran outside the socket restriction. An initial PowerShell argument-array construction error was corrected before a session was accepted. A read-only Docker assertion hit shell quoting and passed via stdin. These harness problems are resolved; no failing application check remains. Unexpected/ambiguous application admission is durably marked uncertain and never blindly POSTed again. It requires operator investigation; there is no destructive force-reset shortcut.

Reused only owned timesheet-gate2-20261203 volumes/ports, with a new gate3-backend image and separate persistent demo-state volume. Final image ID is recorded in GATE3_RESULTS.md. Before shutdown: three users, ten jobs, 2,268 entries, 120 valid-checksum saved results, zero unfinished tasks/outbox and zero application ready/unacknowledged messages. One consumer, model none, publisher defaults restored and controller Completed. The separate disposable integration queue retains five fixture messages. Stopped only this Compose project, retained all volumes, confirmed docker ps empty, and left the already-running Docker engine as found. No AWS, VirtualBox, public push or unrelated-workload mutation occurred.

Thirteen sanitized evidence files, exact timestamps/IDs/verifications, scripts and source-linked hash manifest remain ignored under artifacts/gate3-20261203/. Credentials remain in separate ignored fixture/env/token files, excluded from the public hash inventory. Commit boundaries: 7bab789 contains runtime implementation and interface/runbook/results documentation; the following local docs commit closes gate tracking, navigation and this handoff. Confirm clean Git status after that commit; no public push.

Next priorities: (1) Gate 4: distinct publisher, broker and targeted worker-crash scenarios, coordinated session ownership and a bounded restoration watchdog independent of the interactive terminal; (2) Gate 5: current-run Grafana graphs and applied/observed annotations; (3) Gate 6: full Compose rehearsal and static Kubernetes configuration checks. The 1–4-worker KEDA graph, NetworkPolicy enforcement and remote controller delivery remain AWS verification in later gates. Gate 8 archive/backup/cost review remains required before replacing old resources. The old EC2 helper/deployment is unchanged and must not run mutation scenarios concurrently with the new controller. Course environment acceptance and representative evaluation/report remain open.

## Gate 2 worker integration completed December 3 2026

Added WORK_MODEL=rows-v1 and validated base/per-row/cap settings, default disabled in Compose/Kubernetes/example configuration. The model uses actual output rows after real rendering, capped at eighteen seconds by default/thirty by validation; mixing with legacy workload knobs is rejected. CSV rendering and observed modeled wait have separate histograms and task_work_finished events. No generation/wait holds a DB row lock, and completed redelivery skips both. The existing commit/uniqueness/ACK flow and AMQP heartbeat thread remain unchanged. No schema/dependency changes.

Observed a real two-consumer check with Alice's 738-row annual export followed by Bob's 36-row monthly export. Alice's requested/observed wait was 15.76/15.76018s and acceptance-to-commit 15.972592s. Bob's was 1.72/1.72015s and 2.743297s; he completed while Alice remained processing. Both downloads passed the independent fixture oracle. Actual runtime CSV rendering was 0.0105645s and 0.0066498s. This is functional consumer concurrency with disclosed modeled service time and manual allocation, not CPU/AWS/autoscaling evidence. The exact five-to-one recipe yields candidate normal/busy/burst all-user intervals 30/10/3s and modeled offered work 0.411/1.233/4.11 service-seconds per second; actual scheduling belongs to Gate 3.

Final pytest: 36 passed (27 unit/nine real integration), 13.68s, same three known deprecation warnings. Added explicit tests for task-row model scope/completed-redelivery work skipping and the missing-private-state CLI guard. Ruff/OpenAPI checks pass; existing and EC2 overlay rendering/invariants pass with no cluster contact. System Python lacked PyYAML and the first offline cache attempt could not resolve it; used pinned PyYAML 6.0.3 in an isolated uv artifacts tool environment, leaving app dependencies unchanged. Startup/offline-cache outputs and passing reruns are retained; the missing-module error is recorded here. The earlier Docker-not-ready HTTP 500 is preserved as a startup transient.

Final application DB: three users, ten jobs, 2,268 entries, forty-one results, all checksums valid and one result per task, zero unfinished tasks/outbox. Restored one exports consumer with model none/legacy controls zero and zero ready/unacked messages, then stopped only timesheet-gate2-20261203 while retaining its data/volumes. Docker remained running because unrelated containers were active. No operator mutation targeted those workloads; no AWS/VirtualBox action or public push occurred. Raw reports/logs/screens/config remain ignored under artifacts/gate2-20261203/; fixture-private.json and private.env are excluded from public evidence/checksum inventories.

Commit boundaries: 50e3df4 contains fixture/API verification and calibration foundation; next local commit is feat: calibrate bounded row-based worker processing. Only worker/model configuration, size-check/test additions and synchronized docs belong to this boundary. Verified ten UTF-8 documents/65 relative links, nineteen public evidence hashes with credentials excluded, eleven ordered gates and Gate 2 complete/Gate 3 next; Ruff and git diff --check pass. Source tests above have passed. Confirm clean status afterward. Next: Gate 3 per DEMO_CONTROL_CONTRACT.md, preserving Gate 2 inputs/model. Known limits: live control process absent; graceful publisher pause/dynamic polling and independent outage helpers still planned; static K8s checks do not prove four-worker cloud scaling; Gate 8 archive/backup/cost review remains pending.

## Gate 2 fixture foundation December 3 2026

Implemented demo/fixtures.py, data_cli.py and calibration.py plus the pure RowWorkModel value object. Seed 6397 generates Alice 1,096 entries/five jobs, Bob 738/three, Charlie 434/two over June 2025-November 2026. Separate/consolidated selection is a repeatable five-to-one cycle with rotating jobs and monthly/quarterly/annual periods. Oracle values derive from original fixture intervals without calling the production renderer/snapshot helper. Namespaced credentials are generated into ignored private state before signup; seed reconciliation refuses unexpected edits/data and never deletes or blindly retries POSTs.

Pure fixture checks passed, including nonoverlap, known DST/month clipping and mode mix. Real-service integration tests passed eight cases (six existing plus two new) in 11.56s with the same three dependency deprecation warnings. New tests verify resume after an API commit/response loss, zero duplicate insertion, refusal of extra entries, and original CSV values after live job/entry edits. Added state/credential isolation tests as well. Full API seeding into timesheet-gate2-20261203 completed and a repeat created zero records. Original projects/volumes were preserved through dedicated ports 45433/45674/45675/48001/48081 and gate2-specific image tags. An initial build ran before Docker was ready and returned HTTP 500; preserved that output as build-startup-not-ready.txt, waited for actual engine readiness and successfully rebuilt/started the isolated stack.

Thirty render repetitions across thirty-nine task cases passed deterministic-output and oracle checks. Alice's annual consolidated output has 738 rows and median rendering 0.00767815s; its proposed rows-v1 wait is 15.76s. Bob's monthly combined output has 36 rows/1.72s proposed wait. These are actual rendering samples and explicit modeled-wait predictions, respectively. Complete API verification passed eighteen monthly/quarterly/annual requests and thirty-nine downloaded task artifacts across both modes for all three users. Raw calibration, seed reports/private state, verification and integration output are under ignored artifacts/gate2-20261203/. Finish runtime model/concurrency evidence before marking Gate 2 passed.

Local commit boundary: feat: add repeatable demo histories and API verification. Runtime changes to shared/config.py, observability.py, worker/main.py, infra/compose.yaml and test_workload.py are in progress for the next commit and excluded from this first boundary. No AWS or VirtualBox actions occurred. Gate 2 remains open; next verify all fixture exports, finish worker cost integration, test real two-consumer overlap, then stop the owned stack and update the gate ledger.

Gate 1 remains complete. Its passing Compose baseline and controller contract are recorded in GATE1_BASELINE.md and DEMO_CONTROL_CONTRACT.md. No new live controller or one-to-four autoscaling has been implemented. The user-reported stopped AWS nodes have not been changed; replacement/retirement remain behind Gate 8 review.

## Environment correction December 3 2026

The user clarified that earlier VirtualBox attempts were unreliable, convoluted and time-consuming, and were the reason for moving to AWS. The agent incorrectly introduced another local VM requirement in the rebuild plan. Removed that requirement and updated AGENTS.md so future work follows Compose locally and K3s/KEDA on AWS. No VirtualBox or replacement local Kubernetes platform is required by the plan. The Gate 1 VM inspection was read-only; no guest, disk or network was created, started or reconfigured.

Gate 6 now verifies the full locally testable flow with Compose, fixed worker counts and static Kubernetes/bootstrap checks. Actual KEDA/HPA replica changes, Kubernetes-specific Grafana panels, scheduling, PVCs and cross-node behavior remain mandatory AWS acceptance evidence in Gates 9-10. Gate 7 rehearses installation/update in Compose and validates cloud artifacts without claiming a local Kubernetes deployment. All passing Gate 1 application results stand. The instructor-acceptance question remains a course limitation; it is not an instruction to return to VirtualBox.

Documentation-only correction: synchronized the gate plan, accepted specification, baseline report, controller contract, architecture, deployment/evaluation guidance, study-guide entry, navigation and working agreement. No application tests need repeating because application/configuration source is unchanged. Verified twelve UTF-8 documents, 94 relative links, eleven ordered gates, revised Compose/AWS ownership and Gate 2 still next; git diff --check passes. Local commit boundary: docs: use Compose locally and verify Kubernetes on AWS. No container, VM, AWS or GitHub operation occurred. The following older checkpoints retain historical proposals, superseded by this correction. Confirm clean Git status after commit.

## Gate 1 baseline completed December 3 2026

Baseline source was commit 2680e51. Inventory found Python 3.13.1, uv 0.11.2, Node 24.15.0/npm 11.12.1, Docker 27.4.0/Compose 2.31.0 and VirtualBox 7.2.16. Host has 15.88 GiB RAM, four physical/eight logical CPUs and approximately 94.94 GiB free C drive space; available RAM initially 7.89 GiB. The existing CSCI4335-VM01 is powered off with two vCPU/four GiB; its guest was not booted or modified. Hardware/VBox queries needed execution outside the restricted shell. Plan a separate local lab at infrastructure 2.5 GiB/two vCPU and compute two GiB/four vCPU, with at least 6.5 GiB host memory available before boot. Immediate post-Docker shutdown free RAM was about 6.11 GiB; the final settled check found 8.36 GiB, meeting the budget. Gate 6 must recheck headroom before starting guests. No local cluster has been created or claimed verified.

Ruff passed; OpenAPI snapshot is current; pytest non-integration: two passed/six deselected in 12.20s; uv pip check: 41 packages compatible; frontend TypeScript/Vite build passed (44 modules). Created isolated Compose project timesheet-gate1-20261203 with ports 45432/45672/45673/48000/48080, new volumes and gate1-specific image tags, preserving existing projects/data/0.1.0 images. Rebuilt the current source. Six real PostgreSQL/RabbitMQ integration tests passed/two deselected in 11.69s, with three existing Starlette/httpx/Pika deprecation warnings. A separate gate1_test DB and exports.test queue confined destructive test fixtures.

Headless Edge Playwright passed the existing workflow in America/Chicago: one test, 19.1s total. Used an isolated working/output directory to preserve historical screenshots/downloads. The downloaded one-row Acme CSV has 28,800 seconds and 09:00-17:00 -06:00 timestamps; SHA-256 74b2a24364c7f0fbe1203a5b513d2cb0249fe2df36a7877ef2b872c864e8488c matches persisted bytes. Three results exist with one per task, zero unfinished tasks/outbox and HTTP 200 frontend/API readiness. An initial ad hoc verification assertion wrongly expected unique checksums; corrected it to task-ID uniqueness because separate/consolidated output can legitimately share bytes. Retained this correction in the evidence, without changing application code.

Raw integration/browser logs, ignored Compose override/private settings, HTTP/CSV verification, status snapshot and desktop/mobile screenshots are under artifacts/gate1-baseline-20261203/. Starting Docker Desktop resumed four unrelated containers via their existing policies; no mutation targeted them, and later inventory observed them exited. Stopped only the Gate 1 project, retained its volumes, verified docker ps empty, then stopped the Docker Desktop session started for testing. No AWS calls, VM modifications, data deletion, dependency changes or public push occurred.

The planned controller uses a private authenticated HTTP channel with operator/publisher scopes, persistent revisions and explicit applied acknowledgements, independent bot arrivals, bounded runtime settings, operator-owned fault restoration and safe interruption semantics. The contract is documentation, not implemented functionality. Relevant existing component contracts were read before defining it.

Local commit boundary: docs: verify Gate 1 baseline and define demo controls. Only baseline/contract documents and synchronized plan, architecture, navigation and handoff are changed; confirm clean Git status after commit. Verified six UTF-8 documents, 46 relative links, Gate 1 complete/Gate 2 next and seven hashed evidence files with private configuration excluded; git diff --check passes. Application checks above already passed against unchanged source. Next: Gate 2 fixture/processing work. Known limits: live controls/new workload are unimplemented; local K3s readiness and headroom remain Gate 6 checks; external-process fault recovery is Gate 4; cloud scope/pricing, December 3 raw export and restored backup remain later gates. No current failing application baseline test remains.

## Demo redesign checkpoint December 3 2026

The user completed a guided run and pasted successful terminal summaries: worker crash after commit/before ACK and broker-outage recovery passed; fixed-one completed 40 tasks in 88.990002 seconds (0.4494886965 tasks/s), fixed-two in 45.131315 seconds (0.8863025595 tasks/s), automatic in 53.094815 seconds (0.7533692320 tasks/s), with two Ready workers observed and return to one. All summaries reported successful baseline restoration. These are user-provided outputs for the existing disclosed two-second-delay/empty-job workload, not new agent-executed trials. The final pasted Status showed ready true, 633 retained results, no unfinished tasks/pending outbox, no autoscaler or synthetic override. The user then confirmed both instances Stopped. Their stopped state was not independently re-queried in this turn.

The user wants meaningful Alice/Bob/Charlie fixtures, mixed export modes, dynamic traffic and publisher pacing, distinct recovery commands, a presenter-controlled normal/burst/normal session with one-to-four workers, and Grafana as the main visual after two brief UI exports. They considered replacing the nodes with CI/CD, then explicitly selected local verification and a reproducible fresh deployment without CD. PROJECT_SPEC.md now records these accepted requirements separately from the earlier implementation; architecture and navigation link to the gate plan.

The existing publisher already limits a cycle to 100 records using individual eligible-row transactions and approximately one-second waits. New pacing/live-control behavior remains planned. The local archive inventory found only artifacts/demo/evidence-20261201-023829.tar.gz; exporting December 3 raw evidence and verifying a database backup remain Gate 8 work before retirement. No Git remote or Actions workflow directory exists; none was created. Existing credentials, images, instances, data and classroom VMs were untouched.

Validation for this documentation milestone: reviewed plan/requirement alignment and pass criteria; verified six UTF-8 documents, 64 relative links and eleven ordered gates with exit evidence, with Gate 1 marked next. git diff --check passes. No application tests are required for the documentation-only change. Local commit boundary: docs: plan gated local-first demo rebuild. Before commit, the only uncommitted changes are the new plan and synchronized specification, architecture, navigation and this handoff; confirm final Git status after committing.

Next steps in order: (1) begin Gate 1 with read-only local runtime/resource/workload inventory and baseline checks; (2) define the controller contract, then implement fixture/calibration and live-control gates in reviewable commits; (3) pass real local K3s/KEDA and release-installation gates before fresh cloud provisioning. Known limitations: the redesigned demo is unimplemented, the local baseline has not been rerun for this redesign, exact replacement type/eligibility/cost and backup/export review are pending, and existing instructor-environment acceptance/resource-evaluation limitations remain. Preserve failed checks and record their exact reproduction; do not replace Kubernetes scaling evidence with Compose results.

## Earlier deployment and presentation checkpoint December 1 2026

Working prototype at `C:/dev/projects/uca_cloud_computing_final_project`, branch `main`; no remote configured. The optional two-node EC2/K3s application is deployed and functionally verified under the user's USD 20 credit allowance. Eight real-service tests, actual worker/broker recovery, KEDA 1->2->1, policy denial, monitoring and PostgreSQL pod persistence checks passed. Both retained EC2 instances were restarted on December 1 at about 10:46 a.m. Central for the user-requested happy-path demonstration. The app passed happy-path verification, then the tunnel disconnected after the laptop changed networks; the SSH /32 must be refreshed before reconnecting. The existing guest timers stop the nodes at about 12:46 p.m. Central. Disks remain retained for the user-selected seven-day window. Three repeated trials per allocation condition and three recovery rehearsals are recorded. The current 32-slide final presentation follows the scenario, synchronous and initial asynchronous designs, failure-driven mechanisms, actual lab/demo and evidence, broader AWS considerations, conclusion and Thank you. It includes 27 editable system/workflow diagrams and conversational transcripts in native notes; presenter instructions stay in notes. The original 43-slide preparation deck remains separate. Both are saved privately in Spaces with PowerPoint export through the UI. Representative CPU/resource evaluation and instructor acceptance of EC2 as primary remain pending. The official dollar estimate still returns DataUnavailableException. See the latest checkpoint and AWS_DEPLOYMENT_PLAN.md.

## Verified environment

- Git commit identity already configured for Fabrice Faustin; do not replace it.
- Windows Python 3.13 and uv available; Node v24.15.0 / npm 11.12.1 available.
- Docker engine 27.4.0 reachable outside the restricted command sandbox; no containers were running when checked.
- Host: 15.88 GiB usable RAM, 4 physical cores/8 logical processors. Guest reports Ubuntu 26.04.1 LTS (os-release VERSION_ID inconsistency is recorded below); private SSH and K3s v1.37.2+k3s1 are verified.
- Current saved VM settings: CSCI4335-VM01, 4096 MiB RAM, 2 vCPUs, NAT + host-only Adapter 2. Existing classroom port forwards are preserved. User rebooted and verified both nproc and Kubernetes node capacity report 2 CPUs, at private IP 192.168.56.10. Subsequent diagnostics showed recurring NotReady transitions and guest-wide soft lockups; current VM state is not reverified. The preceding Aborted shutdown status remains unexplained.
- Project location is outside the initial chat writable roots, so filesystem/Git/Docker operations may require tool escalation. The user explicitly requested this location and authorized local incremental commits.

## Milestones

- [x] Read course PDFs, proposal diagram, teacher feedback; agree architecture and functional semantics.
- [x] Initialize Git before implementation.
- [x] Capture durable specification, architecture, documentation policy, and agent/handoff instructions.
- [x] Shared backend models/migrations, immutable snapshots, auth and HTTP contracts.
- [x] Publisher confirms/retries and worker persistence/ACK/recovery, including actual process crash/restart.
- [x] Three-view frontend and export progress/downloads, including desktop/mobile browser workflow check.
- [x] Compose run path and meaningful real-service integration checks.
- [x] K3s manifests, monitoring dashboard and scenario/evidence tools, now deployed/checked on two-node EC2/K3s; VirtualBox application deployment remains unperformed.
- [x] Live AWS MCP, plan/credit/budget inspection, regional eligibility/quota checks, and two-node EC2 deployment design with validated usage inputs.
- [ ] Dollar estimate: official Pricing Calculator helper returned DataUnavailableException; no cost estimate produced.
- [ ] Actual VirtualBox deployment, representative resource experiments and final report (saved concurrency results and presentation now exist).
- [x] Optional real EC2/K3s deployment after explicit scope/credit allowance; functional checks passed, final stopped retention selected.

## Next actions

1. Preserve the user-selected stopped EC2 lab for the seven-day window (cleanup due 2026-12-08); confirm actual stopped state/credits at handoff. No automatic deletion or hard dollar cap exists. Resume only when the user requests further lab work; refresh public endpoints/host-key bindings and verify readiness after any start. Stay within USD 20 credits, the Free plan and the existing scope. Official dollar pricing remains unavailable; do not upgrade or expand scope silently.
2. Preserve the existing local assets: guest source is ~/timesheet-lab at Windows commit f233113, image transfer/checksums/containerd import are complete, and Windows remains the authoritative Git checkout. The local VM is an unstable fallback; do not resume deploying into it unless the user chooses that path.
3. The selected EC2 infrastructure, K3s/KEDA, placement and application deployment are implemented and verified; see infra/aws/README.md. Instructor acceptance is still required before EC2 becomes the primary course evaluation target. Saved repeated allocation trials establish the disclosed latency/concurrency comparison; expand evaluation with representative work rather than treating those trials as CPU-efficiency evidence.
4. EC2 cross-node SQL/AMQP/service paths, policy denial, local-path pod recovery, retained cold restart and observability were verified during rehearsals. On the next authorized start, recheck readiness, endpoint changes, PVC mounts, timers and telemetry. No startup was performed during slide creation; permanent node/disk/AZ loss remains outside demonstrated guarantees.
5. EC2 pins K3s v1.36.6+k3s1 and KEDA chart/app 2.21.1 are installed and functionally checked, within the documented compatibility range. Existing classroom K3s 1.37.2 is preserved. Account for Flex CPU performance limits when interpreting throughput; do not infer CPU speedup from the delay-based scaling smoke test.
6. Three repeated fixed-1/fixed-2/automatic trials and three recovery rehearsals are saved in LIVE_DEMO_RESULTS.md. Next calibrate representative CSV/CPU work and a common resource-observation window. Current workload CLI supports one burst plus observation tail; schedule/implement the second burst at a fixed offset before claiming that experiment automated.
7. Use PRESENTATION_LEARNING_COMPANION.md to understand each diagram and stage, then rehearse the current final deck's full or condensed narration and export it to PowerPoint through the saved deck UI if needed; complete the report and representative resource evaluation. Existing AWS authorization is recorded above; do not ask for it again within the agreed scope, but do not upgrade or add resources without a new scope/cost decision.
## Evidence and limitations

- Backend: `uv sync --extra dev` resolved/locked 41 packages; `ruff check .` passes.
- `TEST_DATABASE_URL=.../timesheet_test`, `TEST_AMQP_URL=...`, `python -m pytest -q --tb=short`: **8 passed**, including 6 real PostgreSQL integration tests; RabbitMQ confirm/redelivery test uses a real broker. Disposable test DB is separate from application DB.
- Covered ownership/all-or-nothing selection, range clipping, edit-resistant snapshots, empty files, consolidated task count, concurrent duplicate persistence, publication failure retention, broker redelivery after result commit, and validation; two pure tests cover DST/CSV determinism.
- Integration services: PostgreSQL 17.7 and RabbitMQ 4.2.1 on Docker Desktop, Compose project `timesheet-lab`. These are development checks, not VirtualBox/K3s results.
- Initial sandbox network failures were resolved by running localhost integration checks with permitted tool escalation. Dependency warnings include Pika BlockingConnection deprecation and Starlette/httpx test client deprecation; APIs currently work, but review before upgrading to future major versions. Alembic configuration warning corrected.
- Frontend: TypeScript/Vite build passes after source formatting. `npx playwright test --reporter=line`: **1 browser workflow passed**, exercising signup, 3 jobs, one entry, selected subset (excluding another job), empty CSV, download, consolidated export; desktop/mobile screenshots visually inspected. Uses isolated headless Edge on Windows.
- Both Docker images build. Full Compose stack starts with migrations/API health sequencing. Three-request smoke burst completed and all 3 downloads matched deterministic snapshot rendering byte-for-byte. Raw smoke runs under `artifacts/runs/`; one interrupted earlier run is retained, not treated as success. Smoke timing is not class evaluation evidence.
- `python tools/verify_recovery.py`: **passed**. Actual worker exited 86 after result commit, Compose restarted it, real broker delivery had redelivered=true, one result remained with matching checksum. Broker stopped; API accepted 3 requests and stayed ready, all 3 intents remained pending; after broker restart all completed with matching checksums. Raw summary/log in `artifacts/recovery/`.
- `kubectl kustomize` base, static-two/autoscale/two-vm and monitoring render locally. Prometheus v3.2.1 promtool `check config --syntax-only` passes. Full offline check correctly cannot validate cluster service-account files; no cluster scrape/RBAC/network-policy behavior is verified. Queue dashboards use RabbitMQ per-object metrics filtered to exports (excluding DLQ/test queues), and publisher gauges are role-filtered.
- `tools/generate_openapi.py --check` passes; checked-in typed OpenAPI at docs/api/openapi.json. Local Markdown links checked and resolve. Root/backend/tools Ruff checks pass.
- No Kubernetes deployment, repeated scaling trials, report, presentation, or AWS experiment yet. Do not present expected outcomes as measurements.

## Runtime and handoff details

- When Compose is running, the local app is at http://127.0.0.1:8080 and API docs at http://127.0.0.1:8000/docs. Currently no Docker containers are running. The seeded disposable account is demo with default LAB_PASSWORD from tools/README.md. Browser test accounts are separate.
- `.env` contains the generated local JWT secret and is ignored by Git. Do not overwrite it casually. Compose lab-only DB/broker account is lab/lab, loopback-bound. No cloud credentials were requested or stored.
- Docker project is `timesheet-lab`; its containers are stopped during guided VM integration to conserve host memory. Raw runtime artifacts are ignored by Git and retained in the project directory. Named volumes are retained.
- Tools/local environments were initially built in the chat workspace staging area because of the project-root sandbox boundary, then synchronized into the requested repository. Staging `.venv` and node_modules are intentionally NOT copied; use uv sync/npm ci in the actual checkout for host-side development. Docker execution does not depend on those host environments.
- Important remaining prototype limits: no immediate JWT revocation; memory-only browser session; bounded inputs/no job-entry pagination; one producer may limit offered load; metrics storage ephemeral; permanent task failures have no user retry action yet; local-path storage and single DB/broker/control plane are not HA. See contracts/evaluation for exact semantics.

## Guided VirtualBox integration preflight - 2026-11-30

The user requests a step-by-step guided workflow: they perform setup actions, the assistant occasionally confirms UI state with computer use and requests guest command output as needed. Do not autonomously start/reconfigure VMs or proceed through multiple setup steps. Give one next action and wait for the user's report.

Read-only preflight confirmed VirtualBox 7.2.16, exactly one registered VM (CSCI4335-VM01), and none running. Visual inspection confirms powered-off state, 4096 MiB RAM, NAT, and two attached disks (20 GiB + 5 GiB); two disks do not mean two VMs. VBoxManage reports Intel i7-8650U, 4 physical cores/8 logical processors, hardware virtualization and nested paging supported. Nested hardware virtualization is not reported; K3s containers do not require a nested hypervisor.

Ubuntu installer found at C:/Users/fabri/Software/Disk Images/Linux/ubuntu-26.04.1-desktop-amd64.iso (about 6.04 GiB). SHA-256 601e30fbf5d97759367c632e2c33630665039b7e2158fd068403da3ccf1bda1f matches Ubuntu's published SHA256SUMS. Existing guest's installed OS release remains unverified.

Host has 15.88 GiB usable RAM, about 1.9-2.1 GiB currently available, and about 94.8 GiB free disk space. All six Docker development containers are still running. Immediate next user action: quit Docker Desktop completely to release its resource allocation, then recheck available RAM before booting a VM. Do not delete images/volumes or alter the classroom VM. No VM configuration was changed during this preflight.

## Guest inspection and clipboard attempt - 2026-11-30

After quitting Docker Desktop, host available RAM increased to 7.67 GiB; a smaller vmmemWSL process remained (~767 MiB). User booted the existing VM and logged in. Visual guest checks show containerd.service and k3s.service running, existing CNI/flannel interfaces, and about 8.8 GiB free on the 20 GiB root disk. Existing Kubernetes workloads/resources have not yet been inventoried.

Guest /etc/os-release reports PRETTY_NAME Ubuntu 26.04.1 LTS and resolute, but VERSION_ID visibly remains 25.04; verify this inconsistency before any OS upgrade or repository changes. Apt package candidates came from resolute. VBoxControl was initially unavailable and no VBoxClient process was found; session type was Wayland. User installed virtualbox-guest-utils and virtualbox-guest-x11 7.2.6-dfsg-4 via apt and logged out/in; installation completed, but shared clipboard still did not work.

User explicitly chose to stop clipboard troubleshooting and proceed with visual computer-use checks. Do not resume that detour unless requested. User runs guest commands manually; assistant reads visible output. Next: read-only node/version, all-namespace pod and resource inventory, then choose an isolated project deployment plan that preserves classroom workloads. No Kubernetes resources have been changed yet.

## Existing K3s inventory - 2026-11-30

Visual guest inventory confirmed node cloud-vm Ready/control-plane, K3s v1.37.2+k3s1 (f6973cb8), Go go1.26.10, internal NAT address 10.0.2.15. Current all-namespace pods are K3s system components; helm installer jobs are Completed and active system pods are ready. This is not a full audit of non-Kubernetes applications or inactive lab manifests.

No Kubernetes PVCs are present. Listed services: default/kubernetes (443), kube-system/kube-dns, metrics-server, and Traefik LoadBalancer at 10.0.2.15 with 80:31112/TCP and 443:31496/TCP. Guest free -h showed about 3.3 GiB total, 1.7 GiB used, 1.5 GiB available, no swap. Previously observed root disk has about 8.8 GiB available.

KEDA 2.21's published tested range is Kubernetes 1.34-1.36 (https://keda.sh/docs/2.21/operate/cluster/). This existing 1.37 cluster is outside that tested range; do not describe it as vendor-tested compatibility. Version 2.22 documentation is currently unreleased. Preserve the installed K3s; core fixed-worker/recovery deployment can proceed independently, but automatic-scaling installation requires deliberate compatibility validation or a separately chosen matching cluster. No downgrade or cluster reinstall is authorized by this inventory.

Next guided action: user normally shuts down Ubuntu, then take an offline pre-project snapshot before private-network/CPU configuration changes. Snapshot has not been taken yet. No Kubernetes resources have been changed. VirtualBox display scale was set to 150% to make terminal output legible; clipboard troubleshooting remains abandoned.

## Pre-project snapshot verified - 2026-11-30

User normally shut down the VM and created snapshot **Before Final Cloud Project** (actual name differs from the suggested Before-Cloud-Project). Computer-use inspection verified it under Lab4-Before-Change, with Current State below it and VM Powered Off. Do not restore/delete either snapshot as part of ordinary setup.

Read-only host inventory found existing VirtualBox Host-Only Ethernet Adapter at 192.168.56.1/24, link Up. Its VirtualBox DHCP server is enabled at 192.168.56.100 with pool 192.168.56.101-254. The host adapter's own DHCP flag is Disabled because its .1 address is static; this does not mean the VirtualBox DHCP server is disabled.

Next user-guided step: leave Adapter 1 as NAT; enable Adapter 2 as Host-only Adapter attached to VirtualBox Host-Only Ethernet Adapter, Cable Connected. This attachment has NOT yet been confirmed. Keep VM powered off until settings are verified. Stable guest/private node addresses and K3s interface selection will be configured later.

## Private interface configured and reachable - 2026-11-30

User enabled Adapter 2 as Host-only Adapter on VirtualBox Host-Only Ethernet Adapter, with cable connected; Adapter 1 remains NAT. Saved configuration and UI were verified. Manager briefly reported Aborted with no established cause (last log ended PoweredOff); a user startup attempt then succeeded normally. No rollback or reinstall occurred.

Guest interface mapping: enp0s3 = NAT 10.0.2.15/24; enp0s8 = host-only. Initial DHCP address was 192.168.56.101, reachable from Windows. Its NetworkManager profile is **Wired connection 1** (not Wired connection 2). User persistently modified this profile to manual IPv4 192.168.56.10/24, empty gateway/DNS, ipv4.never-default yes, and activated it. Visual inspection verified .10 and the NAT default route via 10.0.2.2/enp0s3; Windows ping to .10 succeeded (0-1 ms).

K3s node/advertise/Flannel interface selection has NOT yet been changed; do not assume Kubernetes is already using the private underlay. Current node registration previously showed NAT .15. Before joining another VM, explicitly inspect and configure that boundary while preserving existing config/secrets.

TCP 22 on the initial DHCP address was not accepting connections during a host check; SSH installation/service/firewall state is not established. Next guided step is read-only `systemctl status ssh --no-pager` inside Ubuntu, then prepare private SSH/SCP for repository/image transfer as needed. Continue user-operated guest commands with visual verification.

## Private SSH connection established - 2026-11-30

User installed openssh-server 1:10.2p1-2ubuntu3.8 from Ubuntu resolute-updates after ssh.service was initially absent. Installation output completed; host TCP check to 192.168.56.10:22 succeeded. Ubuntu created ssh.socket/service/key-generation units.

VM ED25519 public host-key fingerprint was read visually from `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` and independently matched over the private link: SHA256:4yQDU5h3Qn41+yVPKP4ScBRiQER82WxmXHyTZL8/KaA. Native Windows ssh-keyscan hit an unsupported sntrup key-exchange path; Git's installed ssh-keyscan succeeded. Native Windows ssh.exe itself successfully negotiated curve25519-sha256 and presented the matching key in an authentication-disabled diagnostic; no scanner workaround is needed in the ordinary login command.

User manually connected from Windows PowerShell with `ssh ffaustin@192.168.56.10` and reports successful login. Commands pasted into that SSH session execute inside Ubuntu; host clipboard now supports sharing text output. Authentication remains user-operated; no user password or private SSH key was collected. Continue step-by-step guidance, with visual checks when useful.

Next: inspect current node address and /etc/rancher/k3s configuration-file inventory without revealing kubeconfig contents/tokens; then deliberately pin node/advertise/Flannel networking to .10/enp0s8. This pinning has NOT been done. Repository/image transfer and any project Kubernetes deployment remain pending.

## K3s private-address checkpoint passed - 2026-11-30

User created /etc/rancher/k3s/config.yaml with node-ip/advertise-address 192.168.56.10, flannel-iface enp0s8 and tls-san .10, then restarted k3s. Initial node read still showed NAT .15; later checks confirmed k3s active/running, cloud-vm Ready with InternalIP 192.168.56.10, and all active system pods healthy (Helm install jobs Completed). Service activation reported 2026-12-01 04:18:42 UTC (2026-11-30 evening America/Chicago). No override removal or cluster object deletion was needed. Exact reason for the initial stale read was not established.

The verified settings are now versioned in infra/k3s/server.yaml, explained in infra/k3s/README.md. Node address update and healthy pods are observed evidence; cross-node VXLAN, remote authenticated Kubernetes API and application networking still need validation. Current hardware remains 1 vCPU/4096 MiB; next guided resource step is raising only vCPUs to 2 while powered off. No project application resources or second VM exist yet.

## Image export and saved CPU allocation - 2026-11-30

User increased the existing VM to 2 vCPUs and retained 4096 MiB RAM; read-only VBoxManage confirms these settings and the stopped state (reported Aborted). Guest CPU capacity/startup after the change is not verified yet. Do not assume the shutdown cause has been diagnosed.

With the VM stopped, user started Docker Desktop. Engine 27.4.0 is reachable and docker ps lists no running containers. Existing linux/amd64 images timesheet-lab/backend:0.1.0 and timesheet-lab/frontend:0.1.0 were exported without rebuilding to artifacts/timesheet-images.tar (126827520 bytes). Archive manifest contains both expected tags. SHA-256: 19ff3540748158a8a80c8624197646699e9267b6d643b633b3ba68ed2f289cf8. Image IDs and archive metadata are in ignored artifacts/timesheet-images.metadata.json. This is a host export, not a successful K3s import or deployment.

Next user action: quit Docker Desktop completely, then start the existing VM and reconnect via SSH. Verify 2 CPUs, node Ready/private address and system pods before source/archive transfer. Do not boot a second VM or deploy workloads as part of this checkpoint.

## Post-CPU-change guest verification - 2026-11-30

After Docker Desktop exited, Windows had 8.99 GiB available out of 15.88 GiB; Docker Desktop/backend processes were absent and a smaller vmmemWSL remained around 629 MiB. User booted the existing VM and reconnected over private SSH.

User-supplied guest output confirms nproc = 2 and Kubernetes node capacity = 2 CPUs. Node cloud-vm is Ready with InternalIP 192.168.56.10, K3s v1.37.2+k3s1. All active kube-system pods are ready/Running; existing Helm installer jobs are Completed. Restart counts increased after this reboot; no failed pod is shown. Guest memory: 3.3 GiB total, 1.6 GiB used, 1.7 GiB available, no swap. Low completely free memory (151 MiB) alone is not memory pressure because cache is reclaimable.

The next guided operation is Windows-to-guest SCP of a git archive of tracked source plus artifacts/timesheet-images.tar. Source packaging excludes local .env, Git history, raw evidence and host dependencies. Windows remains the authoritative Git checkout. Transfer/import/application deployment are not verified yet. Preserve existing guest files and perform extraction into a dedicated project directory after inspecting the transfer.

## Transfer/import passed; node stability under investigation - 2026-11-30

User copied timesheet-source.tar, timesheet-images.tar and timesheet-SHA256SUMS over private SCP. Both checksums verified OK. Root disk: 20G total, 10G used, 8.6G available. Source extracted into ~/timesheet-lab with --keep-old-files; images imported using sudo k3s ctr images import. Both printed digests match the Windows image export (backend ba2519339a0b23d3863229eddf14d1aa1f5054676c1e54f11ef2359fe1f1647f; frontend 776917e81aae0a03a70021076b8dbb643e11bf9fd3bd61e57186b11f8e39a8f1). Import took 133.2 seconds. No application deployment has been performed.

Guest output confirms local-path default StorageClass: rancher.io/local-path, Delete reclaim policy, WaitForFirstConsumer binding, expansion disabled. Node is schedulable with no taints, capacity/allocatable 2 CPUs and 3480360Ki memory; existing system pod requests 200m CPU/140Mi RAM. No memory/disk/PID pressure reported. These requests are scheduler accounting, not actual whole-VM consumption. Local-path storage remains tied to this VM/disk.

Despite a Ready snapshot, node events show repeated recent Ready/NotReady transitions. K3s journal at 05:36, 05:39, 05:41 and 05:44 UTC repeatedly reports container runtime is down, same-node remotedialer TCP timeouts, and missed controller heartbeats. Metrics API endpoint/503 errors follow. systemctl reports active since 05:25:21 UTC and NRestarts=0; this does not prove containerd crashed. Guest uptime 19 minutes, load averages 1.01/1.55/1.24.

Read-only host VBox log confirms NEM/Windows Hyper-V backend, reduced-performance warning, and timer catch-up failures with lag about 252, 66, 112, 104 and 126 seconds. Saved CPU execution cap is 100%, 2 vCPUs/4096 MiB, effective paravirtualization provider KVM. Host sample: 5948 MiB available, PagesInputPerSec=0, CPU 16%. These are instantaneous samples, not proof of the conditions during each outage. VM timing/scheduling is a strong lead, not a proven Hyper-V root cause. Do not disable Hyper-V/Windows security features or reinstall K3s from this evidence alone. Oracle documents potential Hyper-V coexistence performance issues: https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/Troubleshooting.html .

Next guided diagnostics: short vmstat sample, K3s containerd log tail (/var/lib/rancher/k3s/agent/containerd/containerd.log per https://docs.k3s.io/faq), and kernel clock/watchdog/hang/OOM/suspend messages. Project namespace/secrets/workloads, second VM and monitoring remain pending. Windows documentation now advances beyond the transferred f233113 source; synchronize later without overwriting guest secrets or prior lab files.

## Guest-wide soft lockups confirmed - 2026-11-30

User-provided vmstat sample shows roughly 84-100% busy CPUs in interval rows, often 54-70% system CPU, with 5-24 runnable tasks on 2 vCPUs. The first vmstat row is an average since boot, not an interval sample. Swap si/so are zero (swap is disabled); IO wait is generally 0-3%. This shows guest scheduling/CPU pressure during the sample, but cannot by itself identify its source.

Kernel output reports CPU#0 soft lockups at 05:26, 05:28, 05:33, 05:36, 05:44, 05:49 and 05:51 UTC; examples are 25, 38, 219, 60, 117, 252 and 48 seconds. Clocksource long-readout intervals and RCU starvation warnings also appear. systemd-resolved/logind/udevd/journald/oomd/snapd have watchdog failures around 05:49:51 UTC. An oomd watchdog failure is not evidence that an out-of-memory kill occurred. This extends beyond Kubernetes and rules out treating metrics-server errors as the sole issue. Source on soft lockup detection: https://docs.kernel.org/admin-guide/lockup-watchdogs.html .

Containerd tail primarily shows startup and image-import events, plus canceled metrics collection/inactive-stream errors around 05:49. No fatal containerd crash/restart is established by this tail. Imported image names are correctly docker.io/timesheet-lab/backend:0.1.0 and frontend:0.1.0.

Proposed next controlled test is temporary CPU reversal from 2 to 1 after user-operated shutdown, keeping RAM, disks, private networking and K3s configuration unchanged. Two-vCPU setup was the most recent configuration change before this boot; that timing is a testable hypothesis, not proof. Do not claim the earlier one-vCPU environment had a long verified stability baseline. If the test resolves instability, choose a deliberate path back to the required deployment capacity rather than silently using an under-capacity node. No host Hyper-V/security setting has been modified. No application resources have been deployed. The user remains in charge of VM lifecycle/configuration through the step-by-step workflow.


## AWS Agent Toolkit setup - 2026-12-01

User requested the official setup at https://raw.githubusercontent.com/aws/agent-toolkit-for-aws/refs/heads/main/setup-instructions/setup.md for the new AWS experience, selected Region us-east-2. User chose profile timesheet-lab and guidance High. AWS project display name is Future Unicorn; it is distinct from the local profile name. Do not ask for AWS passwords, access keys or tokens. User completed the browser login and project selection; aws login exited 0 and STS get-caller-identity succeeded under this profile. No credentials, numerical AWS project ID or principal ARN are committed here.

PowerShell and uv were already present. AWS CLI 2.43.0 was installed per-user using the official signed PowerShell installer, with MSI signature verification enabled. New executable: C:/Users/fabri/AppData/Local/Programs/Amazon/AWSCLIV2/aws.exe. Existing Program Files AWS CLI 2.26.1/default profile were preserved. Current Codex process PATH still resolves the older executable; use the explicit new path for toolkit/login commands. PATH has not been reordered or the old CLI uninstalled. Future automatic updater hooks need the correct new CLI/profile available before being trusted/enabled.

The official configure agent-toolkit --yes --region us-east-1 --profile timesheet-lab completed successfully from this repository. It detected Codex and Claude Code, installed 27 default AWS skills into ~/.agents/skills and ~/.claude/skills, and added aws-mcp to ~/.codex/config.toml and ~/.claude.json. Both new server entries retain their generated command/args and now have AWS_MCP_PROXY_PROFILES=timesheet-lab; other entries are preserved. Timestamped configuration backups are beside each original, outside Git. The toolkit uses us-east-1 independently of the selected application Region us-east-2. No application resource placement in us-east-1 is approved by that service requirement.

Verification: list-available-skills returned a valid catalog with 135 skills. First attempt hit Windows charmap encoding of U+2192; retry with PYTHONIOENCODING=utf-8, PYTHONUTF8=1 and UTF-8 console output succeeded. Local catalog/installer/rules staging is in the chat workspace aws-toolkit-setup/, not in the repository. These are setup evidence, not project performance results.

Official new-experience rules are appended under stable markers in AGENTS.md and CLAUDE.md, preserving project instructions and recording selected Region/profile/High guidance. Installer also created session-start updater hooks. Codex installer explicitly says its updater hook is inactive until manually trusted via /hooks; do not enable it automatically. This thread does not yet expose the newly configured AWS MCP tools; a fresh agent session is the next step, and live MCP tool invocation is not yet claimed verified. To add another AWS project later, authenticate a separate profile and add it to the space-separated AWS_MCP_PROXY_PROFILES list rather than replacing this profile.

No EC2, EBS, VPC, registry, paid service, IAM role/policy, budget or spend-limit resource was created by this setup. AWS plan/credits/spend limit, service eligibility and a concrete deployment estimate still need inspection/agreement. Instructor acceptance of EC2 as the final primary environment is not established. Preserve the existing VirtualBox snapshot/disks and transferred source/images; do not undo them merely because an AWS path is being prepared.

## AWS MCP connection verification - 2026-12-01

Read AGENTS.md, PROJECT_SPEC.md, full PROGRESS.md, ARCHITECTURE.md, deployment/evaluation documentation and affected manifests before edits. Working tree was clean at start, main at 503a9b5. Official AWS tools became available during discovery. MCP search_documentation(topic=agent_skills)/retrieve_skill loaded compute, billing and estimating guidance; MCP run_script successfully executed STS GetCallerIdentity, Free Tier, Budgets, regional EC2 and Service Quotas reads, with success entries in api_calls. This verifies live MCP access beyond the previous CLI/catalog checkpoint. No identity ARN, numerical project ID, credential or token is committed.

## AWS plan and spending-limit inspection - 2026-12-01

GetAccountPlanState returned FREE/ACTIVE, USD 100.00 remaining credits and expiration 2027-06-01T06:05:53.607Z. GetFreeTierUsage returned an empty list; this is not a full bill or proof of zero accrued charges. DescribeBudgets succeeded with no budgets returned. AWS documents AWS Settings project spend limits as a Paid-plan feature; no custom monthly stopping limit is evidenced for this Free-plan project. Credits, alerts and a spend limit are distinct. AWS Settings Billing UI was not inspected. No plan upgrade, budget/limit, notification, Cost Explorer enrollment or billing change was made. Confirm Region in AWS Settings > View all projects > Overview > Additional Info > Region and review AWS Settings > Billing before launch; local profile already selects us-east-2.

Selected-Region inventory: no instances, volumes, allocated Elastic IPs, NAT gateways or interface endpoints returned; one existing default VPC 172.31.0.0/16 is preserved. Standard On-Demand quota is 16 vCPUs. DescribeInstanceTypes marked m7i-flex.large (2 vCPU/8 GiB) and c7i-flex.large (2 vCPU/4 GiB) FreeTierEligible=true; t3.medium/large and m7i.large/xlarge returned false. Flex offerings were returned in all three us-east-2 AZ names. Canonical Ubuntu 24.04 amd64 AMI ami-0b01ed713590ef077 was available and Free-tier eligible. Catalog/quotas/read access do not verify RunInstances permission or actual capacity. This is not an all-service or all-Region spending audit.

## K3s-on-EC2 plan and pricing blocker - 2026-12-01

User explicitly selected BEFORE_DISCOUNTS public On-Demand pricing and the proposed two m7i-flex.large nodes, encrypted 40+20 GiB gp3, two public IPv4s, IP-restricted SSH/tunnels, no NAT/load balancer/managed data services, and 40 running hours per node over seven days. This selects estimate assumptions only; provisioning/spending remain unauthorized. Plan at docs/AWS_DEPLOYMENT_PLAN.md covers role isolation, private security-group paths, EBS/local-path failure limits, image reuse, K3s v1.36.6+k3s1 + KEDA 2.21.1, measurement limitations and cleanup. K3s/KEDA primary docs were checked. Flex's 40% CPU baseline and burst constraints can affect CPU comparisons; fixed-performance alternatives require a separate eligibility/plan/cost decision. No classroom VM change or infrastructure deployment occurred.

Official retrieved helper scripts are under ignored artifacts/aws-planning/estimator/. Price List enumeration completed: AmazonEC2 108413, AmazonVPC 60, AWSDataTransfer 545, awskms 9 billing tuples. Selected seven lines are preserved in docs/aws/cost-estimate-request.json. Derived compute/address usage is 80 hours each; 60 GiB storage for 168 hours is 13.808219178082192 GB-month using the 730-hour convention. Assumed internet egress is 1/5/20 GiB and standard KMS requests 10/100/1000; these are not measured traffic. Extra gp3 IOPS/throughput are zero. Validation command `python artifacts/aws-planning/estimator/scripts/validate_usage.py < docs/aws/cost-estimate-request.json` (via cmd input redirection on Windows) passed: OK, 7 lines checked.

Environment: Windows Python 3.13; official scripts ran with boto3 1.44.16 and CRT support via uv's ignored project cache. Initial restricted cache/DNS failures were resolved with a workspace cache and approved network execution. Local SDK execution was required by the retrieved helper workflow; AWS inventory used MCP. With AWS_PROFILE=timesheet-lab and AWS_DEFAULT_REGION=us-east-2, official render_report.py exited 1: DataUnavailableException, "Data is not available. Please try to adjust the time period. If just enabled Cost Explorer, data might not be ingested yet". Exact sanitized error is docs/aws/pricing-error.json. No dollar estimate or priced output was produced. Cause/recovery time beyond this service response is unverified; the skill prohibits a fabricated or hand-calculated fallback. Retry later or enter selected assumptions in AWS Pricing Calculator; do not infer this Free-plan project can run the lab continuously within credits.

Documentation navigation and the stale DEPLOYMENT.md image-transfer checkpoint are synchronized. PROJECT_SPEC.md and application code/manifests are unchanged. Handoff checks: official usage validator passes all 7 lines; 29 relative documentation links resolve; preserved JSON matches validated input and the pricing failure; git diff --check passes. No application tests were rerun for these documentation/JSON-only changes. Commit boundary: one local commit, `docs: verify AWS MCP and prepare EC2 plan with pricing blocker`, containing the plan, sanitized inputs/error, navigation and this handoff. Raw helper scripts/catalog/cache remain ignored. No unrelated/uncommitted source changes were present before this work; confirm final git status after commit. The next priority is completing pricing, then scope/cost/teardown agreement and instructor acceptance, then reviewable infrastructure/placement definitions before any deployment.

## EC2 deployment authorized and prepared - 2026-12-01

User requested moving forward carefully and explicitly authorized **up to USD 20 of AWS credits**, staying on the Free plan without Paid upgrade. Selected scope remains two m7i-flex.large nodes, 40 running hours per node, encrypted 40+20 GiB gp3 retained for seven days, two public IPv4s, one AZ in us-east-2 and restricted SSH/tunnels. This supersedes the preceding planning-only authorization boundary. Instructor acceptance remains unestablished; EC2 is an optional lab until that is resolved, not automatically the approved primary evaluation target. The user separately approved temporary cfn-lint 1.61.0 and cfn-guard 3.2.1 downloads into ignored artifacts; no system-wide tools/PATH changes.

Pre-launch recheck: MCP GetAccountPlanState remains FREE/ACTIVE with USD 100 credits, no active CloudFormation stacks or EC2 instances returned. Re-running official render_report.py still returned DataUnavailableException; no estimate is claimed. CloudTrail trail inventory returned none; event history/MCP operation logs do not provide durable trail retention, and no audit infrastructure was created. Canonical AMI/root device/free eligibility rechecked.

Prepared infra/aws/lab.yaml and project Guard rules, EC2 fixed-one/fixed-two/autoscale placement/monitoring/metadata-egress overlays, and pinned KEDA placement values. Shared scaler resources moved to infra/k8s/scaling with existing autoscale/two-vm paths preserved. The template restricts SSH to operator /32 and cluster ports to its two nodes, requires encrypted roots/IMDSv2, creates no instance IAM role or unpriced managed data service, and sets a two-hour per-boot guest shutdown timer with EC2 stop behavior. Retain policies prevent stack deletion/replacement from silently losing instances; explicit EC2 termination deletes their roots after evidence export. Neither the timer nor USD 20 allowance is a hard billing cutoff.

Checks so far: cfn-lint 1.61.0 reports no findings; Guard 3.2.1 SHA-256 matched the official release, all five project rules pass; AWS ValidateTemplate succeeded. Three EC2 overlays render after correcting a Kustomize load-boundary error. An ignored dedicated ED25519 key was generated and its ACL restricted; operator IP captured privately. No credentials/private key are in Git. Next: full rendered invariant/regression checks, CloudFormation change-set validation, then execute within the explicit user authorization if checks pass. No resources have been provisioned at this point.

## EC2 infrastructure created - 2026-12-01

Existing/EC2 manifest render and architecture checks pass via tools/verify_ec2_manifests.py, including no autoscaler in fixed overlays, equal worker limits/images, stateful/migration/monitoring placement, metadata egress policy, and unchanged shared scaler semantics. Ruff passes. Official image archive SHA-256 still matches 19ff3540748158a8a80c8624197646699e9267b6d643b633b3ba68ed2f289cf8. Local Git Bash syntax checking hit a Windows sandbox namespace restriction; remote Ubuntu bash syntax checking is used instead.

CloudFormation stack timesheet-lab-ec2-20261201: CREATE change set had only 15 Add actions, no modifications to existing resources. DescribeEvents returned no validation errors. Executed under the user's explicit deployment/USD 20 credit authorization; stack reached CREATE_COMPLETE. Infrastructure instance i-0816a6bf79eb85242 and compute instance i-0c50f15363d05f7c2 are running in us-east-2a, private addresses 10.80.1.235 and 10.80.1.43. EC2 status checks initially showed initializing. Actual creation evidence is distinct from K3s/application readiness.

SSH ED25519 host keys were obtained from authenticated EC2 console output and pinned to a dedicated ignored known-hosts file. Fingerprints: infrastructure SHA256:LOhMoPOMIpjgVMJhc0ZXeAqPM7oH4w1QZ9yvu7hL/K0; compute SHA256:0fVzz88iV6ggGyx6sO2MLxEF/xOndJ2fUT0gn7s9u9U. Strict host-key SSH succeeded; cloud-init reports done on both. Private key, public endpoint inventory and resource manifest remain under artifacts/aws-planning, never committed. Checksum-verified K3s v1.36.6+k3s1 is installed on both; both nodes are Ready at their private IPs with correct role labels. Ubuntu reports 24.04.5 LTS, kernel 7.0.0-1018-aws and containerd 2.3.7-k3s1.36. Active system pods are Running with zero restarts in this snapshot. Agent registration took a few seconds after service startup; an immediate node wait returned NotFound before registration, then the node became Ready. The join token was transferred privately and the local temporary copy deleted.

Both shutdown timers are enabled and scheduled for 2026-12-01 09:15:39 UTC (03:15:39 America/Chicago), two hours after boot. They are configured, not yet behaviorally proven to stop EC2. No application deployment or performance trial is yet claimed. Checkpoint validation: cfn-lint zero findings, all five Guard rules pass, eight existing/EC2 builds and placement assertions pass, Ruff passes, 34 documentation links resolve, source/image checksums verified, git diff --check passes. The locked backend dev environment was restored for tools; it is ignored. Next: commit the reviewed infrastructure boundary, transfer that tracked source plus images, then deploy/verify application and observability before handoff. Record final running/stopped disposition and remaining credits.

## EC2 application and live verification complete; lab stopped - 2026-12-01

Infrastructure commit **c6cee0a** contains the reviewed CloudFormation/bootstrap/placement boundary. Its tracked source archive SHA-256 is 5ba228006427abd5ff73feb99dbda1e5efeb5a33099741e436fcc3a418d4c526. Source and the previously verified application images were transferred to infrastructure; both image digests match the earlier export. Native large SCP transfers reset before completion. Short retryable 4 MiB chunks reassembled to the original archive checksum; compute then retrieved the same image bytes over a temporary private cluster service. That service/namespace was removed. No public application port or security-group ingress was opened. A temporary transfer policy needed private pod-network sources as well as node sources; no claim is made about the precise packet source without a capture.

Both nodes ran checksum-verified K3s 1.36.6, correctly labelled at private IPs, with local-path PostgreSQL/RabbitMQ PVCs bound to infrastructure. Helm **v3.22.1** checksum and KEDA chart **2.21.1** digest 76b45621e48e18c9872cdc0c46295e4cbac1236fd379d06bca38ef91d8fb883e were verified; all KEDA components are infrastructure-pinned. Independent app credentials were generated in memory and created through Secret stdin, never printed or committed. The deploy helper preserved existing values. PostgreSQL/RabbitMQ, migration job, API/publisher/worker, frontend and monitoring rolled out. Migration retried once during initial DB startup; the operator gate waited for completion before traffic. The KEDA operator had one initial restart; its deployments and external-metrics API became healthy. Neither initial transient is presented as an uninterrupted startup.

Live isolated tests: integration-check Job ran the repository's locked dev environment against **PostgreSQL 17.7 / RabbitMQ 4.2.1**, using timesheet_test and exports.test. Final command loads /app/pyproject.toml and a /tmp pytest cache: **8 passed**, three existing Starlette/httpx and Pika deprecation warnings. The first run also passed but had marker/cache warnings; its log is preserved separately. No SQLite concurrency claim is involved. Both API modes, ownership/all-or-nothing selection, immutable snapshots, concurrent idempotent persistence, publication failure retention and real ACK/redelivery paths are covered by these tests.

`verify_kubernetes_recovery.py` drove the real frontend/API path and separate worker container: a targeted task committed its result, crashed before ACK, restarted and received redelivery; saved current/previous logs show the intended events, and one result/checksum matched its immutable snapshot. During a controlled RabbitMQ pod outage, the API stayed ready and accepted three requests with three pending outbox intents. After broker restoration all completed with one correct artifact each. The driver restored broker/one worker. This is actual process/broker functional evidence, not a throughput comparison or spontaneous broker-restart benchmark.

The first scaling check failed: KEDA's separate namespace could not resolve the short rabbitmq hostname. Sanitized operator logs identified DNS failure. Corrected only RABBITMQ_MANAGEMENT_URL's host to **rabbitmq.timesheet-lab.svc.cluster.local**, preserving every password/signing key, and fixed the generator/deployment example. The failed attempt remains in evidence. KEDA error logs can include URL userinfo; only redacted diagnostics were exported, and no raw credential-bearing KEDA log is committed. The corrected check passed with **40 empty-job tasks**, a disclosed **2-second delay**, two actually Ready worker pods and subsequent return to one. Raw HPA/replica samples are saved. All downloaded checksums matched. Autoscaler/HPA and the delay override were removed; fixed-one rollout was verified. This is controller/concurrency validation, not CPU speedup or a repeated class experiment.

Network checks: a credential-free compute pod successfully resolved names and was denied TCP access to PostgreSQL, RabbitMQ and IMDS. K3s rejected immediately with ConnectionRefusedError; the initial timeout-only checker was corrected and rerun. Authorized worker SQL/AMQP connections succeeded, and host IMDS token-endpoint access returned HTTP 200 with its token body discarded. PostgreSQL pod replacement preserved its PVC identity and **all 84 committed results**, each rechecked against its snapshot/checksum. No node-loss/failover guarantee follows. Prometheus had seven steady-state targets Up (eight while two workers ran), and real CPU, desired/available replica and RabbitMQ queue series; KEDA external-metrics API Available=True. Raw source/resource/metrics observations were exported before stop; the Prometheus store is ephemeral.

Temporary integration/network Jobs and their additional ingress policies were deleted. The migration history Job remains Completed. Evidence archive **artifacts/aws-planning/ec2-evidence.tar.gz** was downloaded and independently matched SHA-256 **e86170ad71f2643cb898f76c3c3c1f4641b838ecdc08d2bcb6782668b4807610**; extracted files are under artifacts/aws-planning/export/ec2-evidence/. It includes the failed first scaling attempt, corrected run, worker crash logs, integration/denial logs, PVC recovery, resources and metrics. Raw evidence stays ignored; source/runbooks are committed. Source on the guest is c6cee0a plus the separately transferred operator scripts; final Windows documentation/reporting refinements are newer and should be synchronized on the next deliberate resume.

The user explicitly chose **keep both nodes stopped for the seven-day window**. StopInstances succeeded for the two recorded IDs only. DescribeInstances at **2026-12-01 07:57:29 UTC (01:57:29 America/Chicago)** confirmed both **stopped**, private addresses retained and no public IPv4 assigned. Both launched at 07:15:34 UTC. The default VPC and VirtualBox assets were untouched. GetAccountPlanState still reports FREE/ACTIVE and USD 100 remaining credits; metering can lag, so this is not zero-spend evidence. No Paid upgrade or claim of a hard USD 20 cutoff. EBS storage continues accruing usage; cleanup is due **2026-12-08**, with no scheduled deletion. The per-boot timers were configured/inspected, but this manual EC2 stop does not prove their execution behavior.

Handoff source checks: affected Python tools pass Ruff and compilation; existing/EC2 overlays render and invariants pass; cfn-lint and all five Guard rules pass again, 34 documentation-map links and additional root/runbook/tool links resolve, and git diff --check passes. Recovery/scaling tools now also report cleanup request failures rather than silently preserving a pass result; those final reporting guards were statically checked after stop, without restarting the user-paused lab. A post-deployment pricing retry still returned DataUnavailableException; no billing feature was enabled and no dollar estimate is claimed. Commit boundary after c6cee0a is `test: verify live EC2 recovery scaling and isolation`, containing application/test tooling, DNS correction, actual evidence handoff and runbook updates. No unrelated or uncommitted source changes are intended; confirm final git status after commit. Next: preserve stopped resources/credit bounds; obtain instructor acceptance if EC2 is primary; deliberately resume for calibrated repeated fixed-one/fixed-two/automatic trials and report/presentation work. Do not conflate the functional smoke runs with those pending comparisons.

## Presentation helpers and cold-start rehearsal - 2026-12-01

User needs a live 10Ã¢â‚¬â€œ15 minute presentation starting between 10:50 a.m. and 12:05 p.m. Central today, from this laptop, and wants repeatable rehearsals before sleeping. The existing authorized lab was restarted around 02:09 Central; original authenticated host keys were rebound to refreshed public IPs without disabling host checking. No new infrastructure, Paid upgrade, image build, application deployment or secret replacement. Cold-start preflight passed: two Ready nodes, healthy deployments/stateful services, Bound PVCs, KEDA external metrics API, fixed-one/no override, zero pending tasks/outbox; all 84 earlier results persisted. Both hosts reported NTP synchronized. Current boot timers expire about 04:09 Central. User explicitly reaffirmed **stop both nodes after these checks**, rather than leave them running for personal rehearsal.

Added laptop `tools/demo.ps1` and Linux `demo_control.py`/`kubernetes_demo_support.py`: private SSH configuration/sync, readiness and shutdown checks, persistent browser tunnels, data-preserving reset, operator mutation lock, unique per-run evidence, independent helper forwarding ports, visible scenario stages, private Grafana clipboard access and SHA-256-verified evidence export. Recovery and all scaling modes now wait for broker/fixed-one readiness during cleanup. Fixed-one/fixed-two compare the same forty empty-job tasks with an explicitly disclosed two-second delay; task completion timestamps/throughput and sampled queues are recorded, without claiming CPU-bound throughput. Missing telemetry is not converted to zero. The application backend, immutable snapshot/outbox/ACK/user isolation contracts and PROJECT_SPEC.md are unchanged.

Initial live checks of these changes passed: Configure/Sync/Status/Serve; actual Chromium/Edge Playwright workflow (signup, three jobs, eight-hour entry, selected separate/empty/consolidated results, CSV download, desktop/mobile screenshots); HTTP 200 for frontend/API readiness/Grafana/Prometheus; authenticated Grafana dashboard found and eight targets up while two workers were ready. A competing Reset was rejected by the lock during recovery, without mutation. First recovery passed real crash/redelivery and broker outage/three-intent recovery; first fixed-one and fixed-two completed in 88.749168s and 44.880418s, and first automatic run completed the work in 53.422598s and returned 1->2->1. All reported successful baseline restoration. Repeated trials are still running at this checkpoint; final results/state are recorded below when complete.

Added docs/LIVE_DEMO.md with exact startup/venue SSH allowlist/browser/manual UI/helper/cleanup commands, presentation narration, troubleshooting, evidence fallback and trusted alternate-computer prerequisites. Recommend 10:30 Central startup, verify both actual two-hour boot deadlines cover the talk, and stop afterward. Source checks: Ruff for tools, Python compilation, PowerShell parser, 52 local documentation links and git diff --check pass. Clipboard mutation was intentionally not exercised; Grafana credential retrieval/authentication was checked privately without exposing the password. Commit boundary: `feat: add repeatable laptop demo controls and presentation guide`. Next: finish three runs per scenario/mode, verify interruption/reset, export evidence, summarize actual comparisons and confirm both nodes stopped, then a separate evidence/handoff commit.

## Repeated presentation rehearsals completed; nodes stopped - 2026-12-01

Completed **12 passing sequential real-service rehearsals**, three each recovery/fixed-one/fixed-two/automatic, from 08:21:37Ã¢â‚¬â€œ08:36:49 UTC (02:21Ã¢â‚¬â€œ02:37 Central). All passing summaries report successful baseline restoration. Recovery helper wall durations 32.25/30.80/31.93s; each proves actual crash-after-commit redelivery with one result and three-intent broker/outbox recovery. Nine scaling/comparison runs downloaded and checksum-checked all 40 tasks each. Fixed-one mean completion 88.87s (88.75Ã¢â‚¬â€œ89.04), mean throughput 0.450 tasks/s; fixed-two 44.77s (44.67Ã¢â‚¬â€œ44.88), 0.894 tasks/s; automatic 53.11s (52.87Ã¢â‚¬â€œ53.42), 0.753 tasks/s. All three automatic runs observed Ready 1->2->1, total helper duration 110.60Ã¢â‚¬â€œ112.93s including scale-in/cleanup. Raw queue/unacked/outbox/replica samples were present; sampled ready maxima across each condition 39/36/39. These are **two-second synthetic-latency/header-only concurrency measurements**, not CPU-throughput, cost or resource-efficiency claims. Detailed per-run values/directories/method are in docs/LIVE_DEMO_RESULTS.md.

Additional one-off SIGTERM interruption after accepting forty tasks preserved a failed summary and successfully restored fixed-one/no delay; Reset drained the remaining tasks and passed Status. A competing Reset had already been rejected during the first recovery. This deliberate interruption is not counted as a successful scenario or hidden from the evidence. Browser checks were sequential relative to measured workloads: original UTC workflow passed; final `LAB_UI_URL=http://127.0.0.1:18080 LAB_BROWSER_TIMEZONE=America/Chicago npx playwright test --reporter=line` passed (1 test, 17.1s). Config supports that timezone with UTC default; the test saves an actual downloaded CSV as well as screenshots for offline fallback. The CSV records 09:00Ã¢â‚¬â€œ17:00 -06:00, 28,800 seconds. Frontend build passed. No application runtime code/image changed. Final Serve now treats an intentional interruption as normal closure; reconnection returned HTTP 200 for all three endpoints and termination printed `Browser forwarding closed.` with exit zero. All four Linux sources matched local hashes during the repetitions; final close handling was then synced and tested directly.

`demo.ps1 Export` passed local-versus-remote SHA-256 validation. Archive: `artifacts/demo/evidence-20261201-023829.tar.gz`, SHA-256 `818ce33e3f57208b2b9a5caba83be06b981b8949ca0f2b3dc2083ff1e632b7fd`. Twelve summaries/samples extracted under ignored `artifacts/demo/export/`; synthesized raw summary at `artifacts/demo/rehearsal-summary.json`; screenshots/sample CSV under `artifacts/browser/`. Offline presentation ZIP `artifacts/demo/presentation-backup-20261201.zip` includes guide/results/summaries/screenshots/CSV, no private key. Raw artifacts and one-off check scripts remain ignored. Final pre-stop Status passed all checks: **502 retained results, zero unfinished tasks/outbox, fixed-one**, both active boot timers still had approximately ninety minutes remaining. Original 84 results and all rehearsal data were preserved.

Per the user's explicit stop-after-checks answer, owned browser forwards were closed and MCP StopInstances requested for only `i-0816a6bf79eb85242` and `i-0c50f15363d05f7c2`. MCP DescribeInstances at **2026-12-01T08:41:29Z** confirms **both stopped**, no public IPv4s, private IPs/volumes preserved. GetAccountPlanState remains FREE/ACTIVE, reporting USD 100 remaining credits; this is lagging billing data, not proof of zero consumption. No Paid upgrade/new infrastructure/network opening. EBS still accrues usage until cleanup, planned December 8; agreed $20-credit allowance/40h per node remain in force. Final API evidence is ignored `artifacts/demo/final-aws-state.json`. Fresh addresses must be configured after every next start.

Handoff checks: Python Ruff and compilation, PowerShell parser, frontend TypeScript/Vite build, actual Edge workflows and live helper checks passed; documentation links and final diff are checked before commit. Clipboard mutation remains untested intentionally; private Grafana login/dashboard retrieval passed. Local commit boundaries: **82146dd** added helpers/guide and initial verified checkpoint; next commit `test: record repeated EC2 demo rehearsals and offline fallback` contains final evidence summary, timezone/offline browser test support and normal tunnel closure. No public push or unrelated changes. Confirm clean git status after commit. Known limits: official pricing still blocked by DataUnavailableException; instructor acceptance of EC2 as primary target unconfirmed; CPU/resource-efficiency evaluation/report/slides remain unfinished, and single-node stateful services do not provide node-loss HA.

Next priorities: (1) follow docs/LIVE_DEMO.md to start the existing nodes around **10:30 Central**, Configure fresh IPs, test venue /32/outbound SSH and verify both shutdown deadlines cover the latest talk finish; a personal rehearsal before sleep also requires starting them again, since they are now stopped by request; (2) Status/Serve and sequential personal rehearsal, using recorded comparisons plus live Recovery/Scaling to fit 10Ã¢â‚¬â€œ15 minutes; (3) Export and stop after the talk; (4) finish instructor/environment acceptance and report/presentation artifacts, then controlled larger-workload/resource evaluation if required; (5) deliberate retention/cleanup on December 8. Do not start the nodes merely to inspect documentation.

## Complete system study guide and offline diagrams - 2026-12-01

User requested exhaustive technical but approachable explanations of the entire system, many diagrams with explanations, and future understanding drills after they explicitly finish reading. Created docs/SYSTEM_GUIDE.md: 28 chapters covering purpose/features, complete user/HTTP flow, API/ownership, relational schema, snapshot/MVCC/time semantics, outbox/publisher, AMQP/ACK/worker commit windows, containers/builds, Kubernetes/K3s control, actual node placement/storage/AWS/network paths, KEDA/HPA, metrics/evidence, repository mapping, dependencies/helpers, demos/results, walkthroughs/glossary/readiness checkpoints, and ending cloud alternatives/tradeoffs. There are 23 explained Mermaid diagrams. Claims were checked against actual code/manifests, prior evidence and primary technical documentation; PROJECT_SPEC.md, runtime code, cloud resources and existing workloads are unchanged. Source distinguishes missing client HTTP idempotency from worker deduplication, shared Secret distribution from least privilege, outbox tasks from misleading dashboard request terminology, and process durability from node/AZ HA.

Added tools/render_system_guide.mjs with pinned Mermaid 12.4.0/marked 18.4.0 dependencies confined to ignored artifacts/system-guide-renderer (npm --ignore-scripts; no app lockfile change). It uses the existing locked Playwright dependency/installed Edge to render all diagrams, save portable SVGs/chapter manifest and build standalone artifacts/system-guide/index.html with native inline SVG, chapter navigation, search via browser and expand controls. The final reader makes no external requests. Initial rendering caught a sequence-label separator and an asset-server missing-file response issue; both were fixed before delivery. Rendering/inspection checks passed all 23 diagrams, XML parsing, desktop/mobile navigation, expansion, zero browser errors/external requests and no mobile document overflow. Visual contact sheets and representative desktop/mobile/expanded views were inspected; long technical labels/readability and portable SVG text were adjusted. All graph explanations remain in the canonical Markdown.

Synchronized root/docs navigation, architecture's stale future monitoring wording and evaluation's distinction between now-repeated synthetic concurrency trials and pending representative CPU/resource evaluation. First intended commit boundary: `docs: explain the complete system with an offline diagram reader`. No application tests/cloud experiments were rerun for this documentation/renderer work; AWS was not started. Next boundary: presentation handoff with long/short demo-inclusive routes, constraints, exact measurements and speaker-note/design requirements, followed by final link/hash/timing/diff checks and clean Git status. Understanding drills remain pending the user's explicit readiness message.

## PowerPoint handoff and study-guide delivery completed - 2026-12-01

Created docs/PRESENTATION_HANDOFF.md as the user's requested input for a future presentation-creation chat, not a claim that a PPTX already exists. It records audience/argument, ranked local sources, exact implementation/evidence, prohibited overclaims, neutral palette/fonts, sharp near-square decorative card requirements, native diagrams/tables, notes/appendix instructions and validation requirements. The 28-part main plan explicitly allows splitting diagrams/ideas across slides. Computed full route **1,395s (23:15)** plus 90s questions = **24:45**; short **715s (11:55)** plus 60s questions = **12:55**. Both include user workflow, one combined Recovery execution and overlapping Scaling execution/narration (140s full / 115s short); verified 111Ã¢â‚¬â€œ113s automatic helper duration is disclosed with short-route contingency. Short-route transitions restore skipped definitions and preserve the engineering argument. Includes a copyable opening prompt for the next chat. The accepted course 10Ã¢â‚¬â€œ15 minute requirement remains unchanged in PROJECT_SPEC.md.

Final verification: all 23 source diagrams rendered successfully; exported SVGs parse as XML, the reader's source hash matches the final canonical guide, chapter anchors/navigation and expansion work, desktop/mobile layouts and all diagram contact sheets were visually inspected, and the reader produces zero browser errors/external requests and no mobile document overflow. A hundred relative links/explicit anchors passed at the initial final check; expanded final navigation is checked again before commit. Node syntax and git diff --check pass. Rendering libraries/build/inspection outputs are ignored artifacts; application dependencies/images, runtime logic, AWS resources and retained data were not changed. Standalone reader is artifacts/system-guide/index.html; reusable SVGs and diagram-manifest.json are alongside it. Local **6191ef9** contains the study guide/renderer/navigation/evaluation clarification; second boundary is `docs: prepare the technical PowerPoint creation handoff`. Confirm clean git status after that commit; no public push. Earlier official pricing/instructor-primary-environment/CPU-efficiency gaps remain as documented, with no new cloud verification claimed.

Next priorities: user absorbs the system guide, then explicitly requests understanding drills; use progressive concept/workflow/failure/network/scaling/evidence/tradeoff questions rather than vocabulary memorization, revisit weak areas over multiple rounds and assess readiness against the actual claims. Separately, a future chat can build/validate the presentation from the handoff and saved evidence without starting AWS. Actual personal rehearsal and presentation startup still follow LIVE_DEMO.md, including fresh IPs, venue SSH /32 and boot-relative shutdown checks; stop/export after the talk and retain the December 8 cleanup decision. No drill round has started and no slide deck has been generated in this documentation task.

## Presentation generated and reviewed - 2026-12-01

User requested finding the handoff and generating the actual slides. Created a private saved Spaces presentation, Page `page_db840f54dc588191a65ca9727c60901e`, connected reference `artifact_external_1f0e4309-9f4c-4012-a7d9-61aa2eb1f929`. The supported presentation workflow delivers that saved deck; its UI can export `.pptx`. There is no locally exported/PowerPoint-opened file from this task. It contains **43 slides: 29 main including S19a/S19b, 14 appendix**, native editable diagrams/connectors, **12 native tables and one native scatter chart**, and detailed notes on every slide. All nine original completion observations plus arithmetic means were read back from the saved chart. The two-second synthetic latency/header-only workload limitation is visible beside results. No CPU efficiency, dollar savings, exact-once execution or node/AZ failover claim was added.

Delivery routes match the handoff exactly: **1,395s / 23:15 full**, **715s / 11:55 short** including overlapping live execution. With questions these are 24:45 / 12:55. Short route skips S07/S09/S15/S16/S19a/S19b/S25 and uses note bridges. Recovery runs once; Scaling starts at S21 and continues during method/results before verification at S24. A01 records routes; appendices cover HTTP/ownership, data/concurrency, worker lifecycle, ports, build mapping, storage lifetimes, exact trials, container/function alternatives and planned evaluation.

Saved reusable content/callbacks at `tools/presentation/build_slides.mjs` and an editing/delivery record in its README. Uses the installed Presentations skill's native notes helper; the local helper path is version-specific. Raw inspection records stay ignored in `artifacts/presentation/`. Automatic approval review rejected uploading the local browser screenshot because of account/workspace metadata. Completed the deck with an editable workflow illustration and retained the actual screenshot/CSV locally as clearly identified recorded fallbacks. No attempt bypassed that rejection, and no screenshot, private key, password or token was embedded in the deck. No AWS instance/workload/application change or experiment was performed.

Verification: rendered and visually inspected **every one of 43 slides**, then a montage; fixed crossing/ambiguous connectors and a panel-heading/rule collision, right-aligned numeric trial values and re-inspected repairs. All 43 notes read back with Notes/Sources sections and required blank separation (approximately 5,700 words total). Geometry checks on all slide layouts found no off-canvas elements or heading-ending periods; 1280Ãƒâ€”720 throughout. All nine trial numbers matched LIVE_DEMO_RESULTS.md. `node --check tools/presentation/build_slides.mjs` and `git diff --check` passed. No application tests were rerun for this presentation-only source/docs change. Export behavior in native PowerPoint remains untested; the saved live presentation was inspected through Artifact Session.

Local commit boundary: `feat: generate engineering presentation with demo routes` contains presentation source/editing record and documentation navigation/progress only. Generated previews/inspection data remain ignored. Confirm clean Git status after commit; no public push. Known limitations remain official pricing unavailable, instructor EC2 acceptance pending and representative CPU/resource evaluation/report unfinished. The optional screenshot upload remains rejected, with local fallback available.

Next actions in priority order: (1) export `.pptx` from the saved deck UI if desired and rehearse the short route, checking notes/transitions in the chosen presenting application; (2) follow LIVE_DEMO.md before actual live use, including deliberate authorized startup, fresh endpoints, venue SSH and shutdown deadlines, then Export/stop afterward; (3) finish the report/instructor environment acceptance and representative resource evaluation; (4) preserve the existing December 8 retention/cleanup decision. No live readiness or AWS state was reverified while making slides.

## Shared architecture discussion compared and narrative refined - 2026-12-01

Read all four user-supplied Google AI Mode share links after the user cleared the browser verification. They expose the same conversation at different points. The central asynchronous acceptance/outbox/publisher/broker/worker/result-before-ACK explanation matches the implemented architecture. Added docs/PRESENTATION_STORY.md as a question-first entry point, with a step-by-step implemented path, comparison table, explanation of both publication and acknowledgement crash gaps, presentation opening and workload-based alternatives. It identifies the deliberate small-CSV/PostgreSQL storage choice versus PDF/ZIP/S3 examples and the distinction between scaling consumer pods and provisioning VMs.

Checked the key generic claims against code/contracts and primary HTTP/RabbitMQ/AWS documentation. Qualified synchronous-generation timing, 202 semantics, RabbitMQ subscription push versus SQS polling, connection-loss redelivery versus visibility timeouts, application retry thresholds, and the concurrency conditions needed for duplicate-safe persistence. Avoided treating fixed function runtime/cold-start numbers as universal current facts. No new infrastructure recommendation was deployed or priced. The detailed guide and navigation now point to the overview; PRESENTATION_HANDOFF.md records the preferred progression and accuracy requirements for the next slide revision. The existing saved 43-slide deck was **not edited** in this comparison; its editing/export record remains authoritative.

Regenerated artifacts/system-guide/index.html and all 23 SVGs with the existing pinned local renderer. Initial sandboxed headless Edge launch failed; the approved execution outside the Windows sandbox succeeded. Existing inspection passed all 23 figures, chapter navigation, expand dialog, desktop/mobile layout, zero browser errors, no mobile overflow and zero remote requests. Source hash matches the manifest; all 23 SVGs parse as XML; 81 relative links across affected overview/guide/navigation/brief files resolve; git diff --check passes. No application tests, cloud experiments, workload changes or fresh AWS state checks were needed for these documentation-only changes. Generated reader/inspection artifacts remain ignored.

Local commit boundary: `docs: align presentation story with shared architecture discussion`, containing the new overview, guide/brief/navigation refinements and this handoff. No unrelated source edits or public push. Confirm final clean Git status after commit. Next priorities remain export/rehearse the saved deck and apply this narrative during delivery or a deliberate slide revision, follow LIVE_DEMO.md for presentation startup, then address report/evaluation and the December 8 cleanup decision. Understanding drills begin only after the user says they are ready.

## Presentation voice and essential cloud scope clarified - 2026-12-01

User requested synthesizing the shared answers' accessible technical language into the handoff and reducing presentation time spent on application/demo internals. Updated docs/PRESENTATION_HANDOFF.md with a governing editorial direction, reusable voice rules and original phrasing examples: practical situation first, action before terminology, connected causal explanations, brief grounded analogies, conditional tradeoffs and concise evidence qualifications. Added a main-versus-reserve scope table covering the problem, logical/physical architecture, communication, persistence/reliability, orchestration/scaling, scenario evidence and alternative cloud choices. Demo narration follows question/action/observation/conclusion; helper implementation and detailed database/network internals belong in reserve.

The new scope explicitly governs the older granular slide reference plan. Simplified the UI walkthrough requirement, separated concise spoken notes from optional deeper/operator reference, updated the receiving-chat prompt and added an audience-understanding check. The existing slide map/timings remain a record of the initial saved deck, not a requirement to preserve every standalone technical slide; any actual restructuring must recompute/rehearse timings. No saved slide was edited, no runtime/cloud changes were made, and PROJECT_SPEC.md remains unchanged: this is presentation emphasis, not removal of implementation or evaluation requirements.

Checks on Windows: all 10 relative handoff links resolve; the unchanged 28-part timing table still sums to 1,395/715 seconds; voice/scope instructions and note layering are present; reviewed diff and git diff --check pass. No application tests were necessary for the two documentation files. Local commit boundary: `docs: focus presentation voice on cloud essentials`; confirm clean final Git status. Next action is applying this brief during a deliberate saved-deck revision/rehearsal; presentation startup, outstanding evaluation and December 8 retention/cleanup decisions remain as previously recorded. Understanding drills still await the user's readiness.

## New concise cloud presentation generated - 2026-12-01

User found the original deck too long and requested a new presentation using the modified handoff. Read the revised essential-scope/voice requirements and PRESENTATION_STORY.md. Created a **separate 20-slide deck: 17 main + 3 reserve**, retaining the original 43-slide Page/source without edits. New saved Page `page_432099cbb130819186fc76225ce3845e`, connected reference `artifact_external_c0947a78-53ad-4b12-8b04-3eae49e748e5`. The question-first story starts with when an immediate download is reasonable, then explains durable acceptance, broker/worker responsibilities, commit-before-ACK, cloud placement, queue-driven control, actual scenario evidence and workload-based alternatives. Snapshot/outbox/ACK/deduplication now form two main reliability slides rather than an extended sequence of transaction internals.

Notes explicitly separate Spoken core, Long-route explanation, Optional deeper reference and Operator only. Audience slides focus on what each test asks, changes, observes and establishes; helper commands/configuration remain in reserve. The main short route still explains private access, communication, persistent state and the infrastructure failure boundary. No new services, workload results or guarantees were added. The diagram/chart/table content remains editable: **7 native tables, 1 native scatter chart**, plus native shapes/connectors. All three trial markers and the mean are visibly separated per condition; horizontal jitter encodes no additional measurement.

Recomputed budgets: **735s / 12:15 short**, **1,435s / 23:55 longer explanation**, both including demos. Add 60 seconds of questions for **13:15 / 24:55**. Short route skips R09 and uses only spoken-core notes. R08 supplies the storage bridge. Recovery executes once at R07; Scaling starts once at R11, runs through method/results R12/R13 and is verified at R14. This block remains 115s short / 140s full, already including helper execution. These are practice budgets, not newly measured narration/runtime results. The main spoken core is approximately 1,334 words, with optional material clearly separated.

Saved new source at `tools/presentation/build_concise_slides.mjs` and `tools/presentation/CONCISE_DECK.md`, including saved-deck identity, routes, editing instructions and a complete new-R/B to original-S/A mapping. Updated navigation to the new concise deck while preserving the original record. Existing screenshot upload rejection was respected: no retry/upload; the actual image and CSV remain local labelled fallbacks. This task performed no AWS start/state check, deployment, runtime change or experiment.

Validation in the Windows Artifact Session: all **20 slides rendered and visually inspected**, including all reserve slides, plus a montage and every subsequent repair. Read back all saved notes, table values and the native chart's nine observations/three means. Every original trial value matches LIVE_DEMO_RESULTS.md; arithmetic means recompute correctly. All notes retain Notes/Sources separation and layered cues. All slides are 1280Ãƒâ€”720; geometry/heading checks found no off-canvas elements or heading-ending periods. `node --check tools/presentation/build_concise_slides.mjs`, relative-link checks and `git diff --check` passed. Raw inspection is ignored under `artifacts/presentation-concise/`. No application tests were needed for presentation/docs-only work. Native PowerPoint and exported PPTX behavior remain untested; the supported delivery is the saved presentation with UI `.pptx` export available.

Local commit boundary: `feat: create concise cloud presentation from revised brief`, limited to new presentation source/record and synchronized navigation/progress. Generated previews/raw evidence remain ignored; no public push. Confirm clean Git status after commit. Known limits remain instructor EC2 acceptance pending, representative CPU/resource evaluation/report incomplete, pricing estimate unavailable and screenshot kept local. Next priorities: (1) export if desired and practice the shorter spoken-core route; (2) use LIVE_DEMO.md for any actual live startup/access/timer checks and subsequent export/stop; (3) finish the report/environment acceptance and representative evaluation; (4) retain the previously recorded December 8 cleanup decision. No fresh cloud readiness is claimed.


## Submission presentation narrative rebuilt - 2026-12-01

The user rejected the premature synchronous/asynchronous opening and the visible presenter-routes slide. Rebuilt the body of the existing 20-slide Page `page_432099cbb130819186fc76225ce3845e` in place, retaining the cover, palette and native editable design. Connected artifact reference remains `artifact_external_c0947a78-53ad-4b12-8b04-3eae49e748e5`. All 20 slides are audience content: scenario/problem first; asynchronous acceptance; dual-write/outbox/publisher; queue/workers; commit-before-ACK/duplicate safety; assembled general pipeline; actual EC2/K3s placement; normal workflow, recovery and scaling evidence; five focused AWS considerations; conclusion. No route, reserve or preparer slide remains after the conclusion. Updated the handoff/story/navigation so the previous question-first opening and route plans are explicitly superseded for submission.

New authoring source is `tools/presentation/build_submission_slides.mjs`; the prior concise module only exposes its existing drawing primitives. The new source guards replacement/duplicate batches and separates audience copy, spoken core, transitions, optional deeper explanation, operator cues and sources. Three native tables and one native scatter chart remain, with all nine original trial values and three arithmetic means. AWS considerations are visibly proposed: S3 with authorized access and orphan reconciliation; RDS PostgreSQL availability/outage/restore; ECS/Fargate versus SQS/Lambda with hosting distinct from push/poll delivery; coordinated API/publisher replicas and database budgets; broker replication versus partitioning and bounded retry/DLQ recovery. Current primary documentation was consulted; no infrastructure was created or priced.

Practice budgets recompute to 795 seconds / 13:15 core including demos (14:00 with 45 seconds questions), and 1,410 seconds / 23:30 expanded (24:30 with 60 seconds questions). The same audience sequence works for both explanation depths. Recovery runs once at slide 10. Scaling starts once at 12, overlaps method/results on 12/13 and is verified on 14; this block remains 115 seconds core / 140 expanded, including recorded helper time. No new measured presentation duration is claimed. Personal rehearsal and actual live readiness checks remain necessary.

Verification in the Windows Artifact Session: all 20 slides rendered and individually reviewed, followed by a montage; repaired the last title wrap and removed a presenter-facing caption. Read back saved slide titles/order, all 20 native notes with bold Notes/Sources, bullet cues and two blank separating paragraphs, native table values and chart series. All 20 canvases are 1280x720; geometry checks found no off-canvas elements or heading-ending periods. All nine trial values match LIVE_DEMO_RESULTS.md and means recompute to 88.87/44.77/53.11 seconds. Both source modules pass `node --check`; 84 relative documentation links resolve. `git diff --check` is required before commit. Raw readback/proto/inspection/verification stays ignored under `artifacts/presentation-submission/`. No application tests, AWS starts/state checks, deployments or cloud experiments were performed. Original 43-slide preparation Page/source is untouched. The earlier screenshot-upload rejection is respected; the actual image/CSV stays local, with an editable illustration in the deck. Native PowerPoint/exported PPTX was not inspected.

Local commit boundary: `feat: make presentation narrative submission ready`, limited to presentation source, handoff/story, navigation and progress. No generated audit files or secrets are staged; no public push. Confirm clean Git status after commit. Known failures/limits remain pricing DataUnavailableException, instructor acceptance of EC2 pending, representative resource evaluation/report unfinished and live readiness not reverified. Next priorities: (1) rehearse the complete audience sequence using spoken core, and inspect the UI-exported PPTX in the chosen presenting app; (2) follow LIVE_DEMO.md for an actual authorized presentation startup/access/timer check and export/stop afterward; (3) finish report/environment acceptance and representative resource evaluation; (4) preserve the recorded December 8 retention/cleanup decision.


## Final diagram-led presentation and transcripts completed - 2026-12-01

The user approved the general-to-specific-to-general narrative, clarified that the initial asynchronous design must precede its dual-write problem, requested more system diagrams without a slide cap, and asked for conversational transcripts plus a final Thank you / Questions are appreciated slide. Rebuilt the existing concise Page in place, retaining the original cover and neutral visual design. Saved Page remains `page_432099cbb130819186fc76225ce3845e`, connected reference `artifact_external_c0947a78-53ad-4b12-8b04-3eae49e748e5`. Final deck has **32 audience slides**, including **27 with editable system/workflow diagrams**, **one native method table and one native scatter chart**. The separate original 43-slide preparation Page/source is untouched.

The opening now draws synchronous generation, shared API pressure and an initial asynchronous API/database/queue/worker system. It then exposes the independent writes before adding the outbox, publisher and safe completion rule. The assembled generic pipeline maps into actual services and the two-EC2-node K3s placement. Demo/recovery/scaling evidence follows. Further diagrams cover S3 output coordination, container/function delivery, API replicas, coordinated publisher claims, queue partitions, DLQ/redrive, database failover and shared capacity, client idempotency, abandoned output cleanup and retention. Proposed AWS additions remain explicitly labelled; the implemented DLQ and recorded prototype results are identified in narration. Explanations state the current behavior directly and use distinctions only when relevant to its failure or evidence.

Sources: `tools/presentation/final_narration.mjs` contains the audience sequence and scripts; `build_final_slides.mjs` authors the saved deck using existing native drawing/exhibit helpers. All 32 slides have full Transcript narration and a Condensed narration alternative, with operator/source/reference material separately labelled in native notes. `PRESENTATION_TRANSCRIPT.txt` is synchronized from the same script and includes only full narration plus explicit demo stage directions. It has **2,584 spoken words**; condensed narration totals **722 words**. Planning at 130 words/minute with six-second diagram/transition allowances and overlapping demo floors gives **24:07 expanded / 12:51 condensed**, before questions. These are estimates, not measured presentation durations. Note-only skip cues identify slides 12,23,24,27,28,29,30. Recovery executes once at 15. Scaling launches once at 17, overlaps method/results on 17/18 and is verified on 19; the default estimate allocates 143 seconds full / 115 condensed, including recorded helper execution and restoration.

Validation in the Windows Artifact Session: all 32 slides rendered and individually inspected, then the complete montage. Repaired two wrapped titles and several labels, re-rendered/inspected repairs. Saved native notes read back with exact scripts, bold Notes/Sources headings, real bullet cues and two separating blank paragraphs where sources exist; the closing has Notes only. All canvases are 1280x720; geometry and heading punctuation checks pass. All nine original chart observations match LIVE_DEMO_RESULTS.md, and arithmetic means recompute to 88.87/44.77/53.11 seconds. The standalone script matches all 32 native transcripts. Source syntax checks, UTF-8 checks, 89 relative documentation links and `git diff --check` pass. No application tests were rerun for presentation/docs-only changes. Native PowerPoint and a UI-exported PPTX were not opened. Private pre-change/readback/proto/verification stays ignored under `artifacts/presentation-final/`.

A read-only Artifact Session permission review timed out once and succeeded on its allowed retry. There is no remaining approval blocker. The earlier screenshot upload rejection remains respected: no upload attempt, with an editable workflow illustration in the deck and actual screenshot/CSV local. No AWS resources were started, reconfigured, provisioned or state-checked; no experiment, paid action or new measurement occurred. Current primary AWS documentation was consulted for the proposed storage, execution, idempotency and database behavior.

Local commit boundary: `feat: finalize diagram-led presentation and transcripts`, limited to presentation sources/transcript and synchronized handoff/story/navigation/progress. Check clean Git status after commit; no public push. Known limitations remain live readiness unverified since stopped retention, official pricing unavailable, EC2 course acceptance pending and representative resource evaluation/report unfinished. Next priorities: (1) rehearse full or condensed narration and choose detail skips for the available slot, then inspect the UI-exported PPTX in the intended presenting app; (2) follow LIVE_DEMO.md for actual authorized startup/access/timer checks and export/stop afterward; (3) finish report/environment acceptance and representative evaluation; (4) preserve the recorded December 8 retention/cleanup decision.


## Per-slide presentation learning companion completed - 2026-12-01

The user requested a substantially deeper beginner explanation for each slide so they can synthesize the ideas and speak comfortably. Added `docs/PRESENTATION_LEARNING_COMPANION.md`, approximately 10,100 words covering all 32 current slides in exact saved order. Each section has a TL;DR, diagram walkthrough, expanded conversational explanation, a concrete connection and a transition (the final Thank you section naturally closes). A fictional two-employer request connects early concepts; recorded forty-task experiments are kept distinct. Definitions arrive with the mechanism: transaction/atomicity, durable outbox, broker/queue/consumer, confirmation and ACK, guarded idempotent persistence, containers/pods/nodes, control loop, managed cloud alternatives and retention. Demo stages explain what Recovery/Scaling trigger, what to watch and what the result establishes. Further sections explain why each component might scale and the coordination that follows.

Read the current saved Page through Artifact Session without changing it, retaining 32 title/notes records privately under `artifacts/presentation-learning/`. Compared implementation details with API/publisher/worker contracts and actual publisher/worker transaction code. The guide explains coordinated outbox row locks, the guarded final result transaction, client retry identity as a proposed extension, and the application state/attempt policy needed before redriving a terminal failed task. Current primary AWS/RabbitMQ documentation was consulted for messaging, object access, replication and database behavior. No new measurements, runtime changes or cloud operations occurred; the presentation, its notes and the existing timed transcript remain unchanged.

Verification: Python checks matched all 32 numbered section titles to the live saved deck, confirmed the repeated learning structure, compared eight displayed completion/throughput/helper-duration measures to LIVE_DEMO_RESULTS.md, checked UTF-8 and resolved 62 relative links across the companion and changed navigation. Reviewed prose for conceptual progression, concrete definitions, scope of lab evidence and proposed AWS choices. `git diff --check` passes. No application tests are needed for these documentation-only changes. New companion links are in docs/README.md and the presentation README/saved-deck record. Private readback/verification remains ignored; only the companion, navigation and this progress update belong in the commit.

Local commit boundary: `docs: explain every presentation slide for learning`. Confirm clean Git status after commit; no public push. Known project limitations remain pricing unavailable, instructor EC2 acceptance pending, representative resource evaluation/report unfinished and stopped-cloud readiness not freshly reverified. Next: read one slide with its explanation, trace the diagram aloud in your own words, then practice the normal or condensed narration. If the user later requests understanding drills, use the relevant failure/state/capacity examples rather than vocabulary recall. Actual live startup/export/stop and the recorded December 8 retention decision still follow LIVE_DEMO.md and the existing scope.


## Happy-path app resumed for presentation - 2026-12-01

The user requested bringing the application live for at least the normal export/download path. Rechecked the existing two-instance scope, confirmed AWS reports the Free plan ACTIVE with USD 100 remaining credits (a reported balance, not a fresh gross-cost estimate), and started only the retained infrastructure and compute instances in us-east-2. StartInstances accepted both on 16:45:59 UTC, about 10:46 a.m. Central. Both later reported running with instance/system/EBS status checks passed. No new resources or Paid upgrade. The laptop's current operator /32 matched the existing SSH rule, so no ingress changes were needed. Refreshed current public addresses through the existing Configure helper and original trusted host keys; private node addresses/storage were preserved.

Initial Status passed every gate: two Ready nodes, available deployments, both stateful services Ready, two Bound PVCs, external metrics available, one worker, no synthetic delay/ScaledObject/HPA, zero unfinished work and zero pending outbox. Previously retained 502 results remained. The infrastructure guest shutdown deadline was 12:46:05 Central and compute 12:46:04; both original two-hour timers stay active. A hidden background Serve process initially provided authenticated SSH and loopback browser forwards. It later disconnected after the laptop's public IP changed; see the network checkpoint below. The app URL is http://127.0.0.1:18080 on this laptop when Serve is connected.

Prepared an isolated presentation account with Acme Corporation and Empty Studio, plus a November 2 09:00-17:00 time entry. Accepted a real separate export, observed completion and downloaded the one-row CSV. Duration is 28,800 seconds / 8 hours; SHA-256 matched the persisted task checksum. Saved the verification and CSV under ignored artifacts/demo/. The initial synthetic .test email was rejected with HTTP 422 before account creation; corrected the synthetic email to an accepted example.com address and completed setup. No existing user records were modified. Demo credentials are in ignored artifacts/demo/happy-path-live-20261201.json; do not commit or publish them.

Browser verification: signed into the isolated account in the visible in-app browser, opened Timesheets, prefilled November 1-30 and selected Acme/separate output. The completed verification file appears in Recent exports; Generate is enabled for the user to repeat the happy path. Marked that live tab as the deliverable and left it signed in. Browser sessions remain memory-only and expire after thirty minutes; reopening/reloading requires the saved demo login. Browser tunnel listeners were verified and HTTP 200 confirmed after background launch. No failure-injection or scaling scenario was run. The lab is intentionally left running for the user's presentation, with the unchanged automatic shutdown guard.

Local commit boundary: `docs: record live happy-path presentation readiness`, progress only. Generated endpoint configuration, login, logs and verification remain ignored. Confirm clean Git status after commit. Next: use the open tab to Generate, observe completion and Download. Keep the tunnel/laptop network available. After presenting, stop the retained nodes within the existing allowance; the guard otherwise stops them around 12:46 Central. Preserve the December 8 retention decision. Pricing estimate, instructor environment acceptance and representative resource evaluation/report remain as previously recorded.


## Network change and manual console-to-PowerShell handoff - 2026-12-01

The prior turn was interrupted after detecting that the laptop's public IP had changed. A new SSH Status connection timed out, the existing tunnel logged connection reset, and local HTTP connections were refused. Do not treat the earlier ready browser as current connectivity. Both retained EC2 instances were rechecked running at about 11:23 a.m. Central, with unchanged current public instance addresses. The current laptop public IP differs from the existing operator SSH /32. No security-group changes or further instance lifecycle actions were performed in this instructions turn. The user now requests manual AWS-console-to-PowerShell steps.

Added a quick happy-path connection sequence to LIVE_DEMO.md: verify the same two instances, update only SSH TCP 22 to the current operator /32, Configure the current instance addresses, Status, privately copy the prepared login, Serve, then generate/download Acme's November CSV. Existing sample account/data and the successful one-row/eight-hour checksum verification remain available after reconnection. The last verified guest stop deadlines remain about 12:46 p.m. Central, pending a new successful Status; an EC2 stop/start would require refreshing addresses/deadlines. Existing resource scope, original host keys, internal networking and retention stay unchanged. Demo login/config/logs remain ignored.

Reviewed the documentation diff and git diff --check; no application change/tests or failure/scaling scenario. Local commit boundary: `docs: hand off live happy-path connection and network recovery`, combining the interrupted readiness checkpoint with this precise disconnection/recovery state. Confirm final Git status after commit. Next action is the user's console SSH-source update, followed by Configure/Status/Serve on the same laptop. Stop the two retained nodes after the presentation or let the preserved guest guard stop them; retain the December 8 cleanup decision.

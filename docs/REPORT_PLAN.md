# Report production plan

Accepted December 10, 2026. Target: 8-9 pages including figures and references,
with title/author/course information on the first page. This authoring target
does not change the course's original approximate 6-8-page guidance.

The sentence-level expansion review produced a preserved twelve-page edition.
The user's current direction sets a hard maximum of ten pages, including figures
and references. Expand familiar scenarios and conceptual reasoning that ground
the reader; trim repetition and lower-priority implementation detail to meet the
cap. Preserve the earlier editions separately.

## Central argument

Event-driven document generation separates request handling from asynchronous
processing. Durable publication, idempotent completion and queue-driven worker
scaling provide mechanisms for reliability and scalability, evaluated through
an implemented timesheet prototype and recorded cloud experiments.

## Audience sequence

1. Abstract and introduction: scenario, synchronous constraints, objectives and findings.
2. Architectural reasoning: asynchronous design, dual writes, transactional outbox,
   confirmed publication, manual acknowledgements, retries, snapshots and idempotency.
3. Prototype: owned jobs/time entries, separate/consolidated exports and one export lifecycle.
4. Cloud architecture: image/process boundaries; three EC2 VMs; K3s/containerd;
   placement/resources; network/access; persistent storage; KEDA/HPA reconciliation;
   scoped operator/controller and independent observations.
5. Method/results: disclosed service-time model, meaningful three-user workload;
   independent publisher/broker/worker recovery; automatic scaling; clearly separated
   earlier two-node fixed-one/fixed-two measurements where raw data supports them.
6. Limitations and future work: polling trade-offs; singleton/node-local boundaries;
   concurrency/retry coverage; untested scaling/failures; object storage; managed
   container/function alternatives and a proposed cost/utilization comparison.
7. Conclusion: evidence-supported reliability and scalability findings.
8. Numbered references: primary mechanisms and traceable project evidence.

## Sequential production passes

1. Coverage/evidence map: capture intended claims, source paths, environments,
   figures and open issues before prose. Gate: coverage and provenance identified.
2. Broad manuscript: develop the full argument without a page cap. Save it before
   reviewing. Gate: all agreed topics have explanations or explicit research gaps.
3. Narrative revision: general problem to design to prototype/cloud to method/results,
   then limitations/future/conclusion. Gate: causal order, definitions and useful transitions.
4. Technical/evidence audit: inspect code/configuration and raw retained artifacts;
   recompute derived quantities; preserve failed attempts and label both environments.
   Gate: supported claims, correct units/timing and explicit experimental boundaries.
5. Source/citation audit: open every cited source, verify identity/version/relevance,
   record supported claims and check both citation/reference directions.
6. Figures/tables: author original grayscale diagrams and data-derived exhibits;
   retain underlying values. Gate: correct labels, readable captions and source traceability.
7. Editorial review: remove repetition/procedures, preserve technical core and
   supply missing causal explanations and sentence transitions. Gate: accepted
   writing rules, sufficient reading context and a rendered maximum of ten pages.
8. Document production: editable DOCX plus PDF; render and inspect every page.
   Gate: typography, caption placement, pagination and no clipping/overlap.
9. Submission audit: check the final rendered text against evidence/citations and
   inspect references, figures, acronyms, confidentiality and consistency.

## Presentation rules

No em dashes. Times New Roman for authored prose/figure labels; Consolas reserved
for code. Black text; size and bold establish hierarchy. Italics appear only in
captions below figures, numbered Figure 01 onward. Screenshots retain their
original appearance. Expand acronyms at first use. Assert findings directly,
avoid conversational corrections/ghost arguments, and repeat explanations only
when the later section advances their purpose. Use cloud terminology precisely.

## Evidence and execution boundaries

Use existing retained evidence. No cloud startup, provisioning, new trial or
public push is required for report generation. December 7 readiness is historical;
do not describe it as current AWS state. Earlier two-node trials used forty
header-only tasks and a two-second modeled delay. Redesigned three-node trials
use nonempty histories and rows-v1 service time. Keep their measurements distinct.
Neither establishes production CPU throughput, billing savings or high availability.
Local tests support implementation correctness within their exercised conditions.

Save intermediate checkpoints and source-audit reports under ignored artifacts.
Keep the final authored source, generation tools and report navigation reviewable.

# Submission presentation

The current saved presentation has **20 audience slides**, ordered from the reporting scenario to the general solution, the implemented lab and evidence, broader AWS considerations, then a conclusion. It preserves the neutral 16:9 design. There are no presenter-route, reserve or preparation slides. This revision supersedes the earlier 17-main/3-reserve sequence on the same Page; the original 43-slide preparation deck remains separate.

- Saved Page: `page_432099cbb130819186fc76225ce3845e`.
- Artifact reference at delivery: `artifact_external_c0947a78-53ad-4b12-8b04-3eae49e748e5`.
- Current source: [build_submission_slides.mjs](build_submission_slides.mjs), using drawing primitives from [build_concise_slides.mjs](build_concise_slides.mjs).
- Governing brief: [presentation handoff](../../docs/PRESENTATION_HANDOFF.md). Facts and measurements come from the system guide and recorded rehearsals, not the illustrative opening scenario.
- Export `.pptx` from the saved presentation UI. Native PowerPoint and a downloaded PPTX were not tested during authoring.

## Audience sequence

| Slides | Purpose |
| --- | --- |
| 1 | Project title and identity |
| 2 | Establish month-end timesheet requests, bursts and interrupted processing |
| 3 | Introduce durable acceptance followed by independent generation |
| 4 | Explain the dual-write failure, atomic outbox and separate publisher |
| 5 | Explain buffering and competing workers |
| 6 | Explain commit-before-ACK, redelivery and duplicate-safe persistence |
| 7 | Assemble the general pipeline and its communication boundaries |
| 8 | Map the design to the actual two-EC2-VM K3s prototype |
| 9-10 | Follow one normal export, then demonstrate worker and broker recovery |
| 11-14 | Explain queue-driven control, controlled method, nine observations and verified scale-in |
| 15 | Consider S3 storage and its new completion/reconciliation boundary |
| 16 | Consider database availability, safe outage behavior and tested restoration |
| 17 | Compare ECS/Fargate with Lambda and distinguish hosting from push/poll delivery |
| 18 | Consider API/publisher bottlenecks, coordinated replicas and database budgets |
| 19 | Consider queue replication/partitioning and bounded retries with a DLQ |
| 20 | Conclude with demonstrated findings, preserved invariants and next evaluation |

## Presenter notes

Timing, operational commands, fallback and deeper explanations are exclusively in native notes. **Spoken core** develops the same argument on every slide; **Optional reference / expanded explanation** supports longer delivery. Sources and transitions accompany the relevant slide. No slide skips are required to make the shorter explanation coherent.

The core practice budget is **795 seconds / 13:15**, including demos; 45 seconds of questions makes 14:00. The expanded budget is **1,410 seconds / 23:30**; 60 seconds of questions makes 24:30. These are narration budgets, not measured presentation durations. Rehearsal remains necessary.

Run Recovery **once at slide 10**. Start Scaling **once at slide 12**, explain method/results on 12/13, and verify actual completion and scale-in on 14. Slides 12-14 total 115 seconds core / 140 expanded, already overlapping the recorded 110.60-112.93-second helper execution. Do not add a second wait or call an unfinished run passed. Follow [LIVE_DEMO.md](../../docs/LIVE_DEMO.md) for actual startup, access, timers and post-talk export/stop. No AWS resources were started or rechecked for authoring.

The earlier screenshot upload rejection remains in force. The deck uses an editable workflow illustration; the actual screenshot and CSV remain local fallbacks and must be identified as recorded if displayed.

## Editing and verification

Connect the same Page and use its returned artifact reference with Artifact Session. The submission module exports `slides`, `initialize`, `buildBatch`, `refresh` and `audit`. The initial replacement was already completed: do not rerun `initialize` or append an existing batch. `refresh` repairs shape-only slides by current number and refuses native tables/charts; edit those evidence objects directly. Preserve the existing cover. The bundled notes helper path is specific to the installed skill version.

All diagrams are editable native objects, alongside **three native tables and one native scatter chart**. The chart retains every original trial and arithmetic mean. The synthetic delay/header-only workload qualification stays visible; no CPU efficiency, production capacity, dollar savings or replicated failover is inferred.

All 20 slides were rendered and individually inspected, including repairs, followed by a montage. Saved slide order, notes, object geometry and evidence were read back. Private audit data is ignored under `artifacts/presentation-submission/`. Source syntax, document links and `git diff --check` are checked before commit. No application tests or new cloud experiments are needed for this presentation/docs-only revision.

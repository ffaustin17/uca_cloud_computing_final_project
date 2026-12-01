# Final presentation

The current saved deck has **32 audience slides** with **27 editable system/workflow diagrams**, one native method table and one native evidence chart. It preserves the neutral 16:9 design, explains the evolving architecture, shows the actual lab/demo and evidence, broadens into AWS considerations, then concludes and thanks the audience. There is no presenter-route or reserve slide. This final revision replaces the earlier 20-slide body on the same Page; the original 43-slide preparation deck remains separate.

- Saved Page: `page_432099cbb130819186fc76225ce3845e`.
- Artifact reference: `artifact_external_c0947a78-53ad-4b12-8b04-3eae49e748e5`.
- Builder: [build_final_slides.mjs](build_final_slides.mjs).
- Narrative and scripts: [final_narration.mjs](final_narration.mjs).
- Standalone full script: [PRESENTATION_TRANSCRIPT.txt](PRESENTATION_TRANSCRIPT.txt), synchronized from the same narration as native speaker notes.
- Expanded learning companion: [understand all 32 slides](../../docs/PRESENTATION_LEARNING_COMPANION.md), with plain-language mechanisms, diagram walkthroughs and deeper explanations for synthesis and rehearsal.
- Existing drawing/exhibit helpers: [build_submission_slides.mjs](build_submission_slides.mjs) and [build_concise_slides.mjs](build_concise_slides.mjs).
- Governing [handoff](../../docs/PRESENTATION_HANDOFF.md), authoritative [saved measurements](../../docs/LIVE_DEMO_RESULTS.md) and actual [demo operations](../../docs/LIVE_DEMO.md).
- Export `.pptx` through the saved presentation UI. Native PowerPoint and a downloaded PPTX were not tested during authoring.

## Audience sequence

| Slides | Purpose |
| --- | --- |
| 1-4 | Establish the reporting scenario, draw synchronous generation and introduce workload pressure |
| 5-6 | Draw an initial asynchronous design, then expose its two independent writes and failure windows |
| 7-11 | Add atomic outbox acceptance, publisher dispatch, competing consumers and commit-before-ACK, then assemble the pipeline |
| 12-13 | Map the roles to actual services and the two-node EC2/K3s deployment |
| 14-15 | Follow one user export and demonstrate recovery across worker/broker interruptions |
| 16-19 | Explain queue-driven allocation, method, all nine trial observations and verified return to baseline |
| 20-21 | Explore S3 output storage and container/function execution with push/poll delivery |
| 22-24 | Explore API replicas, publisher claims and partitioned queue capacity |
| 25-27 | Explore dead-letter recovery, database availability and shared database capacity |
| 28-30 | Explore client request idempotency, abandoned output cleanup and retention windows |
| 31-32 | Conclude, then close with Thank you / Questions are appreciated |

## Narration and timing flexibility

Every slide has full **Transcript** narration in a conversational explanatory voice, a **Condensed narration** alternative, and relevant sources. Operator cues and deeper reference paragraphs stay in notes. The script establishes a situation, follows what happens and explains why the next component helps. Contrasts appear only where the current failure/evidence needs them.

There is no slide-count cap. The full script contains **2,584 spoken words**. At an assumed 130 words per minute, six seconds of transition/diagram pause per slide and demo floors, the rehearsal estimate is **24:07**. The condensed narration totals **722 words**, with a **12:51** estimate including the same demo floors. These are planning calculations, not measured speaking times. Allow questions and contingency separately, and rehearse at a comfortable pace.

Slides **12, 23, 24, 27, 28, 29 and 30** have note-only skip cues. The following slide can resume the argument without a missing definition. Use those cues or condensed narration if time runs short. No timing plan is visible to the class.

Run Recovery **once at slide 15**. Start Scaling **once at slide 17**, narrate method/results on 17/18 and verify actual completion/scale-in on 19. The scaling block reserves at least 140 seconds full (143 seconds under the word-based estimate) or 115 seconds condensed, overlapping the recorded 110.60-112.93-second helper. Wait for checks and restoration before calling a live run passed. Follow LIVE_DEMO.md for deliberate startup/access/timer checks and post-talk export/stop. No AWS resources were started or rechecked for slide creation.

## Authoring and verification

Connect the same Page and use its returned artifact reference with Artifact Session. The final builder exports `slides`, `initialize`, `buildBatch`, `refresh`, `audit` and `timing`. Initial replacement and all batches are already saved; do not rerun initialization or append a duplicate batch. `refresh` repairs shape-only slides by their current number and refuses to destroy a native table/chart. Preserve the original cover. Audit reads back the saved deck and synchronizes the standalone transcript. The bundled notes helper uses the installed skill's version-specific local path.

All 32 slides were rendered and individually inspected, including repaired titles/labels, followed by a montage. Native notes retain bold Notes/Sources headings, real bullet cues and two blank paragraphs before Sources where present. The closing slide needs Notes only. Saved geometry remains 1280x720 with no off-canvas elements or heading-ending periods. All original chart trials and arithmetic means were compared with LIVE_DEMO_RESULTS.md. The synthetic workload qualification stays beside the evidence. Private readback/proto/verification is ignored under `artifacts/presentation-final/`.

The screenshot-upload rejection remains respected. The deck uses an editable workflow illustration; actual screenshot/CSV files remain local recorded fallbacks. No deployment, new experiment or application behavior changed. Source syntax, documentation links and `git diff --check` are checked before the local commit.

# Presentation source and saved deck

The current finalized presentation has **32 audience slides**, including **27 slides with editable system/workflow diagrams**, one native evidence table and one native scatter chart. It follows the scenario, evolving design, implemented lab/evidence, further AWS considerations and conclusion, then ends with Thank you / Questions are appreciated. See [its saved-deck record](CONCISE_DECK.md) and [full narration transcript](PRESENTATION_TRANSCRIPT.txt). The original deck below is preserved separately as preparation material.

For a deeper explanation of what each diagram and stage means, use the [32-slide learning companion](../../docs/PRESENTATION_LEARNING_COMPANION.md). It includes TL;DRs, expanded talk-throughs, concrete examples and the reasoning connecting adjacent slides.

## Original preparation deck

The presentation is saved privately in Spaces, with editable shapes/connectors, one native scatter chart, twelve native tables and speaker notes on all 43 slides. Export a `.pptx` from its UI for PowerPoint. No native PowerPoint application or downloaded PPTX was checked in this authoring task.

- Saved Page ID: `page_db840f54dc588191a65ca9727c60901e`.
- Connected artifact reference at delivery: `artifact_external_1f0e4309-9f4c-4012-a7d9-61aa2eb1f929`. Reconnect the same Page if the session expires.
- Source: [build_slides.mjs](build_slides.mjs), based on [the handoff](../../docs/PRESENTATION_HANDOFF.md), [system guide](../../docs/SYSTEM_GUIDE.md) and [saved trials](../../docs/LIVE_DEMO_RESULTS.md).
- Main content: 29 slides, S01–S28 with networking split into S19a/S19b. Appendix: A01–A14.
- Full route: 23:15 including demos, 24:45 with 90 seconds of questions.
- Short route: 11:55 including demos, 12:55 with 60 seconds of questions. Skip S07/S09/S15/S16/S19a/S19b/S25 and use short-route bridges in the notes.

Run Recovery only once on S14. Launch Scaling on S21, explain S22/S23 while it runs, and return to its actual outcome on S24. The 140-second full / 115-second short block already includes helper execution. Practice before relying on the narrow short-route timing.

The screenshot upload was rejected by automatic approval review because it includes account/workspace metadata. The deck uses an editable workflow illustration. Keep `artifacts/browser/timesheets-desktop.png` and `demo-timesheet.csv` as local recorded fallbacks, clearly labelled when displayed. No screenshot/private key/password/token was uploaded into the deck.

## Editing through Artifact Session

Use the installed Presentations skill. Connect the saved Page with `connect_spaces_artifact`, then import this module by absolute file URL in `artifact_session.js`. It exports `slides` (plain content), `buildBatch`, `buildCover`, `repairAndInspect` and `refreshSlides`. The source imports the installed skill's native speaker-note helper by its current local path. Update that path when the bundled skill version/location changes. It is authoring infrastructure, not an application dependency.

For a new blank deck, inspect/remove only its initial empty slide, execute `buildCover` in its own committed session call, then call `buildBatch` in small sequential batches with `{input:{ids:[...]}}`. Run `repairAndInspect` after all slides exist. For an existing deck, preserve unrelated content and IDs. `buildBatch` appends, so do not blindly rerun after an unknown save outcome. Inspect the saved state first.

`refreshSlides` rebuilds shape-only slides at their original fixed positions. For slides with existing native charts/tables, edit those native objects directly or deliberately remove/rebuild them first. `repairAndInspect` refreshes all notes and reports the planned route totals, but is not a substitute for inspecting saved content.

Render and visually inspect every saved slide and a montage. Read back all notes, chart series and table values. Raw inspection data is ignored at `artifacts/presentation/`. Review `git diff --check` and `node --check tools/presentation/build_slides.mjs` before committing source changes. This workflow does not start the lab, alter application data or rerun experiments.

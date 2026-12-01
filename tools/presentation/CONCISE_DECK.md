# Concise cloud presentation

This is a new saved presentation based on the revised [handoff](../../docs/PRESENTATION_HANDOFF.md) and [question-first story](../../docs/PRESENTATION_STORY.md). The original 43-slide deck remains intact as preparation material. The new deck has **20 slides: 17 main and 3 reserve**, in the same neutral 16:9 design.

- Saved Page: `page_432099cbb130819186fc76225ce3845e`.
- Artifact reference at delivery: `artifact_external_c0947a78-53ad-4b12-8b04-3eae49e748e5`.
- Source callback module: [build_concise_slides.mjs](build_concise_slides.mjs). It reuses only the original module's cover builder and the installed skill's native notes helper.
- Export `.pptx` from the saved presentation UI. Native PowerPoint and a downloaded PPTX were not tested during authoring.

## Delivery

Use **Spoken core** paragraphs for the shorter route. **Long-route explanation** adds examples and diagram discussion. **Optional deeper reference** and **Operator only** paragraphs are reserve material, not additional narration to read automatically.

| Route | Main content | Demo-inclusive budget | With 60s questions |
| --- | --- | ---: | ---: |
| Short | R01–R17, skip R09 | 12:15 | 13:15 |
| Longer explanation | R01–R17, including R09 | 23:55 | 24:55 |

These are practice budgets. The short route has contingency inside a fifteen-minute slot. R08 already explains private access, persistent state and the single-node boundary when R09 is skipped. B01 records the routes; B02 contains exact trials/evidence; B03 explains the two duplicate windows. More detailed API/ports/threads/build reference remains in the system guide and original preparation deck.

Run Recovery **once at R07**. Start Scaling **once at R11**, discuss method/results on R12/R13, then verify actual completion/scale-in at R14. This block totals 140 seconds full / 115 short, already overlapping the recorded 110.60–112.93-second helper execution. Do not count another two-minute wait. Operator commands, pass criteria and fallback are in the notes rather than on audience slides. Follow [LIVE_DEMO.md](../../docs/LIVE_DEMO.md) for actual startup/access and post-talk export/stop; no AWS activity was performed to create the slides.

The existing screenshot upload rejection still applies. The new deck contains editable workflow illustrations and no uploaded account screenshot. The real screenshot and CSV remain local recorded fallbacks, clearly labelled if displayed.

## Mapping from the first deck

| New ID | Treatment | Earlier reference |
| --- | --- | --- |
| R01 | Cover and identity | S01 |
| R02 | Immediate download versus accepting early | S02, story chapter 1 |
| R03 | One prepared application path | S03/S04 |
| R04 | Logical flow and communication | S05 |
| R05 | Saved inputs, durable intent and 202 | S06–S09 |
| R06 | Result-before-ACK and duplicate-safe persistence | S10–S12 |
| R07 | One combined failure scenario | S12–S14 |
| R08 | Containers/pods/nodes, placement and private access | S15–S17, S19 |
| R09 | Optional persistent-storage explanation | S18 |
| R10 | Desired pods and queue-driven feedback | S16/S20 |
| R11–R14 | Launch, method, measured results, live verification | S21–S24 |
| R15 | Evidence interpretation and failure boundary | S25/S26 |
| R16 | Conditions, candidate designs and tradeoffs | S27, story chapter 6 |
| R17 | Three findings and next evaluation | S28 |
| B01 | Presenter routes | A01 |
| B02 | Exact trials and source locators | A09 and source notes |
| B03 | Publication/completion duplicate windows | S09/S11/S12, A04 |

## Authoring and checks

Connect this Page with `connect_spaces_artifact` and pass its returned reference to Artifact Session. Import the concise module by absolute file URL. `buildBatch` appends selected IDs in source order; inspect state before retrying an unknown save outcome. The cover is built in its own first call. `finish` refreshes layered notes and returns recomputed route totals. `refresh` repairs shape-only slides at their fixed indices and deliberately refuses to destroy native tables/charts. Edit those existing evidence objects directly.

All diagrams are editable native objects. There are seven native tables and one native scatter chart. All three individual trials and the mean remain visible per condition; horizontal marker spacing only separates overlaps. Completion seconds are encoded vertically. No new performance measurements, CPU/resource statistics or dollar savings were invented.

All 20 slides and a montage were visually inspected. Saved notes, native chart values and geometry were read back. Raw inspection stays ignored at `artifacts/presentation-concise/`. Source checks: `node --check tools/presentation/build_concise_slides.mjs`, local link checks and `git diff --check`. No application tests or cloud experiments were rerun for presentation-only changes.

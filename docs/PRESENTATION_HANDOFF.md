# Timesheet Lab engineering presentation handoff

## 1. Assignment for the receiving chat

Create a professional, technically substantive PowerPoint presentation for **A Look into Reliability and Elasticity in Event-Driven Document Generation Systems**, Fabrice Faustin, individual CSCI 6397 project. The presenter wants a **20–25 minute version including the live demo**, and a coherent **12–15 minute version including the demo** that can be delivered by skipping identified material and shortening selected explanations. The course's recorded presentation requirement is 10–15 minutes; the shorter route is therefore essential, while the longer route supports deeper preparation or an extended slot.

The requested output is the presentation deliverable, suitable for PowerPoint/.pptx, with editable text, tables/charts and preferably editable system diagrams, detailed speaker notes, and both delivery routes. Follow the presentation skill and currently supported destination/export workflow in your own chat. Do not silently substitute a PDF, screenshots or a prose outline for the requested presentation. Do not start a new chat or publish/share externally unless the user asks. This file is a build brief, not an existing slide deck.

**Latest editorial direction (submission revision):** use a consistent general-to-specific-to-general story. Establish a recognizable reporting scenario and problem before introducing asynchronous generation or asking why immediate generation might be insufficient. Explain each reliability problem and why the corresponding mechanism is needed, assemble the general system, then map it to the actual lab/demo. Only after the demo, broaden into modern AWS choices and scaling/failure considerations, then conclude. Preserve the clear technical voice and neutral design. The comprehensive study guide is reference material, not a script to reproduce on slides.

The current [32-slide finalized deck](../tools/presentation/CONCISE_DECK.md) applies this order on the existing concise Page. All 32 are audience slides. The user removed the slide cap and requested more system diagrams, full transcripts in their conversational voice, and the final slide **Thank you**, with **Questions are appreciated** as its subheader. The conclusion leads directly to that closing slide. Presenter timing, commands, skip cues and preparation guidance belong only in notes or this repository. This direction supersedes earlier question-first opening and granular route/appendix plans below; those remain historical reference.

Show the initial asynchronous API/database/queue/worker design **before** explaining its dual-write failure. Then introduce the outbox and separate publisher as the response to that established problem. Let the design unfold through readable diagrams, with enough room for a normal speaking pace. A detail slide can be skipped when time is short if the following narration remains coherent. State the relevant behavior directly; introduce a distinction only when it helps interpret the diagram or evidence. Avoid arguing with an unstated misconception through repeated "X, not Y" or "this does not mean" language. Native notes contain full narration, a condensed alternative, operational cues and sources; the standalone transcript is synchronized from the same source.

The sequence is: scenario/problem; independent acceptance and generation; dual-write/outbox/publisher; queue/workers; commit-before-ACK and duplicate safety; assembled general pipeline; actual two-node K3s implementation; normal workflow and recovery demo; scaling control, method, results and scale-in; broader AWS considerations; conclusion. Give the broader considerations several focused slides: object storage and reconciliation; database outage/failover/restore; containers/functions and push/poll delivery; API/publisher scaling and coordinated database use; queue capacity/partitioning and dead-letter recovery. Explain what motivates each choice and what new constraint it creates without turning this into a second full architecture presentation.

The repository is `C:\dev\projects\uca_cloud_computing_final_project`. Read AGENTS.md first and preserve its boundaries. Local commits are authorized; public pushing/publishing is separate. Read the current sources below before making factual claims. **Do not start AWS nodes, rebuild images, change workloads, run destructive test fixtures or deploy infrastructure merely to create the slides.** Use saved evidence. The last verified state was both retained EC2 instances stopped by user request on December 1, 2026.

## 2. Sources in priority order

The current 32-slide final deck and the separate original 43-slide preparation deck exist; read their [editing/export record](../tools/presentation/README.md) before editing. This brief governs subsequent revisions. The final revision above has been applied to the same Page that previously held 20 slides; older plans below describe preparation material.

1. [PROJECT_SPEC.md](PROJECT_SPEC.md): durable intent, course context and accepted functional/reliability requirements. Do not rewrite the accepted baseline because the presenter wants a longer preparation deck.
2. [PROGRESS.md](PROGRESS.md): actual implementation, verified state, limitations, stopped resources and commit history. Later entries supersede older checkpoints.
3. [SYSTEM_GUIDE.md](SYSTEM_GUIDE.md): the comprehensive explanation, with definitions and 23 source diagrams; this is the conceptual/content backbone.
4. [LIVE_DEMO_RESULTS.md](LIVE_DEMO_RESULTS.md): authoritative measured values, methods, sample scope, individual runs and archive hash.
5. [LIVE_DEMO.md](LIVE_DEMO.md): actual private laptop commands, manual workflow, timer/network prerequisites and scenario outputs.
6. [ARCHITECTURE.md](ARCHITECTURE.md), [EVALUATION.md](EVALUATION.md), [HTTP API contract](../backend/src/timesheet_lab/api/API.md), component READMEs and code/manifests: resolve technical details directly rather than inventing missing mechanisms.

Generated study assets, if present, are under `artifacts/system-guide/`: a standalone offline HTML reader, an SVG diagram directory and a diagram manifest mapping assets to chapters. The source Markdown remains canonical; generated artifacts are ignored by Git. Browser screenshots/sample CSV are under `artifacts/browser/`. Raw EC2 archive and extracted per-run summaries/samples are under `artifacts/demo/`; exact references appear in LIVE_DEMO_RESULTS.md. Inspect these paths instead of assuming artifacts travelled with a fresh Git checkout.

No accompanying Page is an authorized slide destination merely because it is visible. If rendering tools, artifact creation or exports require a skill, read that skill in full as directed. Do not guess artifact APIs or omit required slide previews/validation. Use neutral professional engineering design rather than a marketing template.

## 3. Audience and the argument to build

The audience is a cloud-computing instructor/class. They should understand both the user problem and the mechanism behind the demo. The presenter is learning the system in depth and needs speaker notes that explain terms in plain language before returning to precise engineering behavior.

The argument is:

> A timesheet request becomes stable, durably accepted work. An outbox bridges database acceptance to broker publication. Independent consumers generate documents and commit results before acknowledging delivery. Duplicate deliveries are tolerated rather than denied. Kubernetes maintains execution capacity, while KEDA/HPA changes worker pods according to queue demand. Measured recovery and allocation behavior support those specific claims, within a deliberately small single-AZ lab.

Begin with the engineering question and a concrete user workflow. Introduce the high-level pipeline before showing transaction boundaries. Introduce pods/nodes before the physical deployment diagram. Introduce the feedback loop before presenting automatic-scaling results. End with limits and alternative designs rather than a generic “cloud is scalable” conclusion.

Do not assume the audience understands broker, publisher, consumer, ACK, snapshot, outbox, pod, node, cluster or control plane. Define each as it first becomes necessary, using one short familiar explanation plus its exact role. Keep deeper definitions in notes/appendix so slides remain legible.

### Preferred narrative refinement from the shared discussion

Read [PRESENTATION_STORY.md](PRESENTATION_STORY.md) before revising the opening or alternatives. Follow its progression: why not return the finished file immediately; what returning early requires; how the outbox closes the acceptance/publication gap; what a broker and worker contribute; why commit-before-ACK permits recoverable duplicates; and when a different architecture would fit. Preserve the full/short route budgets and keep the concrete timesheet workflow and measured evidence central.

Present synchronous generation as a valid simpler option for predictably short work. Our small CSV format does not inherently require this distributed design: the project uses it to study broader reliability and elasticity mechanisms. Introduce tools only after identifying the responsibility they implement. In alternatives, explain the conditions that favor each choice alongside its operational burden; avoid a list of cloud product names without a decision framework. Split comparisons across focused slides or notes/appendices as needed.

Qualify generalizations from the shared conversation: RabbitMQ basic_consume pushes deliveries over a subscription, while SQS consumers/event source mappings poll; our three-attempt threshold is application logic; duplicate deliveries are safe only within our enforced persistence boundary, not for every external side effect; SKIP LOCKED coordinates claims without eliminating republishing; PostgreSQL deliberately holds small CSV bytes here, with S3 only an alternative; function runtime/startup limits must be verified for the selected current service mode. Do not add managed services, PDF/ZIP output, SSE/WebSockets, public URLs or VM autoscaling to diagrams of the current implementation.

### Explanatory voice to use throughout

Synthesize the voice of the shared answers: conversational, concrete, technically confident and easy to follow. Sound like an engineer patiently walking someone through what actually happens. Use original wording in this voice rather than copying the answers. Apply it consistently to slide titles, captions, transitions, spoken notes and tradeoff explanations.

- Start from a recognizable situation or a practical question: a user asks for a document; requests arrive together; a worker stops halfway through. Let the technical concept answer a need the audience already understands.
- Explain the action before naming the mechanism: “We save the request and the promise to send its work ticket together. That saved promise is the outbox.” Introduce vocabulary at the moment it becomes useful.
- Build a causal chain in short connected sentences: what happens, why it matters, and what follows. Prefer “The queue grows, so the system starts another worker” to a stack of product names and abstract nouns.
- Use a familiar picture briefly, then connect it to the actual component. “Think of the queue as waiting work tickets” helps; extending the analogy through every database and network detail becomes distracting. A diagram's arrows and captions should carry the same explanation.
- Use occasional plain-language restatements such as “Basically, the API records the order; the worker makes the file.” Keep the important precision: recording an order is different from finishing it, and retrying work may repeat computation.
- Introduce a tradeoff with “This works well when...” and “The cost is...”. Acknowledge that a simpler synchronous design can be reasonable. Explain why we selected this architecture for the experiment without claiming everyone needs it.
- Be direct about evidence: “We stopped the broker and checked that the saved requests completed after it returned.” Keep limitations close to the claim they qualify, in one useful sentence rather than a long defensive detour.
- Avoid acronym-heavy definitions, textbook paragraphs, marketing superlatives and a tone that assumes the audience already knows the answer. Clear language should preserve technical meaning; it does not require a lecture on every implementation detail.

Examples of the intended voice, written for this system:

| Topic | Example phrasing |
| --- | --- |
| Accepting work | “The browser gets a receipt first. It can check back for the file instead of keeping the original request open.” |
| Broker and workers | “RabbitMQ keeps the work tickets until workers can handle them. Each worker takes a task and generates its file.” |
| Acknowledgement | “The worker saves the result before telling the queue it is finished. If it crashes between those steps, the task can come back; the saved result lets us recognize it.” |
| Orchestration | “We tell Kubernetes how many copies should be running. It places them on the machines and replaces a failed pod.” |
| Scaling | “KEDA watches the queue. When more work is waiting, it supplies the signal used to request more worker pods. Our lab allows one or two, on the same compute machine.” |
| Alternative designs | “If files became large, object storage would be a better candidate. We would also need to coordinate the uploaded file with the database record that says it is ready.” |

### Main presentation scope: the cloud essentials

The audience should leave able to explain the problem, trace one request through the architecture, understand communication and persistent state, describe orchestration and scaling, interpret the scenario tests, and discuss alternative cloud choices. The timesheet app provides a concrete example and live evidence. Its internal feature catalogue, helper implementation and database concurrency mechanics do not need equal airtime.

| Essential question | Main presentation treatment | Depth to reserve for notes, appendix or questions |
| --- | --- | --- |
| Why separate accepting work from doing it? | Short synchronous-versus-asynchronous comparison, then a brief user workflow | Full endpoint catalogue, authentication internals, CSV formatting and date-range edge cases |
| What runs where? | One logical pipeline and one two-node EC2/K3s placement view; define container, pod, node and cluster as needed | Every manifest, process entrypoint, build command, resource value and Kubernetes internal component |
| How do components communicate? | Trace browser HTTP, database reads/writes and broker task delivery; distinguish user requests from background work and control signals | Port inventory, VXLAN packet wrapping, detailed DNS names and SSH command mechanics |
| What keeps work and results safe? | Saved inputs, durable outbox, result-before-ACK and duplicate-safe persistence, explained as one concise reliability story | Isolation-level theory, row-lock sequence, SQL constraints, thread/heartbeat details and every failure window |
| How is it orchestrated and scaled? | Kubernetes maintains desired pods; KEDA/HPA reacts to queue demand; show the one–two–one loop and its bounds | Scheduler/kubelet internals, every controller setting and a derivation of the scaling formula |
| What did we test and observe? | State each scenario's question, introduce the controlled action, show the outcome; include the measured one/two/automatic comparison and synthetic-workload caveat | Helper code, polling loops, temporary users/ports, raw logs and all per-run samples |
| What would we choose differently? | Conditions favoring simpler synchronous work, managed containers/queues, functions and object storage; explain a few meaningful tradeoffs | Exhaustive service catalogues, speculative pricing and a second complete deployment design |

Keep a short explanation of persistent storage, private access and the single-node failure boundary in the main route. Keep orchestration and communication understandable even when optional slides are skipped. The main audience does not need to learn every step the operator performs to prepare the lab.

For each live scenario, explain **question -> controlled action -> visible observation -> supported conclusion**. For example: “Can accepted requests survive a broker outage? We stop the broker, submit work, bring it back, and check the completed results.” Show enough output to establish that outcome; the helper's implementation belongs in reserve. Prefer one understandable architecture diagram with a highlighted path to several detailed code walkthroughs.

Use the longer route for clearer explanations, diagram builds, tradeoffs and audience discussion, rather than filling every extra minute with lower-level internals. Use the shorter route to preserve the same argument with fewer examples. This scope direction supersedes any reading of the section 6/7 reference plan that would require all its technical details to be spoken or placed on main slides.

## 4. Verified facts and prohibited overclaims

| Topic | Use this fact |
| --- | --- |
| Application | Owned jobs/employment relationships, time entries, selected separate or consolidated CSV exports, status polling and authenticated downloads. Empty selected jobs intentionally produce header-only separate CSVs. |
| Backend | One Python package/image; three separate API, publisher and worker process roles. API acceptance uses PostgreSQL, not an in-process queue or broker-dependent write. |
| Acceptance | Snapshot/request/tasks/outbox commit together at REPEATABLE READ before 202. 202 does not mean completion. |
| Publication | Persistent AMQP message with task ID, mandatory routing and publisher confirms; then publication state commits. A confirm-before-DB-mark crash can republish the task. |
| Processing | Prefetch one/manual ACK, copied immutable input, generation outside row locks, final row lock/check, result+completion commit, then ACK. |
| Idempotence | `export_results.task_id` primary key and transactional state checks prevent multiple committed artifacts per task. Repeated computation remains possible. POST /exports itself has no client idempotency key. |
| Deployment | One self-managed K3s cluster on two EC2 m7i-flex.large Ubuntu nodes in us-east-2a. It is not EKS. Infrastructure hosts data/API/publisher/frontend/control/monitoring/KEDA; compute hosts one–two consumer pods. |
| Storage | PostgreSQL and RabbitMQ have local-path PVCs on infrastructure's encrypted EBS root. PVCs do not create extra EBS disks. No multi-node replicated database/broker. |
| Access | Operator SSH /32 and private loopback tunnels. No public application/database/broker/cluster endpoint or load balancer. Application JWT is separate from operator Kubernetes access. |
| Scaling | KEDA RabbitMQ HTTP QueueLength, ready+unacked included, target five per worker, minimum one/maximum two, HPA sixty-second downscale stabilization. No VM autoscaling and no scale-to-zero in this experiment. |
| Recovery evidence | Three passing worker-crash/broker-outage helpers. Each verifies actual exit/restart/redelivery/one correct result and three accepted outbox intents during broker loss, then successful recovery. |
| Allocation evidence | Three trials per fixed-one/fixed-two/automatic condition, forty header-only tasks each, two-second synthetic delay per task, equal worker limits. All artifacts checksum-verified. |
| Final history | 502 retained results and zero unfinished/outbox immediately before stop. This is accumulated history, not a single experiment's sample size. |
| Costs | $20-credit allowance and bounded temporary usage, no Paid upgrade. Official price estimate blocked; no measured dollar savings. Stopped EBS still consumes usage. |
| Course environment | VirtualBox/K3s is accepted baseline; EC2 primary evaluation acceptance is unconfirmed. Present deployed EC2 evidence accurately, without asserting instructor approval. |

Never write “exactly-once processing,” “highly available because Kubernetes,” “two workers means two VMs,” “KEDA creates EC2 nodes,” “twice the CPU performance,” “half the AWS cost,” “202 means complete,” “publisher confirm means CSV generated,” or “persistent volume equals replicated backup.” Do not call the broker restoration automatic failover; the helper deliberately restores it. Do not show unpublished task intents as a user-request count.

The whole lab uses a shared backend Secret distribution, single control plane/database/broker, private application protocols and node-local storage. Discuss these as prototype tradeoffs when appropriate; do not label it production hardened. Primary-source references for generic technology explanations are linked in SYSTEM_GUIDE.md. These references do not replace the local experiment evidence.

## 5. Visual and editorial design requirements

Use a 16:9 canvas and a restrained neutral theme. Suggested colors: warm off-white `#F7F7F4`, charcoal `#222624`, secondary gray `#626862`, light rule `#C4C8C2`, muted slate/olive accent `#586762`. One consistent accent is sufficient. Encode distinctions with labels/line styles as well as color. A dark neutral cover or section divider is acceptable; avoid bright gradients, glowing cloud artwork or stock-photo backgrounds behind technical content.

Use one sans-serif family such as Aptos, with Arial/Segoe UI as an available fallback. Keep capitalization, font weights, numbering, margins and diagram vocabulary consistent. Aim for 30–36 pt titles, 22–26 pt body, 18–22 pt diagram labels; sources/footnotes can be smaller but readable. If required content cannot fit, **split the idea across slides** instead of reducing everything to tiny type. Do not make timing a slide-count formula.

Prefer clear diagrams, whitespace and short explanatory captions over collections of decorative cards. If using cards, they must have **sharp corners** and near-square proportions, approximately width/height 0.85–1.25. Avoid pill shapes, rounded rectangles and obviously stretched shallow rectangles. A wide table, code block or enclosing architecture boundary can be wide because of its function; do not disguise every paragraph as a wide “card.” Wrap node labels and align comparable objects.

Use actual editable PowerPoint shapes/connectors for diagrams where supported. Source SVGs can serve as visual references or vector fallback, but do not rasterize all slide text. Number important sequence steps. Give each arrow a meaning: data movement, control decision, metric query or confirmation. Keep a stable visual distinction between PostgreSQL storage, RabbitMQ queue, process roles and cluster control. Do not draw every system component as a generic cloud icon.

Diagrams must have explanations, not just labels. On-slide, use a concise caption or numbered takeaways. In notes, explain how to read the diagram and what its boundaries/arrows do not claim. Reuse a diagram in a new focused view when helpful, highlighting the relevant region while preserving its meaning. The logical system overview, deployment topology, packet path and storage stack are different diagrams; do not squeeze them into one unreadable mega-diagram.

Prefer native tables and charts for measured results. Show seconds and tasks/second with explicit condition names. For the completion chart, show each of the three trials as points plus a mean marker, or show mean bars with clearly labelled min–max ranges. A min–max range from three runs is **not** a confidence interval. A separate table can carry the exact per-run values. Do not invent CPU, cost, user-scale or resource-savings charts.

## 6. Main deck structure and route timing

The following records the initial deck's content map and route budgets. It is a reference for editing that saved deck, not a requirement that every topic retain a standalone main slide. Apply section 3's essential-scope rule when revising: combine reliability explanations, move deeper views to the appendix, and reuse time for the cloud story and tradeoffs. Split a diagram when needed for legibility. Preserve stable IDs or document a clear mapping if slides move. Recompute and rehearse both route totals after restructuring; the totals below describe the existing route until that work is actually done. A zero in the short column means skip without breaking the core argument. Put route guidance in presenter notes or hidden agenda/navigation, not as distracting audience-facing scaffolding.

| ID | Audience-facing subject | Principal visual | Full seconds | Short seconds |
| --- | --- | --- | ---: | ---: |
| S01 | Title and project identity | Simple type-led cover with a restrained pipeline motif | 15 | 10 |
| S02 | Can accepted document work survive failures and adapt to demand? | One concrete problem and two engineering questions | 45 | 25 |
| S03 | The user requests selected timesheets | Live application workflow; a clean screenshot fallback | 120 | 75 |
| S04 | One request can create several tasks | Separate versus consolidated branching diagram | 40 | 20 |
| S05 | The application pipeline and its authoritative state | Browser/frontend/API/DB/publisher/broker/workers diagram | 60 | 45 |
| S06 | A snapshot fixes what the accepted export means | Live inputs versus saved inputs and later edit | 45 | 25 |
| S07 | Two independent writes create a failure gap | Database-write/publish order and failure window | 45 | 0 |
| S08 | Acceptance commits the request and its publish intent together | API/outbox acceptance sequence | 60 | 40 |
| S09 | Confirmed publication can still be repeated | Confirm-before-outbox-mark failure sequence | 45 | 0 |
| S10 | The broker tracks ready and unacknowledged work | Competing consumers with prefetch one; confirm versus ACK | 50 | 20 |
| S11 | The worker commits the artifact before ACK | Worker processing/commit flow with transaction boundary | 60 | 30 |
| S12 | A crash after commit must not create another result | Focused crash/redelivery sequence | 45 | 25 |
| S13 | Broker loss moves accepted demand into the outbox | Outbox growth and recovery explanation | 40 | 20 |
| S14 | Live recovery: prove the result, not just the restart | Terminal Recovery helper + optional dashboard + verification recap | 80 | 65 |
| S15 | Images package code; containers execute it | Build/image/container/VM stack | 40 | 0 |
| S16 | Kubernetes maintains desired workloads | API/controllers/scheduler/kubelet/containerd control loop | 55 | 0 |
| S17 | One cluster separates infrastructure and consumer work | Actual two-node EC2/K3s placement | 50 | 35 |
| S18 | Persistent storage survives pods within a defined boundary | PostgreSQL/RabbitMQ -> local-path -> root EBS stack | 45 | 25 |
| S19 | Private access and cross-node packets use different paths | SSH/browser path and underlay/overlay focused views | 60 | 0 |
| S20 | Queue demand changes desired worker replicas | KEDA -> HPA -> Deployment -> Ready pods feedback loop | 70 | 45 |
| S21 | Start the live 1->2->1 allocation scenario | Scaling helper launch, then leave it running | 20 | 15 |
| S22 | The experiment holds the workload and per-pod limits constant | Compact method table with synthetic-delay disclosure | 35 | 25 |
| S23 | Two consumers reduced completion under the controlled workload | Three-condition measured chart and concise values | 55 | 40 |
| S24 | Verify scale-out, completion and stabilized scale-in | Live Grafana/terminal finish and cleanup checks | 30 | 35 |
| S25 | Metrics, logs and SQL answer different questions | Evidence-source diagram and one measurement example | 35 | 0 |
| S26 | Demonstrated reliability has a clear failure boundary | Verified versus untested table/failure domains | 50 | 40 |
| S27 | Managed containers or serverless preserve the same invariants | Current/ECS/Lambda comparison with one alternate flow | 60 | 30 |
| S28 | What the system established and what comes next | Three evidence-backed findings and next evaluation step | 40 | 25 |

Full route total: **1,395 seconds = 23:15**, including three live-demo segments; with 90 seconds of questions, **24:45**. Short route total: **715 seconds = 11:55**; with 60 seconds of questions, **12:55**, leaving up to roughly two minutes of contingency within a fifteen-minute slot. These are practiced narration budgets, not guaranteed tool runtimes. Account for questions/slow interaction by skipping optional material, not by misrepresenting an unfinished helper as passed.

S21–S24 deliberately overlap discussion with actual computation. Start Scaling once, explain method/results while it runs, then return to verify the outcome. Full route allocates 20+35+55+30 = **140 seconds** across that block; short route allocates 15+25+40+35 = **115 seconds**. Verified automatic helper wall time was about 111–113 seconds. The short path has little execution slack: launch before extra narration, avoid other exports and use the overall contingency if needed. Do not add the same two-minute scenario wait a second time to the route totals.

S14 runs **Recovery once**, because that helper already includes both worker and broker scenarios. Do not budget/run separate copies for S12 and S13. Those earlier slides prepare the audience to understand the combined live output.

## 7. Content and speaker-note directions by section

These are factual reference and reserve-content directions, selected according to section 3. They do not require teaching every detail during the talk. In particular, S06–S13 should form a compact reliability explanation, not dominate the presentation with transaction internals. Use the core spoken explanation first and put implementation detail in a clearly optional deeper-note paragraph or appendix.

### S01–S05: make the problem and the units concrete

Use the exact project title and presenter/course identity. On S02 distinguish the product from the experiment: timesheets supply a real workflow, while reliability and elasticity are the research questions. Avoid implying that tiny CSVs inherently require a distributed platform; acknowledge that the prototype deliberately exposes mechanisms relevant to heavier/burstier document work.

For S03, use prepared data and briefly show selecting jobs, requesting an export, observing completion and downloading a file. One clear path is sufficient; separate/consolidated and empty-job behavior can support a question or a longer demonstration if useful. Avoid turning the UI segment into a feature tour. Operator preparation: the app's token is memory-only and expires after thirty minutes; sign in shortly before presenting. Signup fields and authentication mechanics belong outside the main flow.

S04 should visually count **one request -> two tasks -> two files** versus **one request -> one task -> one combined file**. Define “job” as employment relationship so it is not confused with an export task or Kubernetes Job. In S05 keep the first overview focused on the data flow. Explain the publisher/broker/worker as dispatcher/waiting-ticket server/executor, then use the exact names. PostgreSQL is authoritative; RabbitMQ is the work notification queue.

### S06–S09: teach the two transaction boundaries

S06 shows an accepted eight-hour value and a later six-hour edit. The old snapshot still renders eight, while a new export can use six. This is an illustrative explanation, not a new measured trial. Notes must distinguish the persisted JSON snapshot, PostgreSQL's MVCC read snapshot and a disk backup. Explain REPEATABLE READ plainly: all snapshot queries read one consistent committed view.

S07 can be skipped because S08 includes a one-sentence motivation: “Saving a request and sending a message are different systems, so a crash can split them.” On S08 draw the acceptance transaction enclosing request/snapshot/tasks/outbox, with 202 outside and after commit. Publisher publication is a later boundary. S09 expands the uncertainty after broker confirm and before marking published. Its short-route bridge is: “Publication can repeat; that is why the worker must tolerate duplicates.”

Do not draw a single atomic transaction rectangle around PostgreSQL and RabbitMQ. Do not imply a client HTTP retry automatically returns the same accepted request; that API idempotency feature is absent.

### S10–S14: explain and demonstrate correctness

S10 introduces ready versus unacknowledged work, manual ACK and prefetch one. Publisher confirms and consumer ACKs should appear as separate labelled arrows. S11 shows generate outside the row lock, lock/recheck for final persistence, commit result/completed state together, then ACK. A uniqueness constraint plus serialized final decision prevents another committed artifact; computation can still repeat.

S12 uses a precise sequence, ideally split into before-crash and after-redelivery views if crowded. Mark exit 86 after DB commit and before ACK. S13 explains why the API can remain ready during RabbitMQ downtime: acceptance uses PostgreSQL/outbox and does not call the broker. Name the controlled restoration instead of implying automatic broker failover.

S14 uses the actual `Recovery` command. Read its stage messages, show the one-result checksum verification and three recovered outbox intents, then its final `passed` and restoration success. Notes should explain why restarting a container alone is weak evidence. Keep raw secret/configuration commands off the projector. A fallback screenshot/summary must be labelled recorded evidence.

### S15–S19: explain what is running and where

S15 separates image, container, pod, VM and physical host. Docker builds; containerd runs; the backend's same image has three entry commands. The deployed frontend runs Nginx, not the Vite development server. S16 shows desired-state reconciliation; define controller, scheduler and kubelet through their actions. Single-server K3s uses SQLite for cluster state, while application state is PostgreSQL.

S17 is mandatory in both routes. Show **one cluster, two EC2 nodes, one AZ**, with infrastructure and compute roles. Make worker pod 2 optional/dynamic without drawing a third VM. Small annotations can show 2 vCPU/8 GiB per node and the 500m/256Mi worker limits, with fuller details in notes. Do not assign a new public IP or assert physical-host separation.

Because the short route skips S15/S16, its S17 notes must supply the missing definitions: “A node is one VM; a pod packages a running container; K3s manages these two nodes as one cluster.” Add that browser access is privately forwarded over SSH. Then continue into placement/storage without assuming the skipped slides were heard.

S18 traces database files through a local-path mount to the 40 GiB root EBS, and the broker's separate directory on the same disk. Node-local does not mean temporary container storage, but it also does not mean automatic movement/replication. Stop/start and explicit terminate have different disk consequences. S19 can use two slides: private browser SSH forwarding, then worker-to-database VXLAN underlay/overlay. Explain encapsulation as an outer addressed envelope and explicitly say VXLAN is not encryption. Keep the /32 firewall, pod NetworkPolicy and application ownership boundaries distinct.

### S20–S25: control loop, live scaling and measured evidence

S20 must name the exact trigger/settings and the distinction between desired and Ready replicas. A simplified formula is `clamp(ceil((ready + unacked)/5), 1, 2)`, subject to HPA timing/tolerance/history/metric availability. Downscale waits reflect HPA's sixty-second stabilization, not KEDA's scale-to-zero cooldown. Prometheus observes this loop; it is not our scaler's metric source.

At S21 launch Scaling once. Keep the Serve terminal alive and do not create manual exports while it runs. On S22 state forty tasks, ten requests/four empty jobs, a two-second delay, equal per-worker resource settings, sequential admission, synchronized clocks and three repetitions. On S23 present the data below, including the workload caveat in readable on-slide text. Describe roughly half the elapsed time in this controlled workload if helpful; avoid a universal scalability claim.

At S24 return to the actual dashboard/terminal. Point out the two Ready pods and return to one; inspect final checksum/pass/cleanup outputs. The work finishes before the helper exits because scale-in is part of what it verifies. The disposable helper user's exports are not supposed to appear in the presenter's UI account—this is ownership isolation, not missing work.

S25 explains why SQL timestamps/results establish correctness while process counters can reset/miss an observation during a crash. A sampled queue maximum is not a guaranteed peak; unavailable data is not zero. The provisioned dashboard's label “Unpublished requests” actually measures task outbox rows, so relabel it accurately in explanatory slide copy.

### S26–S28: defend limits and discuss alternatives

S26 should contain a small, specific boundary table: verified process/pod recovery, correct results, cold retained restart and unauthorized pod denial; unestablished permanent disk/node/AZ loss, replicated failover, sustained CPU efficiency and cost savings. No need to list every conceivable production feature. Mention instructor acceptance of EC2 primary evaluation as pending in notes or a suitable scope footnote, not an invented approval.

S27 must be understandable in thirty seconds but expandable to a minute or appendix. Compare current platform visibility/control with ECS/Fargate's reduced cluster operations and Lambda/SQS's event-triggered execution. Use the detailed alternate flow in SYSTEM_GUIDE chapter 28. State that replacing the platform does not remove the outbox/duplicate/result-commit problem. If adding S3 for large artifacts, explain the new object-write/metadata-commit gap. Do not add unpriced services to the actual architecture diagram.

S28 should close with the three defensible findings: accepted work survives the demonstrated broker outage; redelivery after the demonstrated worker failure preserves one correct result; queue-driven capacity changes work as configured, with repeated controlled concurrency measurements. Next step: larger representative workload/resource evaluation or managed-production redesign, depending on objective. Avoid a vague “infinite scalability” finale.

## 8. Exact numbers for charts and tables

All completion values are seconds from workload start to last unique task's committed timestamp. Three trials each; forty tasks per trial; two-second delay; header-only output. Values below come directly from LIVE_DEMO_RESULTS.md.

| Condition | Trial 1 | Trial 2 | Trial 3 | Mean rounded | Mean throughput tasks/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed one | 88.749168 | 89.036682 | 88.833417 | 88.87 | 0.450 |
| Fixed two | 44.880418 | 44.744105 | 44.672069 | 44.77 | 0.894 |
| Automatic | 53.422598 | 52.871394 | 53.047572 | 53.11 | 0.753 |

The second repetition used fixed-two before fixed-one; the table groups by condition, not universal execution order. Sampled ready-message maxima across each condition were 39, 36 and 39 respectively; do not label these exact instantaneous peaks. Automatic helper wall time including setup/scale-in/cleanup was 110.60–112.93 seconds. Recovery helper wall times were 32.25, 30.80 and 31.93 seconds. These wall durations are different measures from allocation-task completion.

Do not manufacture p95, standard deviation, CPU-seconds, worker-seconds or confidence intervals from chart appearance. Compute additional statistics from raw observations only if useful and label their definitions. The three-run range is sufficient for the main deck. Use a simple mean completion chart with individual points/min–max, then the throughput table if a second view is useful; they answer related but different questions.

## 9. Live-demo operation and contingency notes

The complete operation guide is LIVE_DEMO.md. For today's Conway presentation, starting retained nodes around 10:30 a.m. Central places their two-hour boot-relative shutdown near 12:30; verify actual deadlines rather than presenting that as a scheduled guarantee. Presentation start is between 10:50 a.m. and 12:05 p.m. Campus public IP/outbound SSH must be tested beforehand; update only the operator SSH /32 if needed. Avoid exposing public app/cluster ports.

Laptop commands, from the repository root after AWS instances are started and fresh addresses copied:

```powershell
.\tools\demo.ps1 -Action Configure -InfrastructureAddress "INFRA_IP" -ComputeAddress "COMPUTE_IP"
.\tools\demo.ps1 -Action Status
.\tools\demo.ps1 -Action Serve
```

Leave Serve in Terminal A. Use Terminal B, sequentially:

```powershell
.\tools\demo.ps1 -Action Recovery
.\tools\demo.ps1 -Action Scaling
.\tools\demo.ps1 -Action Status
.\tools\demo.ps1 -Action Export
```

App: `http://127.0.0.1:18080`; Grafana: `http://127.0.0.1:13000`; Prometheus: `http://127.0.0.1:19090`. Authenticate Grafana privately before screen sharing. Select Last 15 minutes and a short refresh. Do not project private key files, Kubernetes Secrets, token/password output or raw KEDA error logs, which can include broker URL credentials. No credentials belong in notes, screenshots or deck metadata.

If a helper fails, preserve its evidence and do not claim pass. After its cleanup/connection recovery, use Reset then Status before retrying. If there is no time to finish, show a clearly labelled saved run and explain the live obstruction. The local `artifacts/demo/presentation-backup-20261201.zip` contains guide/results/summaries/screenshots/sample CSV without SSH keys. Do not pretend offline assets are a functioning live deployment.

After the actual talk, export and stop both existing nodes; do not terminate retained roots or delete the stack casually. No AWS action is needed while authoring this deck.

## 10. Speaker notes and appendix requirements

Every substantive slide needs notes containing a useful explanation, not just a repeat of its title. Write a concise **spoken core** in section 3's voice: explain the visual, causal relationship, evidence and transition, defining new terms only as needed. Separate optional **deeper reference** from that spoken core so preparation material is not mistaken for narration. Operator-only demo notes can contain commands, expected stages, pass criteria, timing and fallback; the audience-facing explanation should stay focused on the scenario's question and outcome. For optional slides, include the one-sentence bridge to use when skipping. Short-route notes should say what to omit without leaving an unexplained pronoun or acronym in the following slide.

Suggested appendix material, separate from timed main content:

- A1: Complete API families and HTTP success/error semantics; ownership and memory-only JWT caveats.
- A2: Relational schema, JSONB snapshot and task/result uniqueness; distinguish REPEATABLE READ from serializable transactions.
- A3: Publisher duplicate window and concurrent worker final-lock sequence in more detail.
- A4: Worker I/O/processing threads, heartbeat, prefetch, retries and dead-letter outcomes.
- A5: Port/path table, DNS namespace example and NetworkPolicy versus security-group boundaries.
- A6: Repo -> image -> Kustomize/Helm -> EC2/K3s mapping and configuration/version facts.
- A7: Storage lifetime matrix; single-node failure domains and production secret/RBAC improvements.
- A8: Individual trials, measurement formulas, raw evidence locations and valid interpretation of missing telemetry.
- A9: ECS/Fargate alternative and Lambda/SQS/S3 alternative as separate diagrams with invariant/tradeoff explanations.
- A10: Larger-workload/resource-efficiency evaluation plan and source references.

The appendix may be several more slides if a diagram requires it. It is not a dumping ground for unreadable source files or a reason to omit key facts from the core route.

## 11. Completion and acceptance checklist

Before delivery, verify the deck's factual claims against source and recompute chart values. Confirm that the actual architecture contains no invented managed services, extra clusters, replicated databases or autoscaled EC2 nodes. Check both route totals including the live execution overlap; rehearse short-route transitions by reading only core slides and notes.

Also read the spoken core aloud as an audience member: can someone explain the architecture, communication, orchestration, scaling, tests and tradeoffs without hearing the appendix? Does every technical detail in the main route support one of those points? Move details that do not earn that airtime into reserve. Check that the preferred explanatory voice persists through infrastructure/results slides as well as the opening.

Render and visually inspect **every slide**, including appendix, at presentation and thumbnail scales. Fix clipped/overlapping text, dangling connectors, tiny labels, low contrast and overly wide/shallow decorative cards. Diagram labels must remain readable when projected. Check notes, route markers, table alignment, chart units, source attribution and image quality. Verify text/editability and export/save success using the available presentation tooling. Say PowerPoint itself was checked only if it was actually opened there.

Deliver the requested PowerPoint-compatible presentation through the supported workflow, with a concise indication of how to use the long/short route and any material remaining limitation. Preserve a local source/build record if appropriate. Do not leave placeholder screenshots or fabricate a live demo video. No need to ask the presenter to approve an outline before producing the already-authorized concrete deck unless a genuinely necessary input is missing.

## 12. Copyable opening instruction for the next chat

> Read AGENTS.md and docs/PRESENTATION_HANDOFF.md in C:\dev\projects\uca_cloud_computing_final_project, then the sources listed there and the existing saved-deck record. Produce or revise the professional engineering PowerPoint presentation described in that handoff, including its 20–25 minute and 12–15 minute routes, live-demo integration, explained diagrams, measured results and neutral/sharp/near-square design constraints. Apply section 3's conversational, concrete technical voice throughout. Focus the main route on the problem, architecture, communication, orchestration, scaling, scenario evidence and tradeoffs. Keep detailed implementation and helper mechanics in optional notes/appendices; do not turn the system study guide into a slide-by-slide lecture. Use actual implementation and saved evidence; keep AWS nodes stopped and do not deploy or run cloud experiments to make slides. Follow the presentation skill, validate every slide and recompute timings after restructuring. Deliver the concrete presentation rather than another outline.

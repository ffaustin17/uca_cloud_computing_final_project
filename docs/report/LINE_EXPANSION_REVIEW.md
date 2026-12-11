# Sentence flow and expansion review

Historical assessment for the twelve-page edition. The current scenario-focused,
ten-page-cap revision is described in [SCENARIO_REVISION.md](SCENARIO_REVISION.md).

Reviewed against the nine-page baseline in local commit `28b66ef`.
The user authorized additional pages for context and reading flow. Experimental data and the fifteen source identities remain unchanged.

## Review standard

Each original sentence was read with the preceding and following sentences. The assessment asks whether the reader has an established subject, a clear relation to the preceding idea, an explained mechanism or consequence, and enough context for the next sentence.

Short sentences are retained where their purpose is complete. Expansion supplies missing reasoning, definitions or interpretation. Recasting connects existing information; merging removes a detached fragment; moving repairs a topic transition. A retained idea can receive light wording changes within its revised paragraph.

## Main findings

- Failure boundaries often had correct labels but compressed causal explanations. The revision explains how uncertain publication produces repeated tasks and why persistence can remain unique.
- Deployment passages moved quickly between images, pods, nodes and Services. The revision connects their roles through the application's actual execution and network paths.
- Scaling policy and results needed interpretation between their numbers. The revision explains metric units, desired versus Ready workers, stabilization and observed scale-in.
- Verification, modeled service time and recovery outcomes needed clearer links to the claims they support. Their measured values and scope are preserved.
- Retry exhaustion, snapshot consistency, storage alternatives and client retry identity needed separate paragraph purposes rather than adjacent list-like statements.

## Sentence-by-sentence decisions

IDs refer to original prose paragraphs (P01-P37), abstract sentences (A), or figure-caption sentences (F). References and table values were checked for consistency; they are not expanded into explanatory prose.

### Abstract

**A.1** Document generation can require durable work that outlives its initiating request.

Retain: Appropriate summary detail for the abstract; fuller causal explanations belong in the body.

**A.2** This project investigates reliability and scalability in an event-driven workflow implemented through a timesheet application.

Retain: Appropriate summary detail for the abstract; fuller causal explanations belong in the body.

**A.3** A transactional outbox preserves publication intent, RabbitMQ distributes tasks, and workers persist results before acknowledging deliveries.

Retain: Appropriate summary detail for the abstract; fuller causal explanations belong in the body.

**A.4** The containerized system runs on a three-node cloud-hosted Kubernetes cluster.

Retain: Appropriate summary detail for the abstract; fuller causal explanations belong in the body.

**A.5** Controlled publisher, broker and worker failures verified accepted exports, including one authoritative result after a crash between commit and acknowledgement.

Recast: Attribute verified completion to the experiment outcome rather than to the failures themselves.

**A.6** Two changing-traffic sessions expanded from one to four Ready workers and returned to one, verifying 147 and 150 files.

Retain: Appropriate summary detail for the abstract; fuller causal explanations belong in the body.

**A.7** An earlier implementation supplies a separate controlled allocation comparison.

Retain: Appropriate summary detail for the abstract; fuller causal explanations belong in the body.

**A.8** The findings establish process-failure recovery and worker elasticity under disclosed synthetic service times.

Retain: Appropriate summary detail for the abstract; fuller causal explanations belong in the body.

**A.9** Replicated availability, representative processing efficiency and managed-service cost comparisons remain further work.

Retain: Appropriate summary detail for the abstract; fuller causal explanations belong in the body.


### 1 Introduction

**P01.1** A user requests a document, waits for generation and downloads the result.

Retain: The familiar request-to-download sequence establishes the scenario directly.

**P01.2** Synchronous generation keeps the request handler occupied until the file is ready; longer jobs and simultaneous requests compete with interactive operations for application resources.

Expand: Explain how occupied handlers connect longer generation and concurrent users to resource competition.

**P01.3** Connection loss or a timeout can leave the client uncertain about the outcome, and a retry may start another computation.

Expand: Supply the missing link between losing the response and retrying work that may still be running.

**P02.1** Asynchronous processing separates acceptance from execution, allowing a durable request to continue after the original connection closes.

Expand: Describe what the client receives and what continues after its connection closes.

**P02.2** It also introduces independently failing components and new coordination problems.

Expand: Name the newly independent stages instead of leaving coordination problems abstract.

**P02.3** This project examines how an event-driven architecture can support reliability and scalability through durable acceptance, duplicate-safe completion and demand-based worker replication.

Retain: This is the central argument and already connects the three required themes.

**P02.4** Scalability concerns processing with additional capacity; elasticity concerns adjusting that capacity as demand changes.

Expand: Define reliability alongside scalability and elasticity so the evaluation criteria have a shared frame.

**P03.1** The investigation follows three objectives: recover accepted work during publisher or broker interruption, preserve one authoritative result through repeated delivery, and expand and reduce worker capacity under changing traffic.

Retain: Concrete objectives make the central argument assessable.

**P03.2** A timesheet prototype provides a concrete workload.

Recast: Explain the prototype's role as a vehicle for observing the stated properties.

**P03.3** Its logical design is developed first, followed by the implemented cloud system, experimental evidence and the boundaries of the findings.

Recast: Connect the section sequence to the purpose of each stage rather than listing section subjects.


### 2.1 Asynchronous execution and the dual-write problem

**P04.1** An initial asynchronous design stores a request and sends a task to a queue.

Expand: Explain why a queue sits between acceptance and processing.

**P04.2** Independent workers consume tasks concurrently, while an API (application programming interface) exposes acceptance, status and downloads.

Expand: Connect API responsiveness, buffering and concurrent workers instead of naming their roles together.

**P04.3** Workers register long-lived AMQP (Advanced Message Queuing Protocol) consumers; RabbitMQ pushes deliveries when work is available [1].

Retain: The consumer registration explains the actual message-delivery mechanism.

**P04.4** Message arrival triggers processing, while publication and client-status retrieval can use polling.

Move: Discuss publication/status polling in Section 2.3, after the publisher and outbox have been introduced.

**P05.1** Storing the request and publishing its message are separate writes.

Expand: State why two independent writes introduce a consistency problem.

**P05.2** A database commit followed by failed publication leaves accepted work undispatched; publishing before commit can expose a task whose database state is unavailable.

Expand: Give each ordering failure room and explain what the worker or accepted request experiences.

**P05.3** The transactional outbox addresses this failure window by committing accepted state and publication intent in one database transaction [2].

Expand: Explain the outbox record and the both-or-neither commit property.

**P05.4** Figure 01 shows the progression from direct generation to the resulting pipeline.

Recast: Make the diagram the result of the preceding reasoning.

**F01.1** Figure 01. Architectural progression.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**F01.2** Durable acceptance creates a recoverable publication intent; worker completion has its own commit and acknowledgement boundary.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.


### 2.2 Publication, completion and input consistency

**P06.1** A publisher reads pending outbox intents, sends persistent messages to a durable queue and records publication after broker confirmation.

Retain: The publication sequence follows naturally from the newly explained outbox.

**P06.2** An unavailable broker leaves the intent eligible for retry.

Recast: Connect retry eligibility to the persisted unpublished marker.

**P06.3** A crash after confirmation but before the database marker commits can cause another publication of the same task.

Expand: Explain why the replacement cannot infer the broker's earlier acceptance from the database marker.

**P06.4** Publisher confirms cover broker acceptance; consumer acknowledgements cover the delivery-processing boundary [3].

Expand: Give the two acknowledgements concrete responsibilities and lead into idempotency.

**P07.1** Workers acknowledge after committing the artifact and task completion.

Expand: Explain what acknowledging a delivery permits the broker to do.

**P07.2** If a worker fails before commit, another delivery can repeat processing.

Expand: Connect the failure to the unacknowledged delivery and its renewed processing opportunity.

**P07.3** If it fails after commit but before acknowledgement, the replacement checks the saved result and acknowledges it.

Recast: Clarify that the replacement acknowledges the redelivered message after finding the saved result.

**P07.4** Task identity, a final state check and a unique result key make persistence idempotent: repeated deliveries converge on one authoritative artifact.

Retain: The definition of idempotent persistence already explains the invariant clearly.

**P07.5** Execution remains at least once.

Merge: Connect the at-least-once delivery label to its operational consequence for computation and persistence.

**P08.1** Accepted inputs also need stability.

Expand: Connect input stability to the time between acceptance and eventual execution.

**P08.2** An immutable application snapshot retains the selected labels, entries, range and timezone so retries use the same data despite later edits.

Retain: The listed snapshot contents make the protected input concrete.

**P08.3** PostgreSQL Repeatable Read supplies a consistent view while that snapshot is assembled [4].

Expand: Explain how consistency during capture differs from retaining those inputs afterward.

**P08.4** Bounded generation retries and a dead-letter queue expose permanent failures for investigation; redrive must account for the task's persisted terminal state.

Move: Give retry exhaustion its own paragraph after delivery/idempotency, before changing subject to input consistency.


### 2.3 Polling and publication trade-offs

**P09.1** Outbox polling offers a simple recovery path because unpublished work remains queryable after process interruption.

Expand: Introduce the polling action before describing its recovery benefit.

**P09.2** Its interval introduces dispatch delay and recurring database queries.

Retain: Dispatch delay and database-query frequency are the relevant costs.

**P09.3** Shorter intervals improve responsiveness; larger batches increase backlog drainage and downstream load.

Retain: The interval/batch trade-off is already causal and clear.

**P09.4** Waiting outside transactions and limiting each publication cycle bound contention.

Recast: Specify idle time between cycles so waiting outside transactions is not confused with broker confirmation waits.

**P09.5** A change-data-capture relay could reduce polling delay, with added connector, ordering and replay responsibilities.

Expand: Explain what change-data capture observes before listing its responsibilities.

**P09.6** These trade-offs concern the publication boundary of the event-driven workflow.

Expand: Resolve the earlier event-driven/polling relationship after both mechanisms are established.


### 3 Prototype application and processing boundaries

**P10.1** Timesheet Lab lets authenticated users manage jobs, record time and request CSV (comma-separated values) exports over HTTP (Hypertext Transfer Protocol).

Expand: Define the application's job before using it to explain processing-task granularity.

**P10.2** Separate mode creates one task per selected job; consolidated mode creates one task containing all selected rows.

Recast: Connect each export mode to both its task count and its output files.

**P10.3** Empty jobs produce header-only files in separate mode.

Retain: This edge case explains the earlier header-only experimental workload.

**P10.4** A consolidated file occupies one consumer, while independent job tasks can be distributed across workers.

Recast: Make worker distribution an explicit consequence of task granularity.

**P11.1** The browser sends requests through the frontend's API proxy and polls status until completed files are available.

Recast: Start with the request's network entry and leave status polling until acceptance has been explained.

**P11.2** A verified bearer identity determines resource ownership.

Expand: Name the operations covered by the ownership boundary.

**P11.3** Export acceptance uses a dedicated Repeatable Read transaction to insert the immutable snapshot, request, tasks and outbox intents before returning HTTP 202.

Retain: The transaction's records and response ordering are already sufficiently explicit.

**P11.4** Accepted work uses internal service credentials and survives browser logout or token expiry [5].

Expand: Connect independent service credentials to the accepted task's lifetime.

**P12.1** The publisher claims an eligible row using FOR UPDATE SKIP LOCKED, checks mandatory routing and waits for confirmation before committing its published marker.

Expand: Explain the row claim's concurrency purpose while retaining routing and confirmation ordering.

**P12.2** Startup defaults use a one-second polling interval and a 100-intent batch limit.

Retain: The defaults are useful implementation parameters; connect the batch limit to its publication cycle.

**P12.3** Workers use prefetch one and manual acknowledgements.

Expand: Explain prefetch one in terms of deliveries per consumer and distribution to added workers.

**P12.4** A processing thread renders outside database locks while the connection thread services heartbeats; a final task lock rechecks completion before atomically saving the artifact and terminal state.

Expand: Separate connection liveness, rendering outside locks and final persistence into their respective responsibilities.

**P12.5** Small CSV payloads reside in PostgreSQL, preserving this transaction boundary without shared worker filesystems [5].

Expand: Explain why storing the small payload in PostgreSQL preserves one commit boundary.


### 4.1 Virtual machines (VMs), containers and placement

**P13.1** Docker builds a shared Python backend image and a static React frontend image.

Retain: The build artifacts are the correct starting point for the deployment explanation.

**P13.2** The backend image runs separate API, publisher, worker and private traffic-controller processes.

Expand: Explain how one shared image supplies independently running process roles.

**P13.3** K3s uses containerd to execute these containers; its server hosts control-plane services and agents supply additional nodes [6].

Expand: Introduce pods and nodes before explaining K3s server/agent placement.

**P13.4** The evaluated release is gate7-r4, with K3s v1.36.6+k3s1, KEDA (Kubernetes Event-driven Autoscaling) 2.21.1, PostgreSQL 17.7 and RabbitMQ 4.2.1.

Retain: Version provenance belongs here and does not require additional explanatory prose.

**P14.1** The redesigned deployment uses three Ubuntu virtual machines in one Availability Zone in the us-east-2 Region of AWS (Amazon Web Services).

Recast: Name this as the evaluated environment and use the already defined VM abbreviation.

**P14.2** Each EC2 (Elastic Compute Cloud) m7i-flex.large instance has two vCPUs (virtual central processing units) and 8 GiB of memory.

Retain: The concrete machine capacity is self-contained.

**P14.3** Table 01 records the fixed infrastructure.

Expand: State the one-server/two-agent allocation before the table so the reader can interpret its roles.

**P14.4** Figure 02 maps process roles and connections onto it.

Merge: Join the two exhibit signposts around their distinct purposes.

**P15.1** Role selectors place infrastructure processes on the server and workers on the agents.

Retain: Role selectors give a direct reason for the placement shown in the figure.

**P15.2** Each worker requests and is limited to 0.5 CPU (central processing unit), requests 96 MiB and is limited to 256 MiB.

Recast: Specify memory alongside its values and preserve all resource allocations.

**P15.3** Four workers therefore request two CPU units in aggregate.

Move: Place the aggregate CPU calculation after the reader understands requests and scheduling.

**P15.4** Scheduling uses node allocatable capacity and requests, while limits constrain running containers [7].

Expand: Explain the different roles of requests and limits in the scheduler/runtime sequence.

**P15.5** The recorded four-worker placement had two pods on each compute node [5].

Retain: The observed placement supplies evidence for the preceding configuration.

**F02.1** Figure 02. Implemented three-node deployment and principal access/data paths.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**F02.2** Worker replicas use the fixed compute pool; infrastructure and state remain on the server node.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.


### 4.2 Networking, access and persistent storage

**P16.1** SSH (Secure Shell) forwarding gives the operator loopback access to the application, Grafana and Prometheus through the infrastructure VM.

Expand: Explain what the operator's browser actually connects to when using loopback forwarding.

**P16.2** The browser reaches the frontend, which forwards API requests to a Kubernetes Service.

Recast: Continue the same request path from browser to frontend and Service.

**P16.3** Cluster Services provide stable destinations and DNS (Domain Name System) resolves their names.

Expand: Explain why a stable Service name matters when pods can be replaced.

**P16.4** Within the private VPC (Virtual Private Cloud), Flannel VXLAN (Virtual Extensible Local Area Network) encapsulates cross-node pod traffic [8].

Expand: Connect the underlying VM network to the pod overlay rather than introducing VXLAN in isolation.

**P17.1** The main TCP (Transmission Control Protocol) paths are PostgreSQL 5432, AMQP 5672, RabbitMQ management 15672 and the private Kubernetes API 6443.

Recast: Attach port values to connection destinations so the list reads as network paths.

**P17.2** VXLAN uses UDP (User Datagram Protocol) 8472.

Merge: Keep the overlay protocol and port with the other principal connections.

**P17.3** Security groups restrict SSH and node ports, while namespace NetworkPolicies admit selected pod connections [9].

Expand: Distinguish the VM and pod enforcement boundaries because both are part of the described path.

**P17.4** A cloud probe from an unrelated compute-node pod resolved names but could not reach PostgreSQL, RabbitMQ or instance metadata; successful exports exercised allowed data paths [5].

Expand: Explain why combining blocked probes with successful application traffic supports the policy observation.

**P18.1** PostgreSQL, RabbitMQ and the controller journal use PVCs (PersistentVolumeClaims) backed by K3s local-path storage on the infrastructure VM's EBS (Elastic Block Store) root volume.

Retain: The claim-to-local-path-to-volume mapping states the storage layers clearly.

**P18.2** Data survived the exercised process/pod replacements.

Expand: Explain why container replacement can preserve service data in the exercised scenario.

**P18.3** These paths remain node-local.

Expand: Give node locality its practical consequence for rescheduling.

**P18.4** The application database is distinct from the single-server K3s SQLite datastore, and neither data services nor the control plane have replicated failover in this deployment.

Expand: Explain what the K3s datastore holds and connect both datastores to the shared failure domain.


### 4.3 Reconciliation and horizontal worker scaling

**P19.1** KEDA exposes RabbitMQ demand as an external metric.

Retain: The metric producer introduces the control loop in the correct order.

**P19.2** QueueLength includes ready and unacknowledged messages, with a target of five outstanding messages per worker [10].

Expand: Define ready and unacknowledged demand so the target has an interpretable unit.

**P19.3** An HPA (Horizontal Pod Autoscaler) calculates desired replicas, the Deployment controller reconciles its replica set, the scheduler selects nodes and kubelets start containers.

Expand: Give recommendation, reconciliation, scheduling and startup distinct causal stages.

**P19.4** Readiness establishes usable capacity.

Expand: Explain why a desired replica is not yet an available consumer.

**P19.5** Figure 03 separates the desired state from this observed result.

Recast: Introduce the equation and diagram as two views of the same loop.

**P20.1** This simplified recommendation is subject to controller timing, HPA tolerance, readiness and stabilization [11].

Expand: Give the equation a concrete example and connect its recommendation to controller constraints.

**P20.2** The configured KEDA polling interval is five seconds; active scaling also follows the HPA synchronization cycle [12].

Retain: KEDA and HPA timing both matter; preserve their separate responsibilities.

**P20.3** The policy allows one added pod per fifteen seconds, zero scale-up stabilization, and sixty-second downscale stabilization with one-pod removal steps.

Expand: Explain what stabilization does and separate it from the one-pod rate policies.

**P20.4** This paced reconciliation reduces rapid oscillation around a threshold.

Expand: Connect the policy's damping behavior to the later observed graph.

**F03.1** Figure 03. Worker-scaling feedback loop.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**F03.2** Metric observation, replica decisions, scheduling and readiness each contribute delay between changing demand and available capacity.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**P21.1** Only worker replicas change.

Merge: State the changing capacity and fixed components together as the experimental boundary.

**P21.2** VM count, API, publisher, broker and database capacity remain fixed.

Retain: The fixed components are essential to interpreting the worker-scaling result.

**P21.3** A separate traffic controller submits authenticated requests for three users and acknowledges pacing revisions; a scoped host operator injects faults and owns a detached restoration guardian.

Expand: Separate the traffic controller from the fault operator and explain the guardian's independence.

**P21.4** The controller has no Kubernetes authority.

Expand: Connect the authority boundary to the division of workload and infrastructure responsibilities.

**P21.5** Prometheus/Grafana observe the system, while persisted artifacts and task-specific logs establish completion and recovery evidence [5].

Expand: Explain which evidence metrics, stored artifacts and task logs each contribute.


### 5.1 Workload and verification

**P22.1** The redesigned workload has Alice, Bob and Charlie, ten jobs and 2,268 seeded time entries.

Retain: User, job and entry counts establish the workload's size.

**P22.2** Users follow a five-separate/one-consolidated request recipe with independent schedules.

Expand: Spell out the six-request cycle and connect export modes to task granularity.

**P22.3** Normal and burst profiles use thirty and three seconds per user.

Expand: Identify the stated seconds as intervals between each user's requests.

**P22.4** An independent oracle checks expected rows and clipped durations from fixture records, alongside SHA-256 (Secure Hash Algorithm, 256-bit) checksums.

Expand: Explain the oracle's role and why row/duration checks complement checksums.

**P22.5** Alice's annual consolidated browser download contained 738 verified rows [5].

Retain: The browser export is a concrete checked example of the same workload.

**P22.6** Timestamps use UTC (Coordinated Universal Time); the accompanying evidence index identifies archived runs and checksums.

Retain: Time convention and provenance signposting are useful without further elaboration.

**P23.1** Because rendering is short, rows-v1 adds min(18, 1 + 0.02 times output rows) seconds after actual CSV generation.

Expand: Explain why the delay was introduced and what resource occupancy it models.

**P23.2** Alice's annual file adds 15.76 seconds; Charlie's 284-row file adds 6.68 seconds.

Recast: Connect the examples to controlled differences in service time.

**P23.3** Rendering and modeled waiting are recorded separately, outside row locks.

Retain: Separate timing and lock boundaries are essential to interpreting the model.

**P23.4** Results describe controlled service-time concurrency and elasticity.

Recast: Make the experimental scope follow directly from the disclosed modeled waiting.

**P23.5** The earlier allocation comparison below uses a different two-second model and remains separately identified.

Merge: Identify the older model at the point where the scope of the current one is stated.


### 5.2 Independent recovery scenarios

**P24.1** Each scenario begins with one idle consumer and an empty queue.

Expand: Explain why the common idle baseline is established.

**P24.2** A guardian records the baseline, injects one fault and verifies restoration independently of the client terminal.

Retain: The guardian's lifecycle responsibilities are now introduced in Section 4.3.

**P24.3** Publisher and broker runs offer eight mixed requests two seconds apart under a thirty-second observation limit.

Retain: The request schedule and observation bound are concrete enough.

**P24.4** Success requires verified downloads, no unfinished/unpublished tasks, an empty queue and one consumer after cleanup.

Recast: Express the cleanup checks as success criteria tied to completed work and restored state.

**P24.5** Table 02 summarizes selected passing runs from December 6-7, 2026 [5].

Retain: The table signpost and dates establish exactly which evidence follows.

**P25.1** The publisher run isolates the dispatcher from a healthy broker; the broker run exercises the publisher's downstream retry path.

Expand: Explain the distinct causal path exercised by stopping the publisher versus stopping the broker.

**P25.2** Both preserve accepted state in PostgreSQL.

Expand: Connect preserved database state and eventual verified outputs to the reliability objective.

**P25.3** Guardian completion timestamps include verification and cleanup, so they measure more than service startup.

Retain: The timestamp qualification prevents a cleanup duration from becoming an unsupported recovery-time metric.

**P25.4** The worker scenario instead targets the commit-to-acknowledgement window, using a one-shot flag cleared in the result transaction.

Expand: Introduce the targeted failure window before explaining why its one-shot flag permits recovery.

**F04.1** Figure 04. Recorded target-task sequence on December 7.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**F04.2** Times are relative to result commit at 13:27:55.069 UTC.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**F04.3** Redelivery reused the saved artifact and produced a duplicate acknowledgement.

Recast: Name acknowledgement of the redelivery after finding the saved result.

**P26.1** The injected exit followed commit by about 0.077 seconds.

Retain: The commit-relative interval is clear and ties directly to the diagram.

**P26.2** Redelivered receipt occurred about 1.978 seconds after commit, followed by duplicate acknowledgement at 2.180 seconds.

Expand: Identify who acknowledges the redelivery and why it can do so without another committed result.

**P26.3** Logs correlate the same task across these events; persisted state shows one nonempty target result with the expected checksum.

Recast: Connect the task's log sequence to its persisted-result evidence.

**P26.4** This supports idempotent completion for the exercised failure window [5].

Merge: Place the limited reliability inference immediately after the evidence that supports it.


### 5.3 Automatic elasticity under changing demand

**P27.1** Two cloud sessions applied normal traffic, a sixty-second burst and a return to normal.

Recast: Connect the traffic phases to the previously described scaling loop.

**P27.2** Both observed one, two, three and four Ready workers followed by return to one.

Recast: State why the up-and-down sequence matters to the elasticity objective.

**P27.3** The first accepted 76 requests and verified 147 tasks; the second accepted 79 and verified 150.

Retain: Keep both session totals distinct and unchanged.

**P27.4** Admission continued while the system converged, producing different totals.

Expand: Explain how continued admission during convergence produces unequal totals.

**P27.5** These sessions establish functional elasticity under their recorded schedules [5].

Recast: Connect this experiment's purpose to the different role of the following controlled comparison.

**F05.1** Figure 05. Redesigned session beginning December 7 at 13:41 UTC.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**F05.2** Queue observations and desired/Ready worker samples show burst accumulation, capacity expansion, drainage and stabilized scale-in.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**F05.3** Shading marks the burst profile observation interval.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**P28.1** In the second session, sampled Ready capacity reached two at 48.3 seconds, three at 61.2 and four at 78.0 relative to the first sample; it returned to one at 212.5 seconds.

Retain: The concrete sampled transitions are readable and provide a check against the graph.

**P28.2** Figure 05 shows that backlog falls before all added capacity is removed.

Expand: Walk the reader through backlog growth, drainage and delayed scale-in as a connected sequence.

**P28.3** These are sampled observation times and include control-loop/readiness delay.

Retain: Sampling and readiness qualifications are necessary to interpret the transition times.

**P28.4** The number of provisioned VMs remained three.

Expand: Explain what the fixed VM count implies for the kind of scaling observed.


### 5.4 Earlier controlled worker-allocation comparison

**P29.1** The earlier two-node EC2 implementation provides nine controlled December 1 trials: three fixed-one, three fixed-two and three automatic one-to-two runs.

Expand: Explain why the earlier implementation adds relevant coverage and identify its separate environment.

**P29.2** Each used forty header-only tasks, ten separate-mode requests and a two-second modeled delay per task.

Retain: The task count, export mode and delay define the comparable workload.

**P29.3** Completion spans workload start to the final unique database result, excluding initial worker rollout and cleanup.

Retain: The measurement interval already specifies its start, end and exclusions.

**P29.4** All accepted trial artifacts verified [5].

Expand: Close the paragraph by stating the contribution of these earlier measurements to the report.

**F06.1** Figure 06. Earlier two-node implementation, three trials per condition, forty tasks and a two-second per-task delay.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**F06.2** Bars show mean completion; whiskers show observed minimum/maximum.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**F06.3** This workload differs from Figure 05.

Retain: Caption supplies figure identity, reading context or an essential evidence boundary.

**P30.1** Recomputed mean completion times are 88.87 seconds, 44.77 seconds and 53.11 seconds respectively.

Recast: Repeat the condition names beside the means so interpretation does not depend on a previous list.

**P30.2** Mean unique-task throughput is 0.450, 0.894 and 0.753 tasks/s.

Retain: The parallel condition order is now immediate and unambiguous.

**P30.3** The ratio of fixed-one to fixed-two mean duration is 1.985.

Expand: Translate the ratio into its practical meaning within the disclosed workload.

**P30.4** Delayed arrival of automatic capacity is consistent with its longer completion than preallocated two-worker capacity.

Expand: Explain the demand-detection and readiness stages behind delayed automatic capacity.

**P30.5** These small controlled trials support the concurrency comparison within that implementation and workload.

Recast: Keep the inference bounded and connect the small-sample variation to the plotted ranges.


### 5.5 Operational and measurement findings

**P31.1** Cloud deployment exposed a readiness sensitivity: a healthy RabbitMQ diagnostics command exceeded the default one-second probe timeout.

Expand: Establish operational observation as the paragraph's topic before describing its separate findings.

**P31.2** A five-second timeout allowed clean recovery.

Merge: Connect the timeout correction directly to the probe symptom it addresses.

**P31.3** Monitoring required Kubernetes-specific metric names and preservation of exporter pod labels.

Expand: Explain why metric names and labels matter for identifying measured workers.

**P31.4** Idle cAdvisor observations sometimes left too few points for a thirty-second CPU rate, so the dashboard uses a two-minute interval.

Retain: The rate-window change already has a concrete cause and action.

**P31.5** Missing measurements remain absent.

Merge: Give missing observations an interpretation consequence rather than a detached tautology.

**P31.6** Failed attempts and their corrections are retained with the evidence [5].

Retain: Preserved failures and corrections support the experiment's auditability.


### 6 Limitations and future investigation

**P32.1** This personal timesheet workload has short real rendering times.

Recast: Refer back to the established workload model instead of repeating its motivation from scratch.

**P32.2** The extra messaging and orchestration components make failure boundaries observable while adding operational cost.

Move: Connect operational responsibilities to the concluding assessment of practical applicability.

**P32.3** Synthetic histories, modeled waiting, limited traffic profiles and small trial counts bound the findings.

Retain: These are the concrete external-validity boundaries of the evidence.

**P32.4** The experiments establish selected process recovery and worker elasticity; representative processing throughput, resource efficiency and broader failure coverage need further evaluation.

Recast: State the supported findings and the next evaluation needs in a connected progression.

**P33.1** The infrastructure node remains a shared failure domain for database, broker, control plane and node-local storage.

Retain: The failure domain is concrete and connects to the deployment diagram.

**P33.2** Broker restart experiments retain its disk.

Expand: Explain why process restart can recover state while the node and disk remain available.

**P33.3** Node/disk loss and database failover were not exercised.

Expand: State the effect of node/storage loss on the otherwise replicated workers.

**P33.4** A database outage prevents safe acceptance of new exports, and outbox recovery depends on the accepted database state remaining available.

Expand: Connect database availability to both acceptance and completion boundaries.

**P33.5** The deployment's singletons therefore constrain availability independently of worker replication.

Recast: Derive the availability requirement from the shared-state dependencies.

**P34.1** Scaling other components introduces additional coordination.

Retain: This introduces component scaling at the appropriate future-work stage.

**P34.2** More API replicas increase database connections and require shared authentication configuration and client retry identity.

Expand: Explain why API replicas might be needed and how they create downstream connection pressure.

**P34.3** The publisher's row claims provide a starting mechanism for replication, with multi-replica recovery and ordering still needing validation.

Expand: Give a publisher bottleneck condition and connect it to the existing row-claim mechanism.

**P34.4** Queue replication or partitioning changes failure handling, routing and demand aggregation.

Expand: Connect queue changes to routing, demand metrics and the rest of the pipeline.

**P34.5** Result idempotency is implemented; a user-scoped request key could additionally reconcile client retries after a lost acceptance response.

Expand: Explain why a new client request has a different identity from a redelivered task before proposing request keys.

**P34.6** Dead-letter inspection and safe redrive also merit broader testing.

Move: Keep dead-letter investigation with queue handling, leaving client retry identity its own paragraph.

**P35.1** Larger artifacts could move to S3 (Simple Storage Service), with time-limited download access through presigned links [13].

Retain: Artifact size supplies a concrete motivation for considering object storage.

**P35.2** Completion would then span database and object-store operations, requiring checked output states, retry-safe object keys, orphan cleanup and retention.

Expand: Explain why moving files out of the database creates a new partial-completion problem.

**P35.3** A managed variant could combine the outbox with SQS (Simple Queue Service) and Lambda workers; its event-source integration also polls, batches and permits repeated processing [14].

Expand: Separate the managed worker alternative from storage and connect repeated processing to the existing invariant.

**P35.4** ECS (Elastic Container Service) with Fargate offers a container execution alternative with provider-managed compute infrastructure [15].

Expand: Give the alternatives a shared purpose in the proposed deployment comparison.

**P36.1** A useful future comparison would hold inputs and arrival schedules constant while measuring response/completion latency, cold starts, concurrency limits, resource utilization and operational responsibility.

Retain: Matched inputs and schedules are the right starting conditions for the proposed comparison.

**P36.2** Billing analysis would include compute, idle capacity, storage, requests, networking and monitoring.

Retain: The billing categories provide sufficient scope without unsupported price estimates.

**P36.3** Replica-seconds describe allocation; translating them into charges requires each platform's actual pricing model.

Expand: Explain why pod allocation and provisioned VM capacity must both be considered.

**P36.4** The present experiments provide no measured managed-service cost comparison.

Recast: End with what the proposed study would add to the existing findings.


### 7 Conclusion

**P37.1** The project implemented an event-driven document-generation system and evaluated its reliability and scalability through explicit boundaries and recorded cloud behavior.

Retain: The conclusion returns directly to the report's central themes.

**P37.2** Atomic acceptance preserved work during publisher/broker interruptions, while commit-before-acknowledgement and idempotent persistence protected completion through the exercised worker crash.

Expand: Separate durable dispatch from safe completion so their contributions to reliability remain clear.

**P37.3** Queue-driven reconciliation expanded and reduced worker capacity within a fixed cluster.

Recast: Connect worker elasticity to the reliable processing foundation established earlier.

**P37.4** These findings provide an evidence-backed basis for further availability, performance and deployment-cost investigation.

Recast: Synthesize the evidence and scope before naming the future investigations.

## Coverage and verification

Reviewed 188 original body, abstract and caption sentences across all 37 prose paragraphs. Decisions: expand 77, merge 8, move 5, recast 31, retain 67.

Headings, figure order, table values and citation order remain consistent with the accepted narrative. Revised claims were checked against the retained mechanism and evidence sources. The revised body, abstract and captions total 4,102 words, compared with 2,708 in the baseline. It contains 44 prose paragraphs after separating mixed topics.

The twelve-page Word/PDF edition was rendered and every page visually inspected. After the final prose refinements, pages 3 and 4 were inspected again; the other ten final page images are byte-identical to the inspected version. All six figures and both tables remain readable and intact. The PDF audit confirms that every canonical prose passage appears in the rendered output, all fifteen reference links remain present, and the typography follows the accepted rules. No new measurements or cloud experiments were introduced. The original nine-page deliverables were checked against their saved hashes and remain unchanged.

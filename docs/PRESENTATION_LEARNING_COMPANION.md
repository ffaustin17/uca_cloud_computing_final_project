# Understanding the document generation presentation

This companion follows the current 32-slide presentation. Its purpose is to help you reconstruct the reasoning yourself: what problem exists at each stage, what each box actually does, and why the next change follows. The expanded explanations are intentionally longer than the presentation narration. Read a section, look at its slide, then explain the picture aloud using your own wording.

Each section starts with a **TL;DR**, walks through the diagram, and provides a conversational **Talk it through** explanation. **Make it click** gives you a concrete connection to remember. **Carry forward** explains why the next slide belongs there. You can pause after any section and ask yourself: what changed, why did it help, and what responsibility did it introduce?

Our running example is Jordan, who records hours for two employers and wants separate timesheets. The example is fictional; the numerical experiment later uses the recorded forty-task workload. Slides 2–11 develop the general design, 12–19 explain the actual prototype and evidence, and 20–30 explore production choices. The prototype already has a dead-letter path. Managed AWS replacements, object storage, client request idempotency and automated retention policies are further design choices.

Keep the [presentation record](../tools/presentation/CONCISE_DECK.md) nearby for the saved deck and the shorter [narration transcript](../tools/presentation/PRESENTATION_TRANSCRIPT.txt). Technical detail lives in the [system guide](SYSTEM_GUIDE.md), and measured values come from [the rehearsal results](LIVE_DEMO_RESULTS.md).

## Slide 1 A Look into Reliability and Elasticity in Event-Driven Document Generation Systems

**TL;DR:** We are studying how a document request can remain recoverable while processing capacity changes.

**Read the slide.** The title names the engineering topic. The timesheet application will supply an example you can follow, with inputs, a request and an output file. You can introduce the title without defining every component yet.

**Talk it through.** “Suppose an application has information saved for a user, and the user asks it to make a document. That sounds straightforward. But as the work gets slower or arrives in bursts, we need to decide how to keep the application responsive and how to make sure we can recover work after something stops. We will build up that design, use a working timesheet application to demonstrate it, and then discuss how we would operate something similar using managed cloud services.”

Reliability asks whether the workflow behaves correctly through the failures we plan for. In this project, that includes retaining dispatch intent during a broker outage and recovering a task after a worker exits. Elasticity asks whether allocated processing capacity can follow changing demand. The lab observes the worker count increasing and later decreasing as a burst moves through the system.

**Make it click.** Keep two questions in your head: “Will the requested work still have a recoverable outcome?” and “How much processing capacity should be active right now?” Those questions explain why the presentation has both failure tests and scaling tests.

**Carry forward:** Give the audience a familiar request before discussing how to engineer it.

## Slide 2 Month-end reports arrive together

**TL;DR:** A person records work, selects a reporting period and asks the application to turn that information into files.

**Read the slide.** Follow the three boxes from left to right: record work, select the relevant jobs and dates, then request timesheets. A “job” here means an employment relationship. Jordan might work for a campus office and a local business. Each job can have many recorded time entries.

**Talk it through.** “Jordan has been entering hours during the month. At reporting time, they select the employers and dates they need and ask the application to make the timesheets. The application's responsibility is to turn the selected information into the requested files. Other people may need the same service around the end of their reporting period, so the requests can arrive close together.”

The broader workload could be invoice generation, report rendering or exporting a large dataset. The common shape is saved business information becoming a generated artifact. An artifact is simply the output you keep or download, such as a CSV or PDF.

The useful distinction at this point is between input and output. The time entries already exist. The timesheet file still has to be generated from a selected set of those entries. That generation step is the work whose lifecycle we will design.

**Make it click.** Imagine ten users clicking Export during the same minute. You have ten requests for generation, even if the underlying records were entered over several weeks. Stored data can grow gradually while demand for generated files arrives in a burst.

**Carry forward:** Start with the simplest implementation that could satisfy one such request.

## Slide 3 Generate the file during the request

**TL;DR:** In the synchronous design, the API makes the file before finishing the browser's request.

**Read the slide.** The browser asks the API for an export. The API reads reporting inputs from the database and generates the file. The lower return path brings that finished file back to the browser. The original request remains open through the generation work.

**Talk it through.** “The application receives the request, loads the selected records, turns them into a CSV and returns the bytes. From the user's perspective, they click once and receive the finished file. If the work is small and predictable, this is a sensible design. We have a short path and very little coordination to manage.”

An API is the interface a program uses to ask another program to do something. Here, a server process receives HTTP requests from the browser. HTTP supplies a request and a corresponding response. A database is the service that stores and retrieves the application records. Generating the CSV means reading the relevant values, arranging them into rows and encoding those rows as file bytes.

“Synchronous” describes the relationship between this request and its completion: the response waits for the generation result. The server may handle several requests concurrently, depending on its implementation and available resources. Each export still occupies resources until its own work finishes.

**Make it click.** Think of this as asking at a counter and waiting there while the document is prepared. That can work very well when preparation is quick. The next question is how the same arrangement behaves with longer work or many simultaneous customers.

**Carry forward:** Introduce pressure on this design before introducing additional infrastructure.

## Slide 4 Longer work competes with interactive requests

**TL;DR:** Generation can consume the same finite capacity that serves ordinary application traffic.

**Read the slide.** Several requests converge on shared API capacity. Some request exports; another represents interactive work such as signing in or checking information. They depend on processes with finite CPU time, memory, connections and request-handling capacity.

**Talk it through.** “Suppose the files become more expensive to generate. Now several exports are running while somebody else wants to use an ordinary application feature. Those operations share capacity. If exports arrive faster than they finish, more work stays in flight and response times can grow. If a process stops, we also need a way to understand and recover the unfinished request. We would like generation to have its own capacity and a lifecycle we can track.”

CPU is the processor resource used to execute instructions. Memory holds active data. Database connections are channels through which processes issue queries. Any of these can become a limiting resource. For example, a large document may consume substantial memory even when its CPU use is moderate.

A disconnected browser adds uncertainty: the user may lose the response while server work continues. A stopped application process can lose work that existed only in its memory. These are reasons to make the work identifiable and recoverable independently of one browser connection.

**Make it click.** Increasing API replicas would also increase generation capacity in this design, because both responsibilities live together. Separating the responsibilities lets you change their capacity independently. That is the design move we make next.

**Carry forward:** Return a receipt and let another process complete the generation work.

## Slide 5 Accept the request and dispatch work to a queue

**TL;DR:** The first asynchronous design records work, sends a task message and lets a worker produce the file later.

**Read the slide.** The API performs two numbered actions: save the request in the database and publish a message to the queue. It then returns a receipt. The worker receives a task message and saves the result. The browser can use the receipt to follow progress.

**Talk it through.** “We are now separating acceptance from completion. The API records what the user wants and sends a notification that there is work to process. A worker receives that notification and generates the file. The browser gets an identifier it can use to check status and later download the result. The API's request can finish before generation finishes.”

A message is a small piece of data sent between components. In the implemented version it identifies a processing task. A queue is where messages wait for consumers. A worker is an application process that takes those tasks and performs generation. “Asynchronous” here means acceptance and eventual completion happen at different times in the workflow.

The database records business state: which request exists, what inputs it refers to and whether processing has completed. The queue lets workers discover work without the browser staying connected. Once these responsibilities are separate, processing can continue after the original HTTP exchange ends.

**Make it click.** Point to the API's two outgoing paths. One operation changes the database; another changes the broker. This is the first slide where both independent writes exist. The audience can now understand the failure window in the next slide.

**Carry forward:** Ask what happens if the process stops between those two actions.

## Slide 6 A failure can split the two writes

**TL;DR:** Independent database and broker operations can leave the system with only one half of the intended change.

**Read the slide.** The upper row saves first: the database commits, the process stops and the queue receives no task. The lower row publishes first: a message becomes available, the process stops and the corresponding database transaction has not committed.

**Talk it through.** “Suppose we save Jordan's request successfully. Immediately afterward, the API process stops before publishing its message. The request exists, but no worker receives a notification to process it. If we reverse the order, a worker may receive a notification before the request exists in committed database state. We have two systems making independent decisions about what has been saved. We need a way to keep the accepted request and the intention to dispatch it together.”

A transaction groups database changes into a single commit decision. If it commits, the grouped changes become committed together. If it rolls back, they do not become committed. That all-or-nothing property is called **atomicity**. A normal PostgreSQL transaction coordinates PostgreSQL changes. RabbitMQ has its own communication and persistence mechanisms, so a PostgreSQL rollback cannot take back a message already accepted by RabbitMQ.

This is why merely placing a “save” statement beside a “send” statement leaves a failure window. They can be adjacent in your source code while remaining separate operations across a network. Crashes, disconnections and uncertain replies can occur between them.

**Make it click.** In the upper row, look for the missing durable instruction to publish. The request itself survives, but dispatch has no independent recovery mechanism yet. The outbox will supply that instruction.

**Carry forward:** Move the promise to publish into the same database transaction as acceptance.

## Slide 7 Save the request and the promise to publish together

**TL;DR:** The API atomically saves both the accepted work and a durable record saying that its task notification needs publication.

**Read the slide.** The large boundary represents one database transaction. Inside it are the request, copied inputs, tasks and outbox records. The arrow to the receipt comes after that commit. The publisher will later dispatch the stored intent.

**Talk it through.** “For Jordan's export, we save everything needed to remember what was accepted. That includes the reporting inputs, the processing tasks and an outbox entry saying each task needs to be published. PostgreSQL commits those changes together. Once that succeeds, the API can return the receipt. If the broker is unavailable afterward, the saved publication intent remains available for a later attempt.”

The **outbox** is a database table used as a durable list of messages awaiting dispatch. **Durable** means stored so a replacement process can read it after a restart. PostgreSQL provides this through its configured persistent storage. In this prototype, a publication timestamp indicates successful dispatch; an unpublished entry remains eligible for retry according to its retry schedule.

The **input snapshot** is a saved copy of the selected data. Suppose Jordan requests a timesheet showing eight hours, then later corrects the live time entry to seven hours. A retry of the accepted export uses its original eight-hour input copy. A later export request can capture the corrected data. That gives each request a stable meaning.

Suppose separate-mode request R17 selects two employers. It creates tasks T41 and T42, with an outbox intent for each. Those are teaching labels; the actual application uses UUID identifiers. One request can therefore lead to several files and several independently delivered tasks.

**Make it click.** A process restart can inspect the saved rows and determine what still needs dispatch. Recovery starts from committed records instead of depending on what the API process remembers.

**Carry forward:** Introduce the process that reads and fulfills those saved dispatch promises.

## Slide 8 A publisher keeps dispatch moving

**TL;DR:** The publisher retries committed dispatch intent and records success after the broker confirms publication.

**Read the slide.** Follow three stages: read an eligible outbox row, publish and receive confirmation, then save publication state. The marked gap sits between broker confirmation and the final database update.

**Talk it through.** “The publisher finds T41's pending outbox entry and sends T41's identifier to RabbitMQ. If the broker confirms acceptance, the publisher records the publication timestamp. If the broker is down, the entry remains pending and the publisher tries again later. This process can restart and continue from the database, independently of the browser request.”

**Backoff** means leaving time between unsuccessful attempts. It avoids hammering an unavailable dependency. The implementation persists the next eligible attempt time and adds a little random variation, called jitter, so retries do not all fall into the same rhythm.

There are two places where uncertainty matters. The broker may accept a message but its confirmation may fail to reach the publisher. Or the publisher may receive confirmation and stop before its database update commits. In both cases, the durable outbox state can still say “unpublished,” so a restart can publish T41 again.

That repeat is the reason stable task identity matters. Both messages refer to T41. Downstream processing can recognize that they belong to the same piece of work. A publisher confirmation tells us about broker acceptance; completion of the file will be recorded by the worker later.

**Make it click.** Imagine sending a registered parcel, then losing your local note that it was handed over. Your uncertainty concerns whether to send again. The software handles that uncertainty through retry plus stable identity and guarded completion.

**Carry forward:** Explain where dispatched messages wait and how several workers share them.

## Slide 9 The queue buffers work for independent consumers

**TL;DR:** A queue holds outstanding task notifications while workers process them at their available capacity.

**Read the slide.** A publisher sends task notifications into one queue. Two workers consume from that queue. The outgoing branches represent distribution of tasks among available consumers.

**Talk it through.** “Suppose a burst creates forty tasks. The publisher can dispatch those tasks while workers make progress at their own pace. The queue holds the outstanding notifications. One worker can process T41 while another processes T42. This lets us increase the number of consumers without increasing the number of API processes.”

The **broker** is the messaging server; the **queue** is a named collection of messages managed by that server. RabbitMQ is the broker in the prototype. A **consumer** is a process receiving messages; our consumers are document-generation workers.

Once RabbitMQ delivers a task to a worker, it tracks the delivery as unacknowledged until the worker acknowledges it. A ready message is waiting to be delivered. An unacknowledged message is already assigned to a consumer and still outstanding from the broker's perspective. Both contribute to the lab's demand signal.

The prototype sets **prefetch one**, which permits one outstanding unacknowledged delivery per consumer. That makes the relationship between active worker count and concurrent tasks easy to observe. Queueing absorbs temporary differences between arrival and processing rates. Sustained arrivals above processing capacity still produce a growing backlog, so age, depth and downstream headroom matter.

Broker durability also depends on configuration. A durable queue keeps its definition across a broker restart. Persistent messages ask the broker to retain the message data durably, and publisher confirms report acceptance under the queue's rules. In this lab, the broker's storage resides on the infrastructure node's persistent disk.

**Make it click.** The outbox answers “what still needs publication?” The queue answers “what delivery work is still outstanding?” Each covers a different stage of the same request.

**Carry forward:** Decide when the worker can safely tell the broker that a delivery is handled.

## Slide 10 Commit the result before acknowledging delivery

**TL;DR:** Persist completion first, then ACK; use task identity and a guarded transaction to handle repeated delivery safely.

**Read the slide.** The worker generates from saved inputs, commits file bytes and completed status together, and then acknowledges the delivery. The crash example sits after commit and before ACK.

**Talk it through.** “The worker receives T41 and loads its saved inputs. It generates the CSV, then commits that file and T41's completed state in one transaction. After commit it sends an acknowledgement, or ACK, to RabbitMQ. If it stops in that final gap, RabbitMQ can redeliver T41 when it detects the lost consumer connection. The replacement checks the database, finds the committed result and acknowledges the delivery.”

An **ACK** tells the broker that this delivery has been handled and can be retired. The result's durable home is PostgreSQL. Receiving a message and completing its business operation happen at separate moments, so the acknowledgement follows the application's successful persistence decision.

The worker also handles concurrent duplicates. Two workers could both begin generation for T41. Before saving a final result, each must lock and recheck T41's row. The first transaction saves completion. The second later sees that completion and uses the existing result. The result table's primary key is the task ID, reinforcing one saved result per task. The generation work happens outside the long-held row lock, keeping that transaction boundary short.

This property is called **idempotent persistence**: repeating processing for the same task preserves one authoritative saved outcome. Acknowledging before saving would allow a crash to retire the delivery while leaving no result to retrieve.

Together, this is **at-least-once delivery with idempotent persistence**: recovery may deliver the same task again, and the application uses its saved identity and state to preserve one result.

**Make it click.** Ask, “After the crash, what durable evidence lets the replacement decide?” The answer is T41's committed completed state and result. The replacement can act from that evidence even after the first worker's memory disappears.

**Carry forward:** Assemble acceptance, dispatch and completion into one complete system picture.

## Slide 11 The responsibilities form one durable pipeline

**TL;DR:** The database connects accepted intent and completed results, while the broker coordinates task delivery between publisher and workers.

**Read the slide.** The upper path handles the browser's HTTP requests through the API. The lower path dispatches task IDs through the publisher and broker to workers. The database connects both paths. The database-to-publisher arrow represents the publisher reading committed intent; the worker-to-database arrow represents input access and result persistence.

**Talk it through.** “We can now trace Jordan's whole export. The API commits the selected inputs and task records and returns a request identifier. The publisher discovers the corresponding outbox entries and publishes their task IDs. Workers receive those IDs, load the saved inputs and commit the files. The browser checks the request through the API and downloads each owned result when it becomes available.”

The broker message is a notification identifying work. A worker uses that identity to locate its request, owner and snapshot in PostgreSQL. This keeps the message small and ties retries to the same accepted inputs. A request can have two tasks, so its progress can be one completed out of two while the other is still running.

The API checks ownership for user-facing operations. Background processing uses internal service credentials to act on already accepted tasks. That accepted work can finish after the browser signs out or its access token expires. Later status and download requests still require the user to authenticate.

**Make it click.** Reconstruct the pipeline from responsibilities: someone accepts the work, someone dispatches it, something holds deliveries, someone generates the result, and persistent records let every stage recover. Product names come next.

**Carry forward:** Map this generic arrangement to the concrete technologies in the prototype.

## Slide 12 Timesheet Lab maps the roles to concrete services

**TL;DR:** The boxes from the general design now have technology names, while their responsibilities stay the same.

**Read the slide.** React supplies the browser interface, FastAPI handles application requests, PostgreSQL stores accepted state and results, RabbitMQ delivers task messages, and separate publisher and worker processes perform dispatch and generation.

**Talk it through.** “We can now take the roles we just explained and point to actual running software. React gives the user the forms and progress view. FastAPI receives the requests and applies the application's rules. PostgreSQL holds requests, copied inputs and results. RabbitMQ handles task delivery. Our publisher and workers are Python processes using the same backend package, each started in its own role.”

A **package** is shared code and dependencies. A **process** is a running instance of a program. Sharing one backend package means the API, publisher and worker can reuse models and configuration. Starting them separately lets them restart and scale separately. Nginx serves the built frontend files to the browser; the React interface then makes API calls as the user works.

The diagram's arrows represent communication: HTTP between browser and API, database queries over database connections, and AMQP message traffic through RabbitMQ. AMQP is the messaging protocol used by the lab's publisher and consumers. These components can communicate over a network even when their boxes look adjacent on a slide.

The small CSV format makes it practical to inspect every result and focus on failure windows. The architecture is the subject of the experiment, and the application supplies a tractable workload for it.

**Make it click.** Cover the product names and explain the roles. Then uncover them and map each one back. That gives you a way to discuss another technology stack later without losing the underlying design.

**Carry forward:** Show where these running processes actually live.

## Slide 13 The implementation runs on two EC2 VMs

**TL;DR:** Two fixed virtual machines host one K3s cluster, with shared services on infrastructure and worker pods on compute.

**Read the slide.** The large boundary is the K3s cluster. The two inner boundaries are the EC2 virtual machines. The worker boxes inside compute are pods. The diagram shows one Availability Zone, with PostgreSQL and RabbitMQ data on the infrastructure node's persistent disk.

**Talk it through.** “An EC2 instance is a virtual machine running Ubuntu. K3s gives us Kubernetes across these two machines. Kubernetes runs the application components in pods and maintains their desired counts. Shared services live on the infrastructure VM; generation workers live on the compute VM. When the lab adds another worker, it places another worker pod on that existing compute machine.”

A **container image** packages application code and its runtime dependencies. Docker builds our images. **containerd** runs the containers on the nodes. A **pod** is Kubernetes' scheduling unit containing the application container and its associated configuration. A **node** is a machine participating in the cluster. A **cluster** is the nodes and the Kubernetes control machinery managing workloads across them.

The **control plane** records which workloads should run and coordinates changes toward that desired state. That role lives on the infrastructure VM in this lab. PostgreSQL separately records the application's users, exports and results.

The persistent volumes point to directories on the infrastructure node's EBS-backed disk. If a database pod restarts and remounts that storage, its data remains. Losing access to the infrastructure node or disk affects the database, broker and other services concentrated there. That gives us a specific availability boundary for the later cloud discussion.

Private browser access uses an SSH tunnel from the laptop. Internal database and broker connections travel over the node/pod network. The deployed arrangement and prior checks are recorded in the project evidence; actual live use follows the startup and readiness procedure in [LIVE_DEMO.md](LIVE_DEMO.md).

**Make it click.** Point to the two worker pods, then the single compute VM surrounding them. Pod allocation changes inside a fixed hardware allocation in this experiment.

**Carry forward:** Follow an ordinary application request through this deployed arrangement.

## Slide 14 Follow one export from request to download

**TL;DR:** Establish what a successful user request looks like before testing failures.

**Read the slide.** Select owned jobs and reporting dates, request generation, observe progress, then download the finished CSV. This is the user's view of the deeper pipeline.

**Talk it through.** “I select the period and employers I want, then ask for the export. The API checks that those jobs belong to me, copies the relevant inputs and commits the request with its tasks and outbox entries. The receipt identifies the accepted request. The worker completes generation afterward, and the interface checks progress until the files are ready to download.”

For separate mode, Jordan's two selected employers produce two tasks and two files. Consolidated mode produces one task for a combined file. A selected employer with no entries can legitimately produce a header-only CSV: the output describes an empty selection successfully.

**What happens during the demonstration.** Use one prepared normal path: select inputs, submit, observe completion and open the downloaded file. The useful observation is the relationship between receipt, status and file availability. The browser polls the API, meaning it asks for updated status periodically. Internally, publisher and worker activity happens separately from those status requests.

The snapshot becomes important if live entries change after acceptance. The accepted task keeps its copied inputs. User ownership also continues to matter at retrieval: the API checks the authenticated user before returning status or file bytes.

**Make it click.** A receipt means the system has committed the work it accepted. A completed result means a worker has committed the file. Those are two observable stages with different responsibilities behind them.

**Carry forward:** Interrupt the system between those stages and verify the resulting state.

## Slide 15 Interrupt processing and check the durable outcome

**TL;DR:** The recovery scenario checks the exact failure windows the architecture was designed to tolerate.

**Read the slide.** The upper row follows a worker that exits after result commit and before ACK. The lower row follows three requests accepted while RabbitMQ is unavailable. Each row ends with durable result checks.

**Talk it through.** “First, we make a worker stop after it saves the result but before it acknowledges the message. When its consumer connection closes, RabbitMQ can redeliver the task. The restarted worker checks the database and finds the result. Next, we stop the broker and accept three exports. Their outbox entries remain pending. When we restore the broker, dispatch resumes and those tasks become files.”

The worker failure is deliberately **one-shot**. Its result transaction clears the test flag while saving completion, then the process exits. That lets the replacement recover the task without repeatedly hitting the same injected failure.

**What happens during the demonstration.** Run `Recovery` once using the existing operator helper. It performs both interruptions and verifies restoration. Watch for the worker restart/redelivery, one persisted result for the affected task, three durable pending intents during broker downtime, and three completed results afterward. The recorded scenario passed three times, with full durations around 31–32 seconds.

A **checksum** is a fingerprint calculated from file bytes. Comparing downloaded bytes with the stored SHA-256 checksum checks their integrity. Counting results against the expected task IDs checks which accepted tasks produced artifacts. Functional tests separately exercise the application's ownership, snapshot and CSV behavior.

**Make it click.** In each interruption, identify what survives: the worker test has a committed result; the broker test has committed publication intent. Recovery can proceed because the next process reads that durable evidence.

**Carry forward:** Having established recovery behavior, investigate how processing capacity follows demand.

## Slide 16 Queue demand changes the requested worker count

**TL;DR:** A feedback loop measures outstanding work, changes desired worker replicas and observes the workers draining that work.

**Read the slide.** RabbitMQ supplies the demand information. KEDA exposes the metric used by HPA. HPA updates the Deployment's desired count. Kubernetes maintains the pods. Those workers consume messages, changing the measured demand.

**Talk it through.** “Our rule uses ready plus unacknowledged messages as outstanding work. KEDA reads that information from RabbitMQ and supplies it to the Horizontal Pod Autoscaler. HPA requests a worker count, and Kubernetes runs that count through the worker Deployment. We target five messages per worker, with a minimum of one and a maximum of two.”

KEDA is Kubernetes Event-driven Autoscaling. HPA is Horizontal Pod Autoscaler; “horizontal” means changing the number of replicas. A Deployment describes the desired worker application and count. Kubernetes reconciles that desired state with what is actually running. A Ready pod has passed its readiness requirements and is available for its role.

For intuition, ten outstanding messages at a target of five suggest two workers. Thirty suggest six, but our configured maximum clamps the request to two. Actual controller behavior also depends on measurement timing, tolerance and recent recommendations.

The sixty-second downscale stabilization window uses recent recommendations to avoid removing capacity immediately when demand dips. When scaling down, workers also need time to finish in-flight work safely. KEDA reads the broker's HTTP metric directly in this lab. Prometheus collects observations, and Grafana displays them for us.

**Make it click.** Demand changes the worker count, and the worker count changes how quickly demand drains. That circular relationship is the feedback loop.

**Carry forward:** Use a controlled workload to compare fixed allocation with that feedback policy.

## Slide 17 Hold the burst constant and vary worker allocation

**TL;DR:** Change the allocation condition while holding the submitted work and per-worker limits constant.

**Read the slide.** The table fixes the task count, generation behavior, worker limits and correctness checks. The three conditions are fixed one, fixed two and automatic one-to-two allocation.

**Talk it through.** “Each request selects four empty jobs in separate mode. Ten requests therefore create forty tasks. Every task generates a header-only CSV and includes a disclosed two-second delay. We run each condition three times and check every downloaded artifact. That lets us compare the same workload under different worker allocations.”

An empty selected job still has a defined successful output. Using empty jobs keeps the document content small and repeatable. The delay creates controlled processing time so the experiment can expose waiting, concurrency and controller response. Per-worker limits remain equal; adding a worker adds another equally limited process.

The completion interval begins immediately before the first request is admitted and ends at the last unique task's database completion timestamp. It therefore includes admission, publication, queueing and generation. Initial rollout and final cleanup belong to the scenario's broader runtime.

**What happens during the demonstration.** Start `Scaling` once at the beginning of this slide. Let it run while explaining this method and the following recorded results. Return to actual verification on slide 19. Avoid sending extra browser exports into the same demonstration queue during the comparison.

This live action runs the automatic condition. The chart also includes the recorded fixed-one and fixed-two trials.

**Make it click.** One request and one task are different counting units. Ten requests times four selected jobs creates the forty generation tasks used in the measurement. Keep that multiplication clear when explaining the chart.

**Carry forward:** Read the measured completion times in light of this workload.

## Slide 18 Two consumers completed this burst sooner

**TL;DR:** Two workers overlapped the controlled waits; automatic allocation added capacity after starting with one.

**Read the slide.** The vertical axis measures completion seconds. Each category has three trial dots and a diamond for the arithmetic mean. Small horizontal offsets separate the markers visually. The right panel reports mean completion and mean task throughput.

**Talk it through.** “One worker completed the burst in an average of 88.87 seconds. Two workers averaged 44.77 seconds, and automatic allocation averaged 53.11 seconds. With two workers, two tasks can make progress at once. Automatic allocation begins with one and takes time to bring in another, so it completes later than fixed two in these trials.”

There are forty two-second waits. One worker processes roughly eighty seconds of configured waiting in sequence, plus the surrounding work. Two workers can overlap pairs of waits, giving roughly forty seconds of configured waiting on the critical path when both are active. That helps explain the recorded results without treating the idealized arithmetic as the full measured interval.

**Throughput** is completed tasks per second over the chosen interval. Each run uses forty divided by its completion seconds; the reported values average those run-level rates. The displayed means are 0.450, 0.894 and 0.753 tasks per second. Three repetitions show the small observed variation under these conditions.

This workload demonstrates concurrency and allocation response. A real generation workload may spend more time on CPU, database reads or file transfer. Its limiting resource determines how additional workers help. Representative work and resource measurements are therefore the next evaluation step.

**Make it click.** The queue does not make each individual two-second wait finish sooner. A second worker lets a different task's wait happen at the same time, reducing the time needed to finish the entire burst.

**Carry forward:** Verify both finished outputs and the later release of extra capacity.

## Slide 19 The burst ends and capacity returns to one worker

**TL;DR:** Elasticity includes returning to baseline after the burst, alongside completing its files correctly.

**Read the slide.** The step diagram shows the observed sequence: one Ready worker before demand, two during the burst and one after stabilization. It depicts the sequence of allocation stages rather than exact time spacing.

**Talk it through.** “We now return to the scenario that has been running. We check that all forty files passed verification, the backlog drained and the observed Ready worker count returned to one. Generation can finish before scale-in, because the controller holds recent higher recommendations during stabilization. The full scenario also waits for those checks and restores the baseline.”

The recorded automatic trials completed their tasks in about fifty-three seconds on average. The full helpers took 110.60–112.93 seconds, including setup, checks, scale-in and restoration. Those durations describe different endpoints. The completion measurement stops when the last unique task completes. The demonstration continues until the lab is ready for another clean run.

**What happens during the demonstration.** Wait for the actual `Scaling` outcome and restoration, then inspect `Status`. Look for one worker, no temporary test delay or lab autoscaler, and no unfinished tasks or pending outbox work. The helper uses isolated test data, so its requests may belong to a different application account from the one used in the manual browser walkthrough.

All three recorded automatic rehearsals observed one, two, then one Ready workers. This connects the control rule to actual available capacity and completed artifacts.

**Make it click.** A desired count is a controller request. Ready workers are the capacity that became available. Following both helps explain whether the system acted on its scaling decision.

**Carry forward:** Broaden from the implemented lab to production storage and operating choices.

## Slide 20 Large files can move into object storage

**TL;DR:** Larger outputs can live in S3 while the database retains ownership, completion state and a reference to the chosen object.

**Read the slide.** Upload and verify an object, commit the metadata identifying that output, then authorize user access. The lower caption introduces recovery for uploads that never acquire a committed completion record.

**Talk it through.** “Our small CSV bytes fit inside the same database transaction as completion. Suppose we start making large PDFs or archives, keep them for a long time, or receive many downloads. We can consider S3 for the output bytes. A bucket contains objects, and an object key identifies a stored item. The database keeps the task's owner, status, checksum and selected object reference.”

This changes the completion boundary. The worker uploads first and verifies the object before committing the completed database record. A crash after upload can leave an orphan: stored bytes with no committed result pointing to them. A reconciliation process finds those objects after a safe interval.

A concrete proposed design can give each generation attempt a unique object key under the task's prefix. The guarded completion transaction chooses one winning reference, and abandoned attempts become cleanup candidates. That preserves a stable task result while accounting for concurrent attempts and partially completed work.

The API checks ownership before issuing a [presigned download URL](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html). That URL grants access for a limited time, so it must be handled as a credential by whoever receives it. Private storage permissions, encrypted transfer and appropriate encryption at rest protect the output. Storage, requests, transfer and retention choices all contribute to cost.

The saved input snapshot still preserves what to generate. Moving output bytes changes how the finished document is stored and served.

**Make it click.** A database result row can point to a file rather than contain it. You gain storage/serving flexibility and take responsibility for the gap between storing bytes and committing their reference.

**Carry forward:** Choose the execution environment for the workers performing that work.

## Slide 21 Choose worker execution around the workload

**TL;DR:** Choose how workers run and how they receive tasks based on workload shape and operating needs.

**Read the slide.** The upper path pairs Amazon MQ for RabbitMQ with a worker service on ECS/Fargate. The lower path pairs SQS with Lambda through an event source mapping. The arrows label subscription delivery and polling.

**Talk it through.** “If work is steady, long-running or depends on custom software, a managed container worker service may fit. ECS manages container tasks and services; Fargate supplies managed compute for those tasks. If work is intermittent and fits the selected function execution limits, Lambda with SQS is another option. We evaluate duration, dependencies, startup behavior and total concurrency alongside operating cost.”

In the RabbitMQ path, a worker opens a connection and subscribes to deliveries. The broker pushes messages over that established connection as permitted by consumer flow control. Amazon MQ is AWS's managed broker offering for supported engines, including RabbitMQ.

In the SQS/Lambda path, [Lambda's event source mapping](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html) polls SQS and invokes the function with messages, potentially in a batch. Successful processing allows deletion; unsuccessful processing can lead to another attempt. Repeated delivery is part of the design, so the function still needs a stable identity and safe persistence. Batch failure handling should preserve successfully completed items when another item fails.

Container workers can also poll SQS. The execution environment and delivery integration are choices we combine. A service that can launch many workers quickly still needs a concurrency budget that its database and other dependencies can handle.

**Make it click.** Reuse the responsibilities from slide 11. Whatever runs the worker must load accepted inputs, generate the artifact, persist completion and report successful handling according to its delivery integration.

**Carry forward:** Look beyond workers at capacity for incoming application requests.

## Slide 22 API replicas handle more interactive traffic

**TL;DR:** Multiple API processes can share incoming traffic when they use consistent identity rules and shared authoritative state.

**Read the slide.** An Application Load Balancer sends requests to API replicas. Those replicas use the shared database. The ECS/Fargate or EKS label identifies possible AWS hosting choices for the API containers.

**Talk it through.** “Suppose many users are signing in, editing records, requesting exports or checking status. We may need more serving capacity or another healthy API instance when one fails. A load balancer can distribute requests across API replicas. Each replica has to authenticate the user consistently and work against the same committed application state.”

A **replica** is another running copy of the same application role. **Stateless API processes** keep durable business state outside any one process, so a later request can reach a different replica. For example, Jordan can request R17 through replica one and check R17's status through replica two. Both find the same request in PostgreSQL.

Amazon EKS provides managed Kubernetes. It is a possible fit when Kubernetes capabilities and an operating model built around them are useful. ECS/Fargate offers a managed container path with a different orchestration model. Both choices still require application identity, deployment and capacity decisions.

More API replicas can create more database connections and admit exports faster. An **admission limit** controls how much new work the service accepts, based on its capacity or policy. A limit on request size can also prevent one export from consuming disproportionate resources.

**Make it click.** The load balancer spreads requests; the database maintains shared business truth. Their responsibilities meet at every accepted request. API scaling is effective when the database and dispatch path can support the resulting traffic.

**Carry forward:** Examine what happens if accepted work accumulates before publication.

## Slide 23 Publisher replicas reduce dispatch delay

**TL;DR:** Add publisher capacity when dispatch itself falls behind, while coordinating which replica owns each publication attempt.

**Read the slide.** Several publishers take work from the same outbox and publish to the same broker. The shared claim mechanism sits at the database boundary. Pending-intent age helps identify delayed dispatch.

**Talk it through.** “Suppose the API accepts work quickly and workers are available, but tasks sit unpublished in the outbox. The publisher may have become the constrained stage. We can consider another publisher, provided the replicas coordinate so they work on different eligible rows. We would look at the age of pending intent, publication throughput and confirmation latency before making that change.”

The prototype selects a due unpublished row with `FOR UPDATE SKIP LOCKED`. “For update” locks the selected row during the transaction. “Skip locked” lets another publisher move past a row already being handled. The current transaction holds that row lock through a bounded broker publication call and records the outcome before releasing it.

If the database connection ends, the transaction's locks are released and uncommitted changes roll back. Another process can later select the row. A message may already have reached the broker during that attempt, so stable identity and the worker's guarded result commit continue to matter.

Adding publishers helps when dispatch capacity is the issue. If the broker is unavailable or confirmations are slow because the broker is overloaded, more publishers can increase pressure. Parallel dispatch also requires an ordering policy: independent reports may be flexible, while business operations with sequencing requirements need coordinated routing.

**Make it click.** Picture two people fulfilling rows from one shared list, with a temporary lock on the row each is handling. Progress depends on useful independent claims and a destination able to receive their messages.

**Carry forward:** Consider the broker and queue path when it becomes the constrained stage.

## Slide 24 Queue partitions distribute a constrained backlog

**TL;DR:** Partitioning spreads delivery traffic, with routing and ordering rules determining which tasks go where.

**Read the slide.** A routing decision sends tasks to one of three queues. Each queue has an assigned pool of consumers. Here, “consumer group” means the workers assigned to that queue.

**Talk it through.** “If the queue keeps growing, we first identify why. Workers may be slow, a database dependency may be constrained, or the broker's storage, network or queue leader may limit dispatch. When the queue path itself is the bottleneck, we can partition tasks across queues and processing pools. We then have to decide how to route tasks and which operations need to remain in order.”

A **partition** is a portion of the workload assigned to a particular queue or processing path. For example, a proposed routing rule could consistently send one customer's tasks to the same partition. That gives a place to enforce ordering for that customer's work. Changing the partition count later needs a plan for old backlog and new routing.

**Replication** maintains copies for resilience. [RabbitMQ quorum queues](https://www.rabbitmq.com/docs/4.2/quorum-queues) use replicated state and majority agreement. That protects the queue's availability under supported member failures. Partitioning distributes work across different queues; replicas of one queue still coordinate that queue's state.

SQS manages much of the queue infrastructure for us, while Amazon MQ offers a managed broker path that can preserve RabbitMQ protocol behavior. Service-specific throughput and ordering rules guide the design we choose. More delivery capacity also requires enough consumers and database headroom to use it.

**Make it click.** If every worker is blocked on the same slow database query, spreading messages across three queues leaves that shared wait in place. Find the limiting stage before choosing the scaling mechanism.

**Carry forward:** Plan what happens to individual tasks that keep failing even when the system has capacity.

## Slide 25 Repeated failures need a recovery path

**TL;DR:** Bounded retries handle temporary failures; a dead-letter path isolates work that needs investigation and a deliberate recovery decision.

**Read the slide.** Work moves through processing attempts and a bounded retry policy. Repeated failure reaches a dead-letter queue. Inspection and correction precede controlled redrive to the work queue.

**Talk it through.** “A temporary connection failure may clear on another attempt. A permanently invalid task can keep failing until somebody corrects the cause. We give retries a limit and backoff, then move repeatedly failing work into a dead-letter queue where it can be investigated. Once the issue is understood, we can choose how to retry or resolve that task.”

**Dead-letter queue**, abbreviated DLQ, means a separate queue for messages removed from the normal processing path under a defined failure policy. **Redrive** means moving selected messages back toward processing. Both need operational ownership, monitoring and retained task identity.

The prototype uses a generation-attempt threshold of three. It can persist a failed task state and negatively acknowledge the delivery without requeueing it, causing dead-letter routing. Malformed messages and certain terminal task conditions also take a rejection path. Database unavailability follows a recovery path that retains unacknowledged work.

For a task already marked failed, an explicit recovery procedure would need to define its allowed state, attempt policy and identity before redrive. The current application has no user-facing retry button. Replaying the broker message alone does not perform those application state changes.

**Make it click.** A DLQ preserves failed work for attention and keeps it from repeatedly consuming the normal path. Recovery includes fixing the reason for failure and checking application state before processing resumes.

**Carry forward:** Examine failure of the database holding those authoritative task records.

## Slide 26 Database availability supports the whole workflow

**TL;DR:** Database availability supports acceptance, dispatch decisions and completion; failover and restoration address different recovery needs.

**Read the slide.** The RDS PostgreSQL example has a primary in one Availability Zone and a standby in another. The right-hand actions describe application behavior during an outage: pause acceptance, retain uncommitted deliveries and reconnect safely.

**Talk it through.** “PostgreSQL holds the accepted inputs, the outbox and the completed results. If we cannot use that database, the API cannot commit a new acceptance, the publisher cannot read or mark its intent reliably, and workers cannot finalize results. The queue can retain delivery work while those database operations wait for recovery.”

An Availability Zone is an isolated location within an AWS Region. The illustrated [RDS Multi-AZ DB instance deployment](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZSingleStandby.html) maintains a synchronous standby in another zone, providing a failover partner. Applications still need to reconnect after a disruption. This specific standby serves the failover role; a read replica enters the capacity discussion on the next slide.

**Backups** preserve recoverable historical data. **Restoration** rebuilds usable data from a recovery point. Those help with problems such as accidental deletion or corruption as well as some infrastructure failures. A current replicated copy can reflect an unwanted change, so availability and historical recovery both need planning.

An uncertain commit is particularly important: a connection can fail after the database commits but before the application receives its reply. A replacement must inspect committed state or use the relevant idempotency mechanism to decide what happened.

**Make it click.** Choose an acceptable recovery time and acceptable data-loss window, then decide what infrastructure and application behavior support them. A managed database reduces operating work while the application still owns its acceptance and completion promises.

**Carry forward:** Consider the pressure on a healthy database as every surrounding role grows.

## Slide 27 Database capacity sets a shared concurrency budget

**TL;DR:** API, publisher and worker scaling all add demand to the same database, so their concurrency needs a shared budget.

**Read the slide.** Three process roles converge on the authoritative primary. A read replica receives asynchronous replication and can serve appropriate reads. Acceptance, outbox claims and completion remain on the primary transaction path.

**Talk it through.** “Suppose we add API replicas, publishers and workers. Each can issue queries and open connections. The combined workload may now overwhelm the database even though each application process looks healthy. We examine query cost, indexes, connection pools, storage throughput and lock contention, then decide how much concurrency the database can support.”

A **connection pool** reuses a bounded set of database connections. As an illustrative example, six process replicas each allowed ten connections can collectively request sixty connections. The actual total depends on every role's configuration. Increasing replica count therefore changes a database budget as well as application capacity.

**Lock contention** happens when transactions must wait for access to the same protected data. Shorter transactions and better query/index choices can improve progress before adding more concurrent callers.

An [RDS read replica](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.html) maintains a read-only copy updated asynchronously. It can offload reads whose application semantics tolerate lag. Some reporting or progress views may tolerate briefly older information. Authorization-sensitive decisions, publication claims and final result decisions need appropriately current authoritative state. Read/write routing becomes part of application design.

If write throughput becomes the limit, options include more suitable database capacity, smaller transactions or application partitioning. Splitting data also complicates operations that span those partitions, so that change follows a demonstrated workload need.

**Make it click.** A worker-count limit is also a protection for shared dependencies. The fastest safe processing rate is bounded by the slowest required stage of the workflow.

**Carry forward:** Handle a retry that can occur before task delivery: the browser losing its acceptance response.

## Slide 28 A client retry can reuse the original export request

**TL;DR:** A server-enforced idempotency key lets a repeated user action recover the original accepted request.

**Read the slide.** The client sends a key with the first request and reuses it for a retry. Any API replica consults the same atomic key/request record in the database and returns the original export identity when the inputs match.

**Talk it through.** “Suppose the API commits Jordan's export, but the response never reaches the browser. Jordan retries because they never saw the receipt. We can have the client reuse a key representing that same action. The server checks the key together with the authenticated owner and request inputs. A matching retry receives the original accepted request, so both attempts lead to the same export.”

The [idempotency key](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel_prevent_interaction_failure_idempotent.html) can be an opaque identifier created for one logical action. The browser keeps it while retrying that action. A deliberately new export gets a new key, allowing the user to request another result after changing inputs.

The server atomically associates the key, owner, request fingerprint and acceptance result. A **fingerprint** represents the meaningful inputs, with a defined normalization policy. If two replicas receive the same first attempt concurrently, database uniqueness and transaction handling must allow one accepted mapping and make the other retrieve it. The same key with different meaningful inputs produces a conflict under the proposed contract.

This protects the request identity. T41's worker-side result guard protects processing attempts associated with one task identity. Both can exist in the same workflow. The current prototype implements the worker result guard; client request keys are a proposed API extension.

**Make it click.** Picture a lost receipt followed by “please tell me the outcome of action K again.” The durable key record lets the server recognize which earlier action the client means.

**Carry forward:** Follow the temporary output and records that retries may leave behind.

## Slide 29 Temporary output needs a defined cleanup path

**TL;DR:** Normal exits clean local scratch data, while interrupted attempts need a safe recovery-and-cleanup sweep.

**Read the slide.** The upper row releases worker scratch space after success or failure. The lower row examines abandoned partial uploads and orphan objects against task state and age before cleanup.

**Talk it through.** “A larger generator might build intermediate images, unpack source files or assemble an archive in a temporary workspace. On an ordinary exit, the worker can clean that workspace. If the process is killed or the machine disappears, its normal cleanup code may never run. We therefore also need a way to recognize and sweep abandoned attempt data.”

Each attempt needs identifiable temporary paths or object keys. A sweeper can compare them with task state, ownership of an active attempt and a conservative grace period. Age alone can be misleading when legitimate tasks run for a long time. Cleanup needs to coordinate with active work and retries.

With S3, incomplete multipart uploads contain uploaded parts awaiting final completion; a [lifecycle rule can abort those](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpu-abort-incomplete-mpu-lifecycle-config.html) after a configured interval. A fully uploaded object with no committed result reference is a different recovery case: application reconciliation determines whether it can be reused or safely removed.

The proposed attempt-specific object keys from slide 20 help here. If the result transaction selects one winning key, other abandoned attempt keys can be recognized. The selected output remains available for the user's download retention period.

**Make it click.** Imagine a worker finishing ninety percent of an archive and then stopping. The next process must be able to decide what is active, what is useful for recovery and what is abandoned, using durable identity and state.

**Carry forward:** Define the longer lifetimes of completed files and retry records.

## Slide 30 Retention follows the lifetime of the work

**TL;DR:** Files, task identities and dispatch evidence have different useful lifetimes, and cleanup must preserve recovery behavior.

**Read the slide.** The upper row follows user-visible documents through a download retention window to expiry or archival. The lower row retains dispatch/idempotency records through retry and audit windows before a controlled purge.

**Talk it through.** “Once a document is complete, we decide how long the user can download it. At expiry, the API's status and metadata need to match that availability. Publication and idempotency records serve another purpose: they explain what was dispatched and help recognize retries. We retain the necessary identity and outcome information long enough for the recovery policy, then archive or remove it in bounded batches.”

A **retention policy** states how long a class of data remains available. It includes business needs, user expectations and recovery requirements. With object storage, [lifecycle rules can expire or archive objects](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html); application metadata must follow the chosen policy so the interface can explain the result's availability.

Late messages and DLQ redrive influence the lifetime of completion identities. If the file bytes expire, a compact terminal task record can still identify that task's finished outcome and expiry policy. That lets a later delivery be handled according to a deliberate rule. Client idempotency mappings likewise need a documented window during which the original request can be recovered.

Broker ACK retires an active delivery after successful handling. In the current lab, published outbox rows and completed results remain retained as evidence; these automated lifecycle policies are further design work.

**Make it click.** Cleanup is part of the workflow's correctness. Deleting old bytes and forgetting an operation's identity have different effects, so each needs its own timing and recovery policy.

**Carry forward:** Return to the central responsibilities that all these platform choices must preserve.

## Slide 31 Preserve the work contract as the platform grows

**TL;DR:** The main result is a set of recoverable work boundaries that remain relevant as storage and capacity choices change.

**Read the slide.** The three findings are durable acceptance, safe repeated delivery and bounded observable capacity. The next evaluation adds representative work and resource evidence.

**Talk it through.** “We began with an ordinary document request. Separating acceptance and processing introduced coordination responsibilities. We addressed dispatch intent with the outbox and publisher, handled repeated delivery through task identity and guarded completion, and demonstrated worker allocation following queue demand. The timesheet lab gives concrete evidence for those selected recovery and concurrency behaviors.”

The **work contract** is what a user and downstream components can rely on: accepted inputs remain identifiable, dispatch intent remains recoverable, and completed results have an authoritative saved state. Each technical choice should support that contract at a clearly defined boundary.

The recorded experiments show recovery after the selected worker/broker interruptions and a controlled comparison of one, two and automatic workers. The next evaluation uses representative generation and resource measurements. That would help answer how CPU, database load, file size and retention affect a production workload.

The AWS discussion broadens the choices while keeping those responsibilities connected. S3 changes artifact coordination, replica growth changes shared dependency budgets, and database availability changes how quickly accepted work can continue after disruption.

**Make it click.** Explain the conclusion without product names: “We saved the accepted work and its dispatch promise, made repeated attempts safe at completion, and adjusted processing capacity while checking the actual outcomes.” Then attach the implementation names as examples.

**Carry forward:** End the explanation and give the audience space to ask about the design.

## Slide 32 Thank you

**TL;DR:** The technical argument has finished; invite questions.

**Read the slide.** The title is “Thank you” and the subheader is “Questions are appreciated.” It gives the presentation a clear stopping point after the conclusion.

**Talk it through.** “Thank you. Questions are appreciated.” Pause and allow the audience to respond. You can leave the closing slide visible until a question benefits from a diagram or result chart.

If someone asks a broad question, locate it in the workflow: acceptance, dispatch, delivery, completion, capacity or recovery. Then answer by tracing the relevant state and failure window. For a worker crash question, return to slide 10 or 15. For the measured speed difference, use 17–18. For database failure, use 26. For client retries, use 28.

**Make it click.** You are comfortable with the talk when you can identify where a question belongs and reconstruct what the system knows at that point. The exact sentences can vary while the mechanism stays clear.

## Connect the whole story

Try explaining the complete presentation in a few connected statements:

“A user wants a file made from selected information. We can generate during the request while that work remains small and predictable. As workload and recovery needs grow, we separate acceptance from processing. That creates database-and-message coordination, so we persist the dispatch promise with the request and let a publisher fulfill it. Workers use stable task identities and commit results before acknowledging deliveries. We demonstrate those boundaries and worker allocation in one lab, then consider how storage, hosting, availability and capacity choices extend the design.”

Then choose any arrow in a diagram and explain three things: which process initiates the operation, which durable state changes, and what a replacement process would inspect if the original process stopped. That exercise develops the understanding needed to speak naturally.

## References for deeper questions

The repository sources describe this prototype and its observed results. The cloud service references explain the specific service behavior used in the further-considerations discussion.

| Slides | Useful references |
| --- | --- |
| 2–11 | [Presentation story](PRESENTATION_STORY.md), [architecture](ARCHITECTURE.md), [HTTP contract](../backend/src/timesheet_lab/api/API.md), [publisher contract](../backend/src/timesheet_lab/publisher/API.md), [worker contract](../backend/src/timesheet_lab/worker/API.md) |
| 8 and 10 | [Publisher implementation](../backend/src/timesheet_lab/publisher/main.py), [worker implementation](../backend/src/timesheet_lab/worker/main.py), [RabbitMQ acknowledgements and confirms](https://www.rabbitmq.com/docs/4.2/confirms) |
| 12–19 | [Live demo operations](LIVE_DEMO.md), [recorded rehearsal results](LIVE_DEMO_RESULTS.md), [system guide](SYSTEM_GUIDE.md) |
| 20 | [S3 presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html), [S3 pricing dimensions](https://aws.amazon.com/s3/pricing/) |
| 21–22 | [Lambda with SQS](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html), [ECS with Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html), [Amazon EKS](https://docs.aws.amazon.com/eks/latest/userguide/what-is-eks.html) |
| 24–25 | [RabbitMQ quorum queues](https://www.rabbitmq.com/docs/4.2/quorum-queues), [SQS dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html), [worker failure contract](../backend/src/timesheet_lab/worker/API.md) |
| 26–27 | [RDS Multi-AZ DB instance](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZSingleStandby.html), [RDS read replicas](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.html) |
| 28 | [AWS guidance on idempotent operations](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel_prevent_interaction_failure_idempotent.html) |
| 29–30 | [Abort incomplete multipart uploads](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpu-abort-incomplete-mpu-lifecycle-config.html), [S3 object lifecycle](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html) |

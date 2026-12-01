# From a document request to a reliable cloud workflow

This is the conceptual overview for the presentation and a comparison with the shared Google AI Mode discussion. Read it before the detailed [system guide](SYSTEM_GUIDE.md). It explains the same implemented system, starting with the decisions rather than the tool names.

**Presentation order:** begin with a recognizable month-end reporting scenario and the problems of burst demand and interrupted processing. Introduce the asynchronous solution, explain its failure mechanisms, then assemble the general pipeline. Next show the actual lab, demo and evidence. Broaden only afterward into AWS storage/execution/availability/scaling and dead-letter considerations, then conclude. The question below belongs after that scenario has been established. The latest [handoff](PRESENTATION_HANDOFF.md) and [saved submission sequence](../tools/presentation/CONCISE_DECK.md) supersede earlier question-first slide openings and presenter-route slides; this document remains conceptual reference.

The final deck first draws the simple synchronous system, then an initial asynchronous API/database/queue/worker system. That gives the audience the two independent writes before the dual-write explanation and outbox solution. The user removed slide caps in favor of diagrams with room to speak, requested conversational slide transcripts, and selected a final Thank you / Questions are appreciated slide. Explanations state behavior directly and introduce distinctions only when needed for the current point.

The four shared links were accessible and read on December 1, 2026. They expose the same conversation at different points: [first link](https://share.google/aimode/LipY2qhB6p5lNsmD6), [second link](https://share.google/aimode/L7XeUgVWbwN9clg5I), [third link](https://share.google/aimode/GhCzSa6bjcxnH4zen), [fourth link](https://share.google/aimode/pQhSWDK83yyJP3mzp). Their useful organizing idea is to start with a simple document download, identify where it becomes difficult, and introduce each mechanism to solve a specific problem. The discussion is conceptual input; repository code and recorded experiments determine claims about this prototype.

## 1. Why not generate the document and return it immediately?

You can. A request that reads a few rows, creates a tiny CSV and returns it can be a good implementation. Our actual CSV format alone does not require distributed infrastructure. The project deliberately uses a small application to study the more general problem of reliable background document generation.

The difficulty appears when work takes an unpredictable amount of time, arrives in bursts, or needs to survive the process serving the original request. An expensive report can compete with sign-in and ordinary interactive operations. A disconnected browser or timed-out proxy leaves the user uncertain even if server-side work continues. Adding API replicas also adds document-generation capacity whether or not that is the resource you meant to scale.

There is no universal two- or three-second threshold at which synchronous generation becomes wrong. Timeouts depend on the configured browser, proxy, gateway and server path. Synchronous generation is attractive when work is reliably short and bounded. Asynchronous generation becomes attractive when work needs its own capacity, durable status, retries or a lifecycle independent of one HTTP connection.

In our application, the browser asks to create an export with `POST /exports`. The API records the work and returns `202 Accepted` with identifiers. The browser later uses GET operations to read status and retrieve the result. HTTP methods express what the operation means; they do not determine whether generation must be synchronous. A GET request body is also a poor portable choice for submitting a document-generation specification.

The HTTP status alone does not guarantee durability or eventual completion. Our implementation provides the stronger application promise by committing the accepted inputs and work records **before** returning 202. See the [HTTP specification for 202](https://www.rfc-editor.org/rfc/rfc9110.html#name-202-accepted) and our [API contract](../backend/src/timesheet_lab/api/API.md).

## 2. If we return early, where does the unfinished work live?

It must outlive the API process. Starting a background thread and returning success would leave the accepted task dependent on that process staying alive.

Our API commits four related things in one PostgreSQL transaction: the export request, a snapshot of its inputs, one or more tasks, and an outbox intent for each task. A transaction means those changes become committed together. The **snapshot** is a saved copy of what the user requested, so an edit to a timesheet tomorrow cannot silently change an export accepted today. One request can create several tasks when the user wants separate files.

The **outbox** is the database's durable list of notifications still needing publication. It solves a specific gap: the API cannot atomically commit its PostgreSQL records and publish to a separate RabbitMQ server using an ordinary database transaction. If it committed first and then crashed before publishing, a request could exist without a notification. If it published first and its database work then failed, a worker could receive a notification for nonexistent work.

The API therefore saves the promise to publish beside the accepted work. A separate **publisher**, meaning a process whose responsibility is sending these notifications, reads committed outbox records and sends task identifiers to RabbitMQ. If RabbitMQ is unavailable, the intent remains in PostgreSQL for a later attempt.

This is a design choice rather than a requirement for every asynchronous application. Workers could claim tasks directly from a carefully designed database work table. That avoids a separate broker and the publication gap, while moving queueing, claim recovery, contention and monitoring responsibilities into database/application code. Our accepted project specifically studies a broker and transactional outbox.

## 3. What do the broker and workers add?

A **broker** is a server that receives messages and arranges their delivery. RabbitMQ holds the work notifications and distributes them to available consumers. A **worker** is the application process that performs the generation. Several workers compete for tasks from the same queue; each is not supposed to generate every document.

The running path is:

1. The user selects owned jobs and an export mode in the browser.
2. The API validates ownership and commits the request, immutable inputs, tasks and outbox intents.
3. The API returns 202; the browser can check status while processing continues independently.
4. The publisher sends a persistent task-ID message and waits for a broker confirmation before recording publication.
5. RabbitMQ delivers a message to a subscribed worker, which loads the saved inputs from PostgreSQL.
6. The worker creates CSV bytes and atomically commits the result plus completed task status.
7. Only then does it ACK, meaning acknowledge that RabbitMQ can consider this delivery handled.
8. The browser observes completion and downloads through the authenticated, ownership-checked API.

The diagrams in [guide chapters 3, 9–12](SYSTEM_GUIDE.md#overview) show these same steps at increasing detail. The distinction between acceptance, publication and completion is essential: a publisher confirmation means the broker accepted the message, not that a file exists.

Our worker uses RabbitMQ `basic_consume`: it subscribes, and RabbitMQ **pushes deliveries over that established connection**. Prefetch one limits each consumer to one unacknowledged delivery. This is different from an SQS consumer making ReceiveMessage long-poll requests. A container can use either model; its hosting format does not choose the messaging protocol. Lambda's SQS event source mapping also polls on the function's behalf. See [RabbitMQ consumers](https://www.rabbitmq.com/docs/4.2/consumers) and [AWS's SQS integration explanation](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html).

## 4. Does committing the result and then ACKing create another two-system gap?

Yes. The design arranges that gap so recovery can encounter a duplicate rather than silently lose unfinished work.

| Ordering and crash point | Consequence | Our rule |
| --- | --- | --- |
| ACK first; crash before saving the result | Broker may have removed the delivery although no committed file exists | Never acknowledge an uncommitted result |
| Commit result first; crash before ACK | Broker can redeliver a task that already has a result | Detect the completed task and acknowledge without another committed result |
| Publisher receives confirmation; crashes before recording publication | Outbox can publish the same task again | Worker must tolerate duplicate task IDs |

Duplicates are not automatically harmless. An early “already done?” check alone can race with another worker. Our worker checks again under a final row lock, uses task ID as the result table's primary key, and commits file bytes and completed status together. Repeated computation can still occur; one authoritative committed result per task is the property we enforce. A repeated POST from the browser can create a new request because the HTTP operation has no client idempotency key.

This reasoning also does not make arbitrary side effects safe. Sending an email or charging a card twice needs additional coordination or an idempotency facility from that external service. Writing to the same S3 object key alone does not resolve concurrent, nondeterministic generation and database completion. See the [worker contract](../backend/src/timesheet_lab/worker/API.md) and [guide chapter 11](SYSTEM_GUIDE.md#worker).

RabbitMQ requeues unacknowledged deliveries after detecting that their channel/connection closed; detection can take time. This is not the same mechanism as SQS's visibility timeout. Our generation-failure threshold of three is application configuration, not a universal RabbitMQ rule that the third delivery automatically enters a dead-letter queue. A **dead-letter queue** holds rejected messages for investigation; it does not repair them. See [RabbitMQ acknowledgement and recovery semantics](https://www.rabbitmq.com/docs/4.2/confirms).

## 5. How closely does the built system match the shared explanation?

| Concept from the discussion | Actual implementation | Assessment |
| --- | --- | --- |
| Accept early, complete later | 202 after PostgreSQL commit; frontend polls status | Direct match |
| Avoid database/message publication inconsistency | Transactional outbox and separate publisher | Direct match |
| Buffer work and process independently | RabbitMQ plus competing worker pods | Direct match |
| Save accepted inputs | Immutable snapshot captured by the API | Explicit additional correctness boundary |
| Commit before acknowledgement and tolerate duplicates | Result transaction, row locks, task-ID primary key, manual ACK | Direct match, with concrete concurrency protection |
| Generate PDF/ZIP and store in object storage | Generate small CSVs, store bytes in PostgreSQL, download through API | Deliberate simpler implementation |
| Change worker capacity independently | KEDA/HPA changes one–two consumer pods on one compute VM | Match at pod scale; no VM autoscaling |
| Managed, broadly available production deployment | Self-managed K3s, PostgreSQL and RabbitMQ on two EC2 nodes; private tunnels | Teaching lab with narrower availability and access scope |

PostgreSQL storage is defensible here: artifacts are small, and storing bytes beside task status gives a single atomic completion boundary. Large files or long retention would make database growth, backups and download traffic increasingly unattractive. “Never store generated documents in a relational database” is too absolute. For a larger document service, S3 would be a strong candidate, with explicit handling of upload/DB gaps, abandoned objects, retention and authorized access. S3 and presigned links are **alternatives**, not secretly present in our current deployment.

## 6. Which option would we choose under different conditions?

Choose by workload and operational responsibilities, not by treating a particular stack as compulsory.

| Decision | When an option fits | Cost or complexity it introduces |
| --- | --- | --- |
| Synchronous API generation | Predictably small, fast work; low concurrency; simplicity matters most | Interactive capacity and work execution remain coupled; failures/timeouts need a clear user experience |
| Asynchronous tasks | Slow/bursty work, retries, independent processing capacity and durable status matter | Status lifecycle, repeated delivery, cleanup and more operational components |
| Publisher alongside the API | Small deployment; a supervised relay can share the container lifecycle | Publication availability/scaling is coupled to API releases; request-local fire-and-forget is insufficient |
| Separate publisher, as built | Independent relay lifecycle and visible publication/recovery behavior | Another process to deploy, monitor and coordinate |
| Change-data-capture relay | Larger event pipelines justify consuming committed database changes | Replication/log permissions, offsets, schema evolution and connector operations; not free exactly-once delivery |
| PostgreSQL result bytes, as built | Small artifacts; convenient atomic result/status commit | Database storage, backup and serving load grow with retained files |
| S3 objects with DB metadata | Large PDFs/archives, many downloads, retention policies | Coordinate upload and DB state; secure downloads; remove orphaned/expired objects |
| Self-managed RabbitMQ, as built | Demonstrate AMQP/ACK behavior, retain control, use a portable lab | Own patching, credentials, persistence, monitoring and availability |
| Managed queue or broker | Reduce broker infrastructure work; choose SQS for suitable queue semantics or a managed RabbitMQ offering where AMQP compatibility matters | Service charges/constraints and application changes; still own idempotency, permissions, retry behavior and monitoring |
| Long-running containers | Steady work, custom binaries, controllable resource limits or long tasks | Maintain execution capacity and its orchestration; idle capacity may remain allocated |
| Functions | Intermittent event work fits the service's runtime, payload, concurrency and networking constraints | Startup variability, execution limits, packaging, service integrations and per-use pricing need evaluation |
| Browser polling, as built | Small app; simple reconnect/reload behavior | Repeated status requests and bounded update delay |
| SSE or WebSockets | Faster updates justify persistent connection handling; choose one-way SSE or bidirectional WebSockets as needed | Connection lifecycle, proxy behavior, reconnects and scale; notifications still need authoritative durable status |

Do not repeat fixed “15-minute function” or “1–3-second cold start” rules from a generic overview as universal current facts. Function limits depend on provider, execution mode, integration and current service behavior; cold-start timing depends on workload and configuration. The [current AWS timeout documentation](https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html) illustrates why those details must be checked before selecting a deployment mode. No alternative here has been deployed or priced as part of this comparison.

## 7. A useful opening for the presentation

“Suppose a user asks for a document. Returning the finished file directly is simple and can work well for small requests. But what happens when many requests arrive together, or a process crashes after accepting one? This project separates accepting the work from doing it. The API saves exactly what was requested; a publisher moves notifications to a queue; independent workers generate the files. The important part is what happens between those steps: we preserve accepted work during a broker outage, and commit a result before acknowledging delivery so a worker crash can be recovered safely. We then observe whether queue demand can change the number of workers.”

Use the timesheet UI to make that problem concrete, then reveal the logical pipeline before deployment logos. The recovery demo tests the reliability argument. The scaling demo tests the capacity-control argument. The repeated synthetic trials support those limited claims; they do not establish real PDF throughput, five-thousand-user capacity, CPU efficiency, high availability or dollar savings.

For the existing slide structure, use this framing around S02/S05, introduce each failure gap in S07–S13, and use the decision table to support S27 and the alternatives appendices. The [presentation handoff](PRESENTATION_HANDOFF.md) records the revised narrative requirements. This documentation review does not itself modify the saved 43-slide deck; its current editing/export record is [here](../tools/presentation/README.md).

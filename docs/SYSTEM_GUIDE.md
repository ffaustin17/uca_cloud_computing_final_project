# Understanding Timesheet Lab from the application to the cloud

Current rebuild direction, December 3, 2026: use Docker Compose locally and AWS EC2/K3s for Kubernetes/KEDA acceptance. The user excluded further VirtualBox setup. Older VirtualBox examples in this study guide are historical explanations; they are not setup tasks for the rebuild. Follow [DEMO_REBUILD_PLAN.md](DEMO_REBUILD_PLAN.md) for execution.

This is the engineering and study guide for **A Look into Reliability and Elasticity in Event-Driven Document Generation Systems**, Fabrice Faustin's individual CSCI 6397 project. The visible product is a timesheet application. The engineering subject is what happens after someone asks for a document: how the system accepts the work, keeps the inputs stable, survives selected failures, produces one authoritative result and changes processing capacity as demand changes.

You can understand this system without memorizing every command or Kubernetes object. Concentrate first on **who owns each responsibility, where the authoritative state lives, and what must happen before a component says it succeeded**. The configuration and commands then become implementations of those decisions.

The explanations below describe the actual repository and the EC2 deployment verified on December 1, 2026. The last verified AWS state is **both instances stopped, with storage retained**, at 02:41 Central. Diagrams show their running arrangement, not a claim that they are currently running. Use [PROGRESS.md](PROGRESS.md) for subsequent changes, [the live demo guide](LIVE_DEMO.md) for execution and [the measured rehearsals](LIVE_DEMO_RESULTS.md) for evidence. VirtualBox/K3s remains the accepted course baseline; approval of EC2 as the primary evaluation environment is unconfirmed. No resources need to start merely to read this guide.

## Reading paths

For a question-first introduction matching the shared architecture discussion, start with [From a document request to a reliable cloud workflow](PRESENTATION_STORY.md). It asks why waiting becomes difficult, why accepted work needs durable state, and when different deployment choices fit. It also distinguishes our implemented CSV/PostgreSQL lab from a larger PDF/object-storage service.

Read the first five chapters for the purpose and complete application flow. Chapters 6–12 explain the correctness mechanisms. Chapters 13–19 explain packaging, Kubernetes, storage, networking and scaling. Chapters 20–25 connect the repository, measurements, helpers and demo. Chapters 26–28 prepare you to explain the system and evaluate alternatives.

| Part | Chapters |
| --- | --- |
| The problem and user experience | [1 Purpose](#purpose), [2 Vocabulary](#vocabulary), [3 Overview](#overview), [4 Workflow](#workflow), [5 Frontend](#frontend) |
| Backend and correctness | [6 API](#api), [7 Data](#data), [8 Snapshots](#snapshots), [9 Outbox and publisher](#publisher), [10 RabbitMQ](#rabbitmq), [11 Worker](#worker), [12 Failures](#failures) |
| Infrastructure and control | [13 Containers](#containers), [14 Kubernetes](#kubernetes), [15 Placement](#placement), [16 Storage](#storage), [17 AWS](#aws), [18 Networking](#networking), [19 Scaling](#scaling) |
| Evidence and operations | [20 Observability](#observability), [21 Repository to deployment](#deployment), [22 Dependencies](#dependencies), [23 Helpers](#helpers), [24 Demo scenarios](#demo), [25 Results and limits](#results) |
| Engineering understanding | [26 Walkthroughs](#walkthroughs), [27 Readiness and glossary](#readiness), [28 Alternative designs](#alternatives) |

<a id="purpose"></a>
## 1. What this project is trying to prove

Imagine a person who works for several employers. They record work periods and later request monthly timesheets. One month they need separate files for two employers; another time they need a consolidated file. A small CSV can be generated quickly, but the architecture represents the broader class of report, invoice, document and batch-generation systems where requests arrive unevenly and processing can take longer than an interactive web request should.

The straightforward implementation would receive a web request, read the entries, generate the CSV inside the API process and return it immediately. For a tiny personal app, that can be an entirely reasonable design. The difficulty appears when processing becomes slow, many users request documents together, or a process fails midway. The browser might wait for a long time, a web timeout might leave the user uncertain, and adding API replicas would mix interactive traffic with background document work.

Our prototype separates **accepting a request** from **executing its tasks**. The API can say, “Your request is safely recorded; check its status,” while independent workers do the generation. This introduces more moving parts, so we must explicitly handle the gaps between them. The project studies those gaps rather than pretending that a queue automatically makes an application reliable.

**Asynchronous** here means the request's acceptance and eventual completion are decoupled in time; it does not merely mean a Python function uses `async`/`await`. **Event-driven** means a work notification causes a consumer to act. Our worker responds to broker deliveries, while the publisher still polls the database outbox and the browser polls status. The design does not claim that every interaction is push-based or that a queue message is a complete event-sourcing history.

```mermaid
flowchart LR
    U[User requests documents] --> A[Accept and record the request]
    A --> P[Pending work waits durably]
    P --> W[Available workers generate files]
    W --> R[Committed results]
    R --> D[User checks status and downloads]
```

**Read the diagram as a separation of time and responsibility.** The user does not need to hold an HTTP connection open while the worker runs. Waiting work gives the system room to absorb a burst. Recorded status lets the browser discover the outcome later. None of that guarantees completion during a permanent database or disk failure; it gives us explicit state from which to recover within the demonstrated failure model.

The two main engineering questions are:

1. **Reliability:** after the API accepts work, do selected broker and worker failures cause a missing or duplicate committed result?
2. **Elasticity:** can processing capacity change from one to two worker pods as the queue grows, and return to one after the backlog drains?

Reliability here means preserving specific correctness properties across tested failures. Availability means whether a service can respond now. Durability means whether committed state survives a specified failure. These overlap but are different: during a broker outage, the API can remain available and accept durable work even though document completion is temporarily unavailable.

This is relevant to cloud computing because it combines virtual machines, reproducible container packaging, distributed communication, orchestration, persistent storage, resource limits and a feedback controller. Merely placing a website on EC2 would not demonstrate those mechanisms. The useful engineering contribution is showing how they cooperate, measuring their behavior and identifying their limits.

<a id="vocabulary"></a>
## 2. A concrete picture before the component names

Think of a document request as an order placed at a service counter. The counter records the order. A dispatcher places work tickets into a shared waiting area. Available staff take tickets, make the requested items and record the finished products. A ticket is removed only after the result is safely recorded.

The analogy is useful because the counter, dispatcher and staff can work at different speeds. It stops being sufficient when discussing concurrent database transactions or network uncertainty; those require the precise rules in later chapters.

| Term | Meaning in this system |
| --- | --- |
| API | The application's controlled entry point: HTTP operations for authentication, jobs, entries, exports and downloads. It validates requests and records accepted work. |
| Publisher | A separate process that finds committed, unpublished work in PostgreSQL and sends a small message to RabbitMQ. It is the dispatcher, not the document generator. |
| Broker | A message-handling server between senders and receivers. RabbitMQ stores/routes work messages and tracks whether consumers have acknowledged them. |
| Queue | A broker-managed collection of waiting deliveries. Several workers share the same queue; they compete for work rather than each receiving a copy of every task. |
| Consumer or worker | The process that receives a message and performs the task. Here one worker pod processes one task at a time. |
| Task | One requested CSV artifact. A user request may create one task or several tasks. |
| Message | A small notification identifying a task. It is not the CSV and does not contain the user's login token. |
| Snapshot | A saved copy of the accepted inputs. A worker uses this copy even if the user later edits the original jobs or entries. |
| Transaction | A database boundary whose changes commit together or roll back together. It is like accepting a complete, internally consistent form rather than half a form. |
| Outbox | A database table of committed messages that still need publication. The promise to send work lives beside the business request in the same transaction. |
| ACK | An acknowledgement: the consumer tells RabbitMQ that this delivery can be considered handled. Our worker sends it after result commit. |
| Idempotence | Repeating the same operation has no additional committed effect. Repeated delivery of a task does not create another authoritative result row. |

Notice the three different uses of “job.” In the UI, a job is an employment relationship, such as Acme Corporation. An export task is a unit of background document generation. A Kubernetes `Job` is an infrastructure object used here to run database migrations or verification commands to completion. They are unrelated meanings of the same English word.

<a id="overview"></a>
## 3. The whole application and its separate control systems

```mermaid
flowchart LR
    B[Browser] -->|HTTP through private tunnel| F[Frontend Nginx]
    F -->|JSON API requests| A[FastAPI API]
    A -->|Users, entries, snapshots, tasks and outbox| P[(PostgreSQL)]
    PUB[Publisher] -->|Read pending intent; mark confirmed| P
    PUB -->|AMQP task message| Q[RabbitMQ queue]
    Q -->|Delivery| W[One or two worker pods]
    W -->|Read snapshot; commit CSV and completion| P
    W -->|ACK after commit| Q
    A -->|Owned status and file bytes| F
```

**What the arrows mean:** a browser talks to the frontend server, which proxies API paths to FastAPI. The API writes the authoritative business records to PostgreSQL. The publisher reads outbox records and sends task identifiers to RabbitMQ. RabbitMQ delivers those identifiers to workers. Workers load the already saved inputs and commit results back to PostgreSQL. The browser later asks the API for status or downloads; it never connects to RabbitMQ or PostgreSQL itself.

There are three Python process roles, but **one backend package and one backend container image**. API, publisher and worker reuse models, settings and CSV code. They have separate operating-system processes, connections, memory and lifecycles. Sharing source does not mean that they communicate through Python variables.

Three other mechanisms surround this data flow:

```mermaid
flowchart TB
    subgraph Data[Application data plane]
        A[API] --> P[(PostgreSQL)]
        X[Publisher] --> Q[RabbitMQ]
        Q --> W[Workers]
        W --> P
    end
    subgraph Control[Cluster control plane]
        K[Kubernetes controllers and scheduler] -->|Maintain pods and placement| W
        E[KEDA and HPA] -->|Change desired worker count| K
        E -.->|Read broker queue metric| Q
    end
    subgraph Observe[Observation and operator access]
        M[Prometheus] -.->|Scrape metrics| Data
        G[Grafana] -->|Query metrics| M
        O[Operator scripts over SSH] -->|Run controlled scenarios| K
    end
```

**This diagram separates responsibilities rather than adding more user-facing services.** Kubernetes decides whether the required pods exist and where they run. KEDA/HPA changes the worker count based on queue demand. Prometheus measures; Grafana displays. Operator scripts deliberately inject failures and collect evidence. The application's user token gives access to owned timesheets, not to any of these cluster controls.

KEDA does not consume the task queue to produce documents. Prometheus does not acknowledge work. Kubernetes does not know whether the CSV is correct. Each contributes a different kind of behavior.

<a id="workflow"></a>
## 4. What the application does and a typical workflow

The application has three intentionally separate work areas.

**Jobs** records the user's employment relationships: name, optional position, start date and description. Jobs can be edited or archived; archiving preserves their history. There is no destructive job-delete endpoint in this prototype.

**Time entries** records start/end instants and notes for one selected owned job. The server requires a positive interval and explicit timezone offsets, with whole-second precision. Overnight intervals are allowed. Overlapping entries are currently allowed and counted independently; this is not a payroll compliance or scheduling system.

**Timesheets** lets the user choose an inclusive calendar range, select an arbitrary subset of owned jobs and request separate or consolidated CSV output. It displays task progress and authenticated downloads. The selection is explicit; jobs do not disappear from the selection just because they have no entries in the chosen range.

For the demo, create Acme Corporation, Burger King and Empty Studio. Record November 2, 09:00–17:00 for Acme in America/Chicago. Ask for November 1–30, selecting Acme and Empty Studio but not Burger King.

```mermaid
flowchart TB
    S[One user request selects Acme and Empty Studio] --> M{Output mode}
    M -->|Separate| T1[Task A: Acme CSV]
    M -->|Separate| T2[Task B: Empty Studio CSV]
    M -->|Consolidated| T3[One task: combined CSV]
    T1 --> R1[One data row: 28,800 seconds]
    T2 --> R2[Header-only successful CSV]
    T3 --> R3[Acme row; no invented Empty Studio row]
```

**The branch explains the unit of parallelism.** Separate mode produces one task per selected job, so two selected jobs produce two tasks. Consolidated mode produces one task for the entire selection. A single consolidated task does not split itself across two workers. Empty output is valid: the system should represent “no entries” honestly instead of silently dropping a selected employer or reporting a processing failure.

CSV means comma-separated values: a plain-text table format that spreadsheet programs can open. The columns are `job`, `position`, `start`, `end`, `duration_seconds` and `notes`. Both modes use that schema; separate files contain only the selected job's rows. The consolidated file includes the job column to distinguish rows. Content is UTF-8, ordered deterministically, and uses stable newline handling. User-originated cells that look like spreadsheet formulas are prefixed to reduce formula-execution risk when opened in spreadsheet software.

Generation is asynchronous. The browser receives a request identifier and status after acceptance, then polls. The user can leave the page or log out; workers do not need that user's JWT to finish. Signing back in lets the owner retrieve the saved results.

The delivered document format is CSV, not PDF or an Excel workbook. Signup validates email syntax but sends no email or verification link. The prototype has no password-reset flow, refresh-token system or immediate token revocation; logout clears the browser session. Jobs are archived rather than deleted, and overlapping time entries are not reconciled automatically. These choices keep the product small enough to focus on the cloud mechanisms; they should be stated if a demo question assumes a full payroll product.

<a id="frontend"></a>
## 5. The frontend and what is actually running in the browser

The frontend is a **single-page application**: the server delivers HTML, JavaScript and CSS, and React updates the visible interface as the user navigates. “Single-page” does not mean only one screen; Jobs, Time entries and Timesheets are different client-side routes.

React manages UI state and rendering. TypeScript checks expected data shapes during development; it does not replace server-side validation. React Router maps URLs to page components. Tailwind and CSS control the visual presentation. Vite builds the development source into browser assets. Node/npm are build/test tools here; a Node web server is not required by the deployed frontend.

The final frontend container runs **Nginx**, a web server and reverse proxy. A reverse proxy receives an HTTP request and forwards it to another server on the user's behalf. The browser can use one origin, such as `http://127.0.0.1:18080`, for both pages and `/api/...` requests. That avoids a separate cross-origin browser setup for this lab.

```mermaid
sequenceDiagram
    participant B as Browser
    participant N as Frontend Nginx
    participant A as FastAPI
    participant P as PostgreSQL
    B->>N: GET /
    N-->>B: HTML, JS and CSS
    B->>N: POST /api/auth/login
    N->>A: POST /auth/login
    A->>P: Find user and verify password hash
    A-->>B: Signed access token via Nginx
    B->>N: POST /api/exports with Bearer token
    N->>A: POST /exports
    A-->>B: 202 and request/task status via Nginx
    loop While Timesheets view is mounted
        B->>N: GET /api/exports, about every 2 seconds
        N->>A: GET /exports
        A-->>B: Updated owned status via Nginx
    end
```

**The prefix change is intentional.** In `frontend/nginx.conf`, `/api/` is proxied to `http://api:8000/`; the trailing slash causes `/api/exports` to become `/exports` at FastAPI. Non-API paths fall back to `index.html`, allowing React Router to handle page routes. The sequence abbreviates return hops; all browser responses still pass through Nginx and the private forwarding path.

`frontend/src/main.tsx` owns authentication state and navigation. `src/api.ts` is the common HTTP wrapper: it serializes JSON, attaches the bearer token, handles errors and fetches downloaded bytes. The three `src/pages/` components own the corresponding user operations. Timesheets polls approximately every two seconds only while mounted and prevents overlapping polls; this is ordinary HTTP polling, not WebSockets or browser access to the broker.

The browser holds its **JSON Web Token (JWT)**, a signed credential representing the authenticated user, **in React memory**, not localStorage. Reloading the page loses that local session, so the user signs in again. The backend token can still be valid until expiry; clearing a browser token is not immediate server-side revocation. The default expiry is thirty minutes. Signup feels like automatic login because the frontend performs signup, login and `/auth/me` in sequence; the signup API itself returns user details, not a token.

Entry forms interpret dates/times in the browser's timezone, which is shown beside the form. Export calendar boundaries use the account's IANA timezone, such as `America/Chicago`, shown on the Timesheets page. Keeping both aligned for the demo avoids confusing local input times with UTC report output. An IANA zone includes daylight-saving rules; a fixed `-06:00` offset alone does not describe the whole year's rules.

For downloads, JavaScript fetches the file with the bearer header, creates a temporary browser Blob URL and triggers a download. A Blob is an in-browser object containing bytes. That temporary URL is local browser machinery, not a public permanent URL to a database file.

<a id="api"></a>
## 6. The API as an acceptance and ownership boundary

An **API**, or application programming interface, defines the operations other programs can ask the application to perform. Our HTTP API is implemented with FastAPI. Uvicorn is the server process listening on port 8000; FastAPI routes a request to Python code; Pydantic validates its JSON fields. SQLAlchemy expresses database operations, and Psycopg carries them over PostgreSQL's wire protocol. These are layers inside one API process, not separate servers.

An HTTP method and path identify an operation. `GET` reads, `POST` creates or requests work, `PUT` replaces editable fields, and `DELETE` removes an entry. JSON is the structured text format for request and response bodies. A UUID is a large randomly generated identifier; using an unguessable ID is useful, but authorization must still be checked even if an attacker knows an ID.

| API family | Important operations | Meaning |
| --- | --- | --- |
| Authentication | `POST /auth/signup`, `POST /auth/login`, `GET /auth/me` | Create a user, issue an access token, inspect the authenticated identity. |
| Jobs | `GET /jobs`, `POST /jobs`, `PUT /jobs/{job_id}` | Read/create/edit owned employment relationships, including archived state. |
| Entries | `GET/POST /jobs/{job_id}/time-entries`; `PUT/DELETE .../{entry_id}` | Manage time intervals belonging to one owned job. |
| Export acceptance | `POST /exports` | Snapshot inputs and commit request, task and outbox records. |
| Export status | `GET /exports`, `GET /exports/{request_id}` | Return owned request/task state; list returns up to 100 recent requests. |
| Artifact download | `GET /exports/{request_id}/files/{task_id}` | Verify ownership/request membership, then return committed CSV bytes. |
| Operations | `/health/live`, `/health/ready`, `/metrics` | Process liveness, database connectivity and Prometheus telemetry. |

The proxy adds `/api` for browser-facing paths. The precise contract is [the API reference](../backend/src/timesheet_lab/api/API.md), with [generated OpenAPI](api/openapi.json). OpenAPI is a machine-readable description used for documentation and tooling; it does not execute work or replace endpoint tests.

### Authentication is different from authorization

**Authentication** asks who the caller is. Passwords are stored as Argon2 hashes, not plaintext. Hashing is a one-way verification technique, unlike encryption designed to be reversed with a key. Login verifies the password and signs a JWT using HS256. The token includes the user ID, issuer, audience and expiry. The API verifies those claims and signature on protected requests. A signed JWT is not encrypted; do not put secrets inside its readable claims.

**Authorization** asks whether that identity can access a particular record. The API derives `user_id` from the verified token and checks ownership in queries. Public inputs do not accept arbitrary ownership fields. Missing and foreign-owned records generally return the same `404 Resource not found`, avoiding an existence leak. Downloads also verify that the requested task belongs to the owned export request. There are no public endpoints for changing worker count or arming a crash.

### What success and failure responses mean

`201 Created` means a new user/job/entry was created. `202 Accepted` means an export's durable records committed; it does **not** mean generation finished. `200` returns a successful read/login/download. `204` means a successful deletion with no body. `401` signals missing/invalid/expired authentication, `404` a missing or inaccessible resource, `409` a conflict such as an unavailable result or duplicate username, `422` validation failure, and `503` database unavailability at readiness.

A valid export body looks like this; the IDs are illustrative, not live task identifiers:

```json
{
  "job_ids": ["00000000-0000-0000-0000-000000000001"],
  "start_date": "2026-11-01",
  "end_date": "2026-11-30",
  "output_mode": "separate"
}
```

The API accepts 1–100 distinct owned jobs and rejects unknown input fields. It validates date ordering and bounds the prototype's date-span difference to 3,660 days. Timestamps for entries require an offset, positive duration and whole seconds. Server validation is essential because a caller can bypass the browser and send HTTP directly.

An export request's displayed status is computed from its tasks: all completed means completed; all terminal with at least one failure means failed; otherwise processing. Individual tasks have pending/processing/completed/failed states. Consequently, a freshly accepted request can already be labelled “processing” while its individual tasks are pending. That is aggregate status, not proof a worker has started every task.

One important limit: the API has no client-supplied idempotency key for `POST /exports`. If a response is lost after commit, the client can be uncertain whether acceptance occurred; resubmitting creates another request. Our idempotence guarantee is **per accepted task during processing**, not automatic deduplication of every repeated user click or HTTP retry.

<a id="data"></a>
## 7. The authoritative data and its relationships

PostgreSQL is the **system of record**: the place whose committed data determines which inputs were accepted, which results exist and who owns them. A broker message is a prompt to look up work, not the only record that a user requested it.

```mermaid
erDiagram
    USERS ||--o{ JOBS : owns
    USERS ||--o{ TIME_ENTRIES : owns
    JOBS ||--o{ TIME_ENTRIES : contains
    USERS ||--o{ EXPORT_REQUESTS : requests
    EXPORT_REQUESTS ||--|{ EXPORT_TASKS : contains
    EXPORT_TASKS ||--|| OUTBOX_MESSAGES : schedules
    EXPORT_TASKS ||--o| EXPORT_RESULTS : produces
```

**Read the diagram as ownership and cardinality.** One user can own many jobs and requests. One job can contain many time entries. Every accepted request has one or more tasks, every task gets one outbox intent, and a task has zero results until successful completion and at most one afterward. Its snapshot is JSONB inside `export_requests`, not a separate `export_snapshots` table. A failed task can remain without a result.

The tables in `shared/models.py` are `users`, `jobs`, `time_entries`, `export_requests`, `export_tasks`, `outbox_messages` and `export_results`. JSONB is PostgreSQL's structured JSON storage type; here it preserves accepted job labels, time intervals and report options. Result content is binary data stored in PostgreSQL, together with filename, row count and SHA-256 checksum.

A **primary key** uniquely identifies a row. `export_results.task_id` is its primary key, so the database itself prevents two result rows for the same task. `outbox_messages.task_id` is unique, so acceptance cannot create two outbox intents for one task. A **foreign key** requires a referenced record to exist. The entry table's composite foreign key `(job_id, user_id)` must match the same pair in jobs, adding database enforcement against assigning an entry to another user's job.

These constraints complement API checks. API checks produce useful errors; database constraints remain a final guard when concurrent operations or a programming mistake reach persistence. They are not a substitute for correctly scoped reads/downloads.

PostgreSQL fits because the data is relational and acceptance/result changes span several related records. We need ownership joins, multi-row transactions, row locks, uniqueness and consistent reads, while JSONB conveniently holds the copied inputs. We chose those semantics deliberately rather than choosing a database only because it can store JSON. Each process has its own SQLAlchemy connection pool; adding consumers also increases potential database connections and load, so worker scaling can eventually expose a shared database bottleneck.

**ACID** describes database transaction properties: atomic changes, consistency with declared rules, isolation between concurrent transactions and durability after commit within the database/storage configuration. “Atomic” means all the related changes become authoritative together. It does not mean PostgreSQL and RabbitMQ share one universal transaction.

Alembic manages **schema migrations**, versioned changes to tables and constraints. SQLAlchemy models describe what Python expects; editing a model alone does not upgrade an existing database. The migration Kubernetes Job runs `alembic upgrade head`, and the deployment gate waits for it before considering the application ready for traffic.

<a id="snapshots"></a>
## 8. Snapshots and consistent report inputs

Suppose Acme has an eight-hour entry when the user clicks Generate. Before a worker starts, the user edits that entry to six hours and renames the job. Without saved inputs, the result might represent the click time, the processing time, or a mixture of both. A retry after failure could generate different bytes for the same task.

Our **application snapshot** copies the selected job IDs/names/positions, clipped entry intervals/notes, dates and timezone into the export request. Workers render that copy. “Immutable” here means the application treats the accepted snapshot as write-once; a database administrator could still alter data with sufficient privileges. It is not a cryptographically unmodifiable file.

```mermaid
flowchart LR
    J[Mutable jobs and entries] -->|At acceptance| S[Saved snapshot in request]
    J -->|Later user edits| J2[New live values]
    S --> W[Worker attempt 1]
    S --> R[Retry or duplicate attempt]
    W --> C[CSV from original accepted values]
    R --> C
    J2 -.->|Used only by a future export request| N[New snapshot]
```

**The important missing arrow is from later live values into the old task.** The old task keeps its accepted inputs. An edit changes future exports, not already accepted exports. This is especially useful for explanations of retries: retrying an operation should not silently change its meaning because someone updated a mutable source row.

To copy jobs and entries consistently, the API creates a separate PostgreSQL session at **REPEATABLE READ** before its first statement. PostgreSQL's multiversion concurrency control, or MVCC, lets a transaction read a consistent committed view while other transactions continue. Under ordinary READ COMMITTED, separate queries can see different committed moments; REPEATABLE READ keeps the snapshot queries on one view. This is a database read snapshot, distinct from the JSON snapshot we persist afterward. [PostgreSQL transaction isolation](https://www.postgresql.org/docs/17/transaction-iso.html) explains the isolation behavior.

The request, JSON snapshot, tasks and outbox rows commit in that transaction. If validation or writing fails before commit, none of that accepted-work group should remain authoritative. Authentication uses its own session, which is why the export path deliberately obtains a new connection with the correct isolation level rather than assuming authentication's earlier reads used it.

### Calendar ranges and clipping

An inclusive November 1–30 range becomes a half-open interval: local midnight on November 1 **included**, local midnight on December 1 **excluded**, converted to UTC instants. This avoids inventing a last fraction of a second for November 30 and respects daylight-saving transitions. A local calendar day can have a different elapsed length when clocks change.

For an entry that overlaps the boundary, the snapshot uses `max(entry start, lower bound)` and `min(entry end, upper bound)`. A shift partly outside the report contributes only its overlapping portion. It is not included in full merely because its start is inside the month, nor excluded merely because it began before the range.

Stable input ordering, integer-second durations and deterministic CSV rendering let us compute the same bytes from the same snapshot. SHA-256 is a fingerprint of those bytes used for integrity comparisons; it is neither encryption nor an authorization mechanism. Also distinguish these snapshots from **EBS snapshots**, which would be disk-backup resources; the lab did not create EBS backups just because the application has snapshots.

<a id="publisher"></a>
## 9. Why the outbox and publisher exist

The API has a potentially dangerous **dual-write problem**: it wants to save a request in PostgreSQL and notify RabbitMQ. Those are separate systems. If it saves the database row and then crashes before publishing, the database says work exists but no worker hears about it. Publishing first has the opposite problem: a worker might hear about work whose database transaction never committed.

The transactional outbox solves the acceptance part by replacing the second immediate network write with another row in the same database transaction. Conceptually the API saves both “make this report” and “tell the worker about this report” together. A separate publisher can retry the telling later. This is the [transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html), implemented here in our own PostgreSQL table/process.

```mermaid
sequenceDiagram
    participant A as API
    participant P as PostgreSQL
    participant X as Publisher
    participant Q as RabbitMQ
    A->>P: Begin REPEATABLE READ transaction
    A->>P: Insert request, snapshot, tasks and outbox
    A->>P: Commit acceptance
    P-->>A: Commit succeeds
    A-->>A: HTTP 202 may now be returned
    X->>P: Lock one due unpublished outbox row
    X->>Q: Publish persistent task message, mandatory routing
    Q-->>X: Publisher confirm
    X->>P: Set published_at and commit
```

**There are two distinct commits in the diagram.** The first is the user's durable acceptance boundary. The second records that RabbitMQ confirmed publication. Between them the request is valid but its outbox intent may still be pending. Therefore the API does not require a broker connection to accept an export. It does require PostgreSQL to be available for the acceptance write.

`publisher/main.py` polls, refreshes backlog metrics and handles up to a bounded batch of 100 rows per connection cycle. It selects an unpublished row whose `next_attempt_at` is due, oldest first, with `FOR UPDATE SKIP LOCKED`. A row lock prevents a second publisher from taking that same row at the same time; SKIP LOCKED lets another publisher work on different rows instead of waiting. We deploy one publisher, but this prevents a naive race if additional replicas appear.

It publishes JSON such as `{"version":1,"task_id":"..."}`. `version` identifies the message contract; `task_id` points to the authoritative task and its request snapshot. The message contains no password, JWT, CSV payload or instructions to reread mutable live entries. AMQP properties mark it persistent and set `message_id` to the task ID. `mandatory=True` makes an unroutable publish fail rather than being mistaken for delivery to the desired queue. Publisher confirms must succeed before `published_at` is committed.

The publisher holds its selected row lock while waiting for confirmation. This is a deliberate, simple coordination choice for the lab; a slow broker can keep that transaction open. On publication errors it retains the intent, records an error type and schedules capped exponential backoff with jitter: the retry wait grows, is capped at ten seconds plus up to half a second of randomness, and avoids a tight retry storm. Connection failures can occur before any row is selected. Pending work is not discarded after a fixed number of publisher reconnects.

### The remaining duplicate window

RabbitMQ might accept and confirm the message, then the publisher can die before PostgreSQL records `published_at`. On restart the row still looks unpublished, so the publisher sends the same task again. The outbox deliberately prefers a possible duplicate over silently losing accepted work.

That is why the outbox alone is insufficient. The worker must make duplicate delivery safe. There is no distributed two-phase commit spanning PostgreSQL and RabbitMQ, and we do not claim exactly-once message execution.

<a id="rabbitmq"></a>
## 10. RabbitMQ as the work broker

RabbitMQ is a separate server that receives messages, routes them into queues and delivers them to consumers. It lets a publisher and worker be alive at different times. If workers are temporarily busy or stopped, work can wait in the queue. If the broker itself is stopped, newly accepted work waits earlier in the PostgreSQL outbox until publication can resume.

AMQP 0-9-1 is the application protocol our Python processes use to communicate with RabbitMQ over TCP 5672. Pika is the Python client library. A **connection** is the network relationship to the broker; a **channel** is a lighter logical conversation multiplexed over that connection. An **exchange** routes publications to queues using routing rules and bindings. This lab uses the default direct exchange, whose empty name `""` routes by queue name, with routing key `exports`.

```mermaid
flowchart LR
    X[Publisher] --> E[Default exchange]
    E -->|routing key: exports| Q[Durable exports queue]
    Q -->|one delivery| W1[Worker pod 1]
    Q -->|another delivery| W2[Worker pod 2]
    W1 -->|ACK after result commit| Q
    W2 -->|ACK after result commit| Q
    Q -->|Rejected without requeue| DE[exports.dead exchange]
    DE --> DQ[exports.dead queue]
```

**The two workers share work; this is not broadcast.** Each delivery is assigned to one consumer at a time, subject to retries and connection-loss redelivery. Both workers do not need a copy of every CSV request. The dead-letter exchange and queue hold rejected deliveries for diagnosis instead of endlessly returning malformed or exhausted work to the main queue.

The main queue is a durable, single-node **classic queue**, and messages are published as persistent. Durability of queue metadata, persistence of messages, publisher confirmation and persistent broker storage address different parts of safe delivery. None makes this single broker replicated or immune to losing its node/disk. A three-member quorum queue would be a different topology and experiment. RabbitMQ documents the joint responsibilities of broker, publisher and consumer in its [reliability guide](https://www.rabbitmq.com/docs/4.2/reliability).

### Three notions of acknowledgement

An HTTP `202` tells the user the application's acceptance transaction committed. A **publisher confirm** tells the publisher the broker accepted its publication according to the broker's confirmation rules. A **consumer ACK** tells the broker a delivery can be removed after the consumer handled it. A publisher confirm says nothing about whether a worker has generated a CSV. These are different conversations. [RabbitMQ acknowledgements and confirms](https://www.rabbitmq.com/docs/4.2/confirms) defines that distinction.

A message can be **ready**, waiting for a consumer, or **unacknowledged**, already delivered but not yet ACKed. Unacknowledged work is still outstanding. If a worker's connection disappears, the broker can make the unacknowledged delivery available again after detecting the loss. Merely handing a message to a process does not prove its result was committed.

Our **prefetch count is one**: each consumer can have at most one unacknowledged delivery at a time on this channel. This keeps a worker from reserving a large private backlog while another worker is idle, and makes the one-versus-two demonstration easier to interpret. Higher prefetch can improve throughput for some workloads, but can also affect fairness and how much work becomes invisible as ready messages.

A **NACK** is a negative acknowledgement. A retryable failure uses NACK with requeue; malformed or exhausted work uses NACK without requeue, sending it through the configured dead-letter route. A dead-letter queue is not an automatic repair service: an operator still needs to investigate before replaying or discarding its contents. The classic-queue dead-letter handoff is not a new cross-node durability guarantee.

The broker's `redelivered` flag describes a broker redelivery. A publisher-created duplicate can be a newly published message carrying the same task ID without that flag. Therefore the worker deduplicates by task state/ID, not only by checking `redelivered`.

<a id="worker"></a>
## 11. The worker and the exact result commit boundary

The worker is the Python process that turns an accepted task's snapshot into CSV bytes. Kubernetes worker pods run `timesheet-worker`, using the same backend image as the API and publisher. The term “Kubernetes worker node” is different: our compute EC2 node is a machine that runs one or two **application worker pods**.

```mermaid
flowchart TD
    M[Receive task identifier] --> V{Valid message and known task?}
    V -->|No| D[Reject to dead-letter route]
    V -->|Yes| C{Already completed with result?}
    C -->|Yes| A[ACK without another result]
    C -->|No| T[Record attempt and copy snapshot; commit]
    T --> G[Generate CSV outside row locks]
    G --> L[Lock task again and check terminal state]
    L --> R[Insert result and mark completed in one commit]
    R --> F{One-shot crash armed?}
    F -->|Yes| X[Exit 86 before ACK]
    F -->|No| A
```

**The second lock matters because computation happens outside the lock.** A duplicate delivery can cause overlapping computation. When either attempt reaches final persistence, it locks the task and rechecks state. If another attempt already completed it, the second attempt ACKs as a duplicate. Otherwise it inserts the result and completion together. A primary key on the result's task ID supplies another database constraint against multiple artifacts.

The first short transaction records `attempts`, changes state to processing, saves the first start time and copies the snapshot into process memory. The potentially slow work then runs without keeping a task row locked. The final short transaction stores content, filename, row count and checksum, sets completion time/status and clears any one-shot crash flag. The consumer ACK occurs **after** that transaction's commit succeeds.

The flowchart focuses on normal work, duplicate completion and the injected crash. A failed task is rejected; a task marked completed without a result is an invariant violation, so the implementation raises rather than blindly ACKing or silently fabricating a replacement artifact. Retry/error outcomes are described below and in the worker contract.

This order gives a useful invariant: if the broker removes a successfully ACKed delivery, the result should already be durable in PostgreSQL, or the worker has verified that an earlier delivery committed it. A network failure after commit can still cause redelivery; the saved task state resolves that uncertainty.

### Why the worker has two threads

Each pod has one Pika connection/I/O thread and a one-thread processing executor. The I/O thread keeps servicing broker communication while the processing thread performs CSV work or disclosed synthetic work. A **heartbeat** is periodic communication used to detect a dead connection; here the AMQP heartbeat is configured to thirty seconds. Long processing must not prevent that communication.

Pika channel operations, including ACK/NACK, stay on the connection thread. The processing thread returns an outcome; the main loop observes that result and performs the broker operation. This is not two simultaneous document processors in one pod. Prefetch one and the single processing executor make one ready pod one unit of document-processing concurrency.

Normal generation failures record an error type. Below the configured failure threshold, work returns to pending and is requeued after a retry delay; an exhausted task becomes failed and its delivery is rejected without requeue. `MAX_ATTEMPTS=3` is the prototype's persisted generation-failure threshold, not a promise that every possible dependency outage or message redelivery stops after exactly three network deliveries. A database outage must not trigger an ACK for an uncommitted result.

On SIGTERM, the worker stops new consumption and tries to finish its in-flight task while keeping the broker connection active. Kubernetes grants a sixty-second termination grace period. A forced kill or longer task can exceed that grace; correctness must still come from unacknowledged redelivery and idempotent persistence, not from assuming shutdown callbacks always finish.

The operator can arm one pending task with `crash_after_commit`. Its successful commit clears that flag in the same transaction, then the process exits with code 86 before ACK. The flag is one-shot so the replacement does not crash forever. Ordinary users cannot set it through the API.

<a id="failures"></a>
## 12. What happens when each part fails

The architecture becomes easier to reason about when you ask what state exists at the instant of failure.

| Failure point | Authoritative state at that point | Expected behavior |
| --- | --- | --- |
| API dies before acceptance commit | No complete accepted request group | Transaction rolls back; no success should be claimed. |
| API response is lost after commit | Request/tasks/outbox exist | Work can continue; caller may be uncertain and HTTP resubmission is not deduplicated. |
| RabbitMQ unavailable | New accepted tasks and pending outbox remain in PostgreSQL | API can accept while DB works; publisher retries; completion is delayed. |
| Publisher dies before confirmed publication | Pending intent remains | Retry can publish later. |
| Publisher dies after confirm but before publication-state commit | Broker may already hold the task; outbox still pending | Same task can be published again; consumer deduplication is required. |
| Worker dies before result commit | No authoritative output for that attempt | Unacknowledged work can be redelivered and generated again. |
| Worker dies after result commit but before ACK | One committed result exists; broker still holds unacknowledged work | Redelivery sees completed state and ACKs without overwriting/adding a result. |
| PostgreSQL unavailable | API cannot persist acceptance; worker cannot safely persist new results | API readiness fails; workers must not ACK uncommitted work. |
| Infrastructure node/disk unavailable | Database, broker and control plane share that failure domain | Demonstrated process recovery does not establish node-loss availability. |

```mermaid
sequenceDiagram
    participant Q as RabbitMQ
    participant W as Original worker
    participant P as PostgreSQL
    participant R as Restarted worker
    Q->>W: Deliver task T, keep unacknowledged
    W->>P: Commit result T and completed state
    P-->>W: Commit succeeds
    Note over W: Injected exit 86 before ACK
    Q->>R: Redeliver T after connection loss
    R->>P: Read completed T and existing result
    P-->>R: One result already exists
    R->>Q: ACK T
```

**This is the demo's most important failure window.** The CSV may have been computed once and could be computed more than once in other races, but only one result per task is authoritative. The correct description is **at-least-once delivery with idempotent persistence**. “Exactly-once execution” would claim more than our mechanism provides.

The broker-outage recovery is partly operator-controlled: the helper deliberately restores the broker after verifying acceptance/outbox behavior. The worker-crash scenario uses an actual process exit and Kubernetes restart. Neither is proof of automatic failover to another database/broker host. A temporary interruption and permanent loss of all data are different engineering problems.

<a id="containers"></a>
## 13. Docker images, containers and the machine underneath

A **virtual machine** behaves like a computer with virtual CPU, memory, network interfaces and disks. It boots its own operating-system kernel. EC2 supplies our two Ubuntu VMs; VirtualBox supplied the original local VM environment. The cloud provider or desktop hypervisor manages the physical hardware boundary below them.

A **container** is a running process with an isolated view of files, processes and networking, plus resource controls. Ordinary Linux containers on one node share that node's Linux kernel. They do not each boot another Ubuntu VM. Linux namespaces provide separate views of resources; cgroups, or control groups, account for and limit resource usage. The isolation is useful but does not make a shared kernel equivalent to independent physical machines. [Docker's container explanation](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/) covers that distinction.

```mermaid
flowchart TB
    SRC[Application source and lockfiles] --> BUILD[Docker build]
    BUILD --> IMG[Versioned OCI image]
    IMG --> RT[containerd starts containers]
    RT --> POD[Container process inside a pod]
    POD --> K[Node's Ubuntu Linux kernel]
    K --> VM[EC2 virtual machine resources]
    VM --> HW[AWS physical infrastructure]
```

**The diagram follows packaging into execution.** Docker builds the portable image; containerd runs it on the K3s node. Docker does not need to remain running on EC2 for these pods. OCI, the Open Container Initiative, defines interoperable image/runtime formats, so an image built with Docker is not restricted to Docker Engine as its runtime.

An **image** is the packaged starting filesystem and metadata: runtime, installed libraries, application code and default command. A container adds runtime state and a writable layer. Changing a source file in this Windows checkout does not change a previously built/imported image running in EC2. New application code needs a build, distribution and rollout. Syncing the small Python operator helpers is different because those scripts execute directly on the infrastructure host.

`backend/Dockerfile` uses Python 3.13.1 slim and uv 0.11.2, installs the locked production dependencies and runs as user ID 10001. The same image can run `timesheet-api`, `timesheet-publisher`, `timesheet-worker` or Alembic because Kubernetes supplies the command for each role. The API, publisher and worker are separate Deployments, not three functions inside one long-running API process.

`frontend/Dockerfile` has two stages. A Node 24.15.0 build stage runs `npm ci` and Vite, producing static assets. The final Nginx 1.28.0 image contains those assets and proxy configuration; the build toolchain is unnecessary at runtime. A **multi-stage build** keeps build-only tools out of the final serving image.

`uv.lock` and `package-lock.json` record dependency resolution. A tag such as `0.1.0` is a readable name; tags can be reassigned. A digest/checksum identifies exact content more strongly. The deployed application's image archive was transferred and imported into both nodes' containerd stores. `imagePullPolicy: IfNotPresent` lets the pods use those local images; there is no private ECR registry in this lab. Some infrastructure images are digest-pinned, while monitoring images use explicit version tags. That is version control, not a guarantee that every image reference is immutable.

Docker Compose is the separate **development/integration environment** on one host. It starts the same major services with local ports and named volumes, and helps test PostgreSQL/RabbitMQ behavior. Compose is not scheduling this EC2 cluster. Kubernetes/K3s is the deployed orchestration layer.

<a id="kubernetes"></a>
## 14. Kubernetes and K3s without the unexplained nouns

**Kubernetes** is a system for maintaining declared workloads across machines. Rather than issuing only “start this process once,” we declare “maintain one API replica” or “maintain two worker replicas.” Controllers repeatedly compare desired state with observed state and act to reduce the difference. This is called **reconciliation**. It is a continuing control loop, not a one-time deployment wizard.

**K3s** packages Kubernetes and common components in a lighter operational form appropriate for a small lab. It provides the Kubernetes API and object model we use, containerd, networking integration and useful bundled services. Our pinned version is `v1.36.6+k3s1`. We operate it ourselves on EC2; this is **not Amazon EKS**, AWS's managed Kubernetes service.

A **cluster** is the collection of registered nodes and the control system managing them. We have one cluster with two nodes. A **node** is a machine in that cluster. A **pod** is Kubernetes' smallest scheduled workload unit: one or more closely related containers sharing a network identity and lifecycle. Our main application pods generally contain one application container each. Creating a new pod does not create a new EC2 VM.

### Who does the managing

```mermaid
flowchart LR
    O[kubectl or controller request] --> API[Kubernetes API server]
    API <--> DB[(K3s control-state datastore)]
    API --> C[Controllers reconcile objects]
    C --> RS[Required pod objects]
    RS --> S[Scheduler chooses eligible node]
    S --> K[Kubelet on that node]
    K --> R[containerd runs containers]
    K -->|Observed status| API
```

**The API server is the cluster's administrative entry point**, distinct from our Timesheet API. The datastore records desired/observed cluster objects. Controllers create or replace required resources. The scheduler selects a suitable node for an unscheduled pod using constraints and resource requests. The kubelet is the node-local agent that ensures its assigned pods run and reports status. Containerd performs container lifecycle work through the runtime interface. [Kubernetes components](https://kubernetes.io/docs/concepts/overview/components/) provides the standard roles.

The infrastructure VM runs `k3s server`: control-plane components, an embedded single-server SQLite datastore, and node runtime components. The compute VM runs `k3s agent`: node runtime components without its own control plane/datastore. The server can also run application pods, which it does here. **This SQLite database stores Kubernetes state, not users, timesheets or worker results**; application data remains in PostgreSQL. [K3s architecture](https://docs.k3s.io/architecture) documents its server/agent and single-server arrangement.

If the control plane is unavailable, already running containers may continue for a time, but scheduling, reconciliation and scaling cannot be assumed available. In this lab the same infrastructure node also hosts PostgreSQL and RabbitMQ, so losing that node affects much more than just management.

### The Kubernetes objects we actually use

| Object | Plain meaning | Concrete use |
| --- | --- | --- |
| Deployment | Maintain interchangeable replicas of a pod template; changes roll out through ReplicaSets. | API, publisher, worker, frontend, Prometheus, Grafana and kube-state-metrics. |
| ReplicaSet | Maintain the required count for a particular pod template revision. | Created/managed beneath Deployments; not manually used as our top-level deployment unit. |
| StatefulSet | Maintain stable pod identities and associated storage claims for stateful processes. | `postgres-0` and `rabbitmq-0`, each one replica. It does not implement database replication. |
| Service | A stable network name/virtual address selecting eligible pod endpoints. | `api:8000`, `postgres:5432`, `rabbitmq:5672`, frontend and monitoring addresses. |
| Job | Run a finite task to completion. | `migrate-v1` runs Alembic; temporary verification Jobs run tests/checks. |
| Namespace | Scope names and organize cluster resources. | `timesheet-lab` for the application/monitoring; `keda` for scaler components; `kube-system` for system components. |
| ConfigMap | Non-secret configuration stored as a Kubernetes object. | Queue name, retry defaults, monitoring configuration and dashboard definitions. |
| Secret | Kubernetes-managed sensitive configuration with access controls. | Database/broker URLs, JWT signing secret and Grafana password. Base64 is encoding, not encryption. |
| PVC and PV | A request for persistent storage and the volume satisfying it. | Database and broker storage through the local-path provisioner. |
| NetworkPolicy | Rules controlling permitted pod traffic when the network implementation enforces them. | Default-deny ingress, role-based permits and metadata egress restriction. |
| ServiceAccount and RBAC | Workload identity and rules defining allowed Kubernetes API operations. | Monitoring can discover/scrape resources; user JWTs are a separate system. |
| Custom resource | A new Kubernetes object type installed by an extension. | KEDA's ScaledObject and TriggerAuthentication. |

A namespace is not another cluster, VM or automatic firewall. Labels are key/value metadata, such as `app=worker` or `lab-role=compute`. Selectors match those labels. A Deployment selector identifies its pods; a Service selector identifies its endpoints; a node selector constrains where pods can run. The label text is not an identity proof against a privileged operator who can relabel resources.

### Desired, running, ready and healthy are different

Desired replicas are what the controller wants. A pod can exist or have a running container before it is **Ready** to receive traffic. Readiness checks gate Service endpoints; liveness checks can cause restarts of a broken container. These checks are not interchangeable.

Our API liveness endpoint reports that the process responds. Its readiness endpoint executes `SELECT 1` against PostgreSQL. It deliberately does not require RabbitMQ because the API can accept into the outbox during a broker outage. A successful `SELECT 1` is a connectivity gate, not proof that every possible future write/migration/disk operation will succeed; the deployment script separately waits for the migration Job and stateful readiness before traffic.

The database and broker use their own readiness commands. Publisher/worker expose metrics but do not have a full application-specific HTTP health/readiness probe in these manifests. A pod shown as Ready or a metrics endpoint responding does not alone prove successful publication/consumption; backlog, errors and actual committed work are stronger evidence.

<a id="placement"></a>
## 15. Our two-node placement and resource limits

```mermaid
flowchart TB
    subgraph CL[One K3s cluster in one AWS Availability Zone]
        subgraph INF[Infrastructure node: lab-role infrastructure]
            CP[K3s server and control-state SQLite]
            DATA[PostgreSQL and RabbitMQ StatefulSets]
            APP[Frontend, API and publisher Deployments]
            OBS[Prometheus, Grafana and kube-state-metrics]
            KEDA[KEDA operator, metrics adapter and webhook]
            ROOT[40 GiB encrypted root EBS]
        end
        subgraph COM[Compute node: lab-role compute]
            AG[K3s agent and containerd]
            W1[Worker pod 1]
            W2[Worker pod 2 when fixed-two or scaled out]
            DISK[20 GiB encrypted root EBS]
        end
        DATA <-->|Private cross-node AMQP and SQL paths| W1
        DATA <-->|Same shared services| W2
    end
```

**The cluster boundary encloses both machines; it does not mean the data is replicated across them.** The infrastructure node keeps interactive/data/control services together. The compute node hosts only the application consumer workload plus necessary node/system components. This reduces interference from monitoring/control-plane services on the measured consumer node, although shared database/network/VM performance still affects results.

`ec2-common/kustomization.yaml` adds `nodeSelector: {lab-role: compute}` to the worker, and infrastructure selectors to the API, publisher, frontend, migration, database/broker and monitoring. KEDA's Helm values place its components on infrastructure as well. A node selector is a constraint: if compute is down, the worker is not automatically free to move onto infrastructure. That is a conscious experimental placement choice, not a fault-tolerant workload migration policy.

Each node is an `m7i-flex.large`, with 2 vCPUs and 8 GiB memory. A vCPU is the VM's exposed CPU scheduling capacity, not a promise of a private physical core. M7i-flex performance characteristics and host sharing matter for sustained measurements; nominal vCPU counts do not establish a fixed CPU-throughput entitlement. The deployment plan records why the Free-plan-eligible x86 type was selected and why sustained CPU experiments require care.

Kubernetes **requests** tell the scheduler how much capacity to budget for placement; **limits** constrain runtime usage. The worker requests `500m` CPU and 96 MiB memory, and is limited to `500m` CPU and 256 MiB. `500m` means half of one CPU unit, not five hundred cores. MiB/GiB are binary memory units. Two workers therefore request one CPU unit in total and can each be throttled at their limit even when the VM has more nominal CPUs. Memory is not reserved as a separate VM; exceeding a memory limit can lead to an out-of-memory kill. See [Kubernetes resource requests and limits](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/).

Horizontal scaling adds replicas; vertical scaling gives a replica more resources. The demo changes worker replica count while keeping each pod's image and limits equal. It does not resize the VM or automatically buy a larger machine. If there is insufficient eligible node capacity, a desired second pod can remain Pending rather than magically providing throughput.

<a id="storage"></a>
## 16. Storage at every layer and why it is there

It helps to distinguish the logical data model from the physical bytes underneath it. PostgreSQL stores result bytes as database records. PostgreSQL's own files then live on a mounted filesystem, backed by the infrastructure node's EBS root volume.

```mermaid
flowchart TB
    CSV[CSV bytes and task completion records] --> PG[PostgreSQL tables and WAL]
    PG --> PM[Pod mount: /var/lib/postgresql/data]
    PM --> PV[Local-path persistent volume directory]
    PV --> FS[Infrastructure node filesystem]
    FS --> EBS[40 GiB encrypted gp3 root EBS]
    MQ[RabbitMQ durable queue/message files] --> QM[Pod mount: /var/lib/rabbitmq]
    QM --> QPV[Separate local-path directory]
    QPV --> FS
```

**The two PVCs are not extra EBS volumes.** PostgreSQL requests 2 GiB and RabbitMQ requests 1 GiB through K3s's `local-path` StorageClass. The provisioner creates node-local directories and PV/PVC bindings on the existing root filesystem. These requested sizes are not enforced disk quotas; actual usage competes with images, logs and the rest of the root disk. There is no installed EBS CSI driver dynamically creating a new cloud disk per claim.

A **StorageClass** describes how volumes are provisioned. A **PersistentVolumeClaim** asks for storage; a **PersistentVolume** represents the backing allocation. A pod mounts the volume at a container path. This storage is outside the disposable container writable layer, so replacing a pod can reattach the same data directory. `ReadWriteOnce` is a storage access mode, not a guarantee of one database process or replicated correctness.

PostgreSQL uses a write-ahead log, or WAL, to support crash recovery of committed changes under its storage configuration. RabbitMQ persists its own state on its volume. These mechanisms address their respective file formats; neither makes the node's local-path directory accessible as the same live filesystem on the other node.

### Why save CSVs in PostgreSQL

Our CSVs are small. Saving result bytes and task completion in the same database transaction gives a simple atomic boundary: a completed task and its artifact appear together. The API can enforce ownership and read the bytes without a shared worker filesystem or an additional object-storage consistency workflow.

The tradeoff is database growth, backup size and serving file traffic from PostgreSQL/API. For large reports, object storage would be a strong alternative, but a result-object write and a metadata commit would need a carefully designed protocol. The current choice prioritizes a small, auditable correctness mechanism over large-file storage economics.

| Data | Storage choice | Reason and lifetime |
| --- | --- | --- |
| Users, jobs, entries, requests, snapshots, tasks, outbox, CSVs | PostgreSQL on persistent local-path/EBS | Relational ownership and atomic acceptance/result transactions; survives relevant pod restarts and normal EC2 stop/start with retained disk. |
| Queue definitions/messages | RabbitMQ persistent local-path/EBS | Retain broker state across broker pod replacement/restart; still one broker. |
| Kubernetes objects and cluster secrets | Single-server K3s datastore on infrastructure root | Cluster management state, separate from business data. Bootstrap enables secret encryption at rest; privileged access still matters. |
| Prometheus time series | `emptyDir`, six-hour configured retention | Small temporary observability store; no durable archival guarantee. Export measurements before losing/replacing the pod or node session. |
| Grafana provisioned dashboards/data source | Versioned config mounted from ConfigMaps | Dashboards can be recreated from source. Ad hoc UI changes are not a durable source-controlled artifact. |
| Container images and runtime cache | Each node's root filesystem/containerd store | Needed to start pods without a registry; distinct from application result storage. |
| Raw experiments, logs and summaries | Host evidence directories; checksum-verified laptop export | Reproducible observations independent of a dashboard's temporary retention. |
| Private key, endpoint configuration and generated artifacts | Ignored laptop `artifacts/` paths | Operator access/output, not Git-tracked source or public assets. |

An `emptyDir` is tied to a pod, not a durable PVC; a container restart within a surviving pod and a replacement pod are different events. Do not rely on temporary monitoring storage as a long-term evidence backup. [Kubernetes volume semantics](https://kubernetes.io/docs/concepts/storage/volumes/) explains these lifetimes.

EBS is durable **block storage**, approximately the cloud equivalent of a disk device presented to a VM, and persists independently of whether the instance is currently running. It is AZ-scoped. [Amazon EBS volumes](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-volumes.html) describes this. In our template explicit instance termination deletes its root disk (`DeleteOnTermination: true`), whereas normal stop/start retains it. CloudFormation Retain protects against automatic instance deletion on stack deletion/replacement; it does not override an operator's explicit EC2 termination.

The verified PostgreSQL pod replacement and cold restart preserved existing data. That is evidence for those recovery paths. It is not an off-node backup, synchronous replica, multi-AZ failover, or recovery from deleting the root volume.

<a id="aws"></a>
## 17. The repository's actual AWS architecture

AWS provides **infrastructure as a service** here: virtual machines, a virtual network and disks. We retain responsibility for Ubuntu, K3s, PostgreSQL, RabbitMQ and application operations. A Region is a geographic AWS deployment area; an Availability Zone is an isolated location grouping within that Region. Both nodes are in **us-east-2, one AZ, us-east-2a**. Being two VMs does not establish two AZs or known physical-host separation.

```mermaid
flowchart TB
    LAP[Trusted laptop and current public IPv4] -->|SSH TCP 22 only| SG[Lab security group]
    IGW[Internet gateway and default route] --- SUB
    subgraph VPC[Dedicated VPC: 10.80.0.0/16]
        subgraph SUB[Subnet: 10.80.1.0/24 in us-east-2a]
            SG --> INF[Infrastructure EC2: 10.80.1.235]
            SG --> COM[Compute EC2: 10.80.1.43]
            INF <-->|Private cluster traffic| COM
            INF --- D1[40 GiB encrypted gp3 root]
            COM --- D2[20 GiB encrypted gp3 root]
        end
    end
```

**The addresses inside the nodes are private and stable for the retained instances.** Each node also receives an automatic public IPv4 while running for operator SSH and outbound access. These public addresses change after stop/start and must be rediscovered. The subnet has a route to an internet gateway, so it is a public subnet in routing terms; the application remains privately reachable through SSH because its ports are not exposed. Public subnet and publicly accessible application are not synonyms.

The dedicated CloudFormation stack is `timesheet-lab-ec2-20261201`. Infrastructure instance `i-0816a6bf79eb85242` is the K3s server; compute `i-0c50f15363d05f7c2` is the agent. A **VPC**, or virtual private cloud, is our isolated AWS network/address space. A **subnet** is an address range within one AZ. A **route table** decides where packets for destinations go; its `0.0.0.0/0` route sends non-local IPv4 traffic toward the internet gateway. A **security group** controls permitted traffic at the network-interface boundary; it is a separate mechanism from Kubernetes NetworkPolicy.

`infra/aws/lab.yaml` declares the VPC, subnet, gateway/route, security group, imported public SSH key, common launch template and two instances/disks. **CloudFormation** is AWS's infrastructure-as-code service: it manages declared resources and dependencies as a stack. The launch template holds common machine settings; it is not an Auto Scaling group. Cloud-init applies first-boot configuration from user data, including the systemd shutdown timer. Systemd is Ubuntu's service manager; it also keeps K3s running/restarting as configured.

The template requires IMDSv2 and sets a metadata response hop limit of one. **IMDS**, the instance metadata service at a link-local address, supplies VM metadata and can supply role credentials when an instance has a role. This lab attaches no instance IAM role because the application does not call AWS APIs. Pods are additionally blocked from metadata destinations. The hop limit is intentional here; workloads that actually require AWS metadata would need a different reviewed design, not a blind increase.

There is no NAT gateway, load balancer, Elastic IP allocation, ECR repository, managed database, managed queue or public ingress controller in the current stack. The internet gateway is not a NAT gateway: our instances have automatic public IPv4 mappings, avoiding a separate private-subnet egress appliance. No EC2 Auto Scaling group adds machines when KEDA changes pods.

### Scope, stop behavior and costs

The authorized temporary scope is two m7i-flex.large nodes, up to forty running hours per node over seven days, 60 GiB total encrypted gp3 and a **$20 AWS-credit allowance**, without a Paid-plan upgrade. The allowance is not a price estimate or an automatic spend cutoff. Official pricing estimation remained blocked by `DataUnavailableException`; neither a free-plan label nor a lagging credit balance establishes zero cost.

Each boot arms `lab-session-stop.timer` with `OnBootSec=2h`. It requests guest poweroff, and EC2's instance-initiated shutdown behavior is stop, preserving the disks. Restarting that timer does not reset the VM's boot time. Retained EBS continues consuming usage while instances are stopped. Planned cleanup is December 8; an expiry tag is metadata, not an automatic deletion scheduler.

The EC2 version preserves the original two-role K3s design while replacing VirtualBox host-only/NAT adapters with AWS private VPC addresses, route tables and security groups. It does not turn local-path PVCs into a managed database or transform process recovery into multi-AZ availability.

<a id="networking"></a>
## 18. Networking from a button click down to node packets

Networking is several layers solving different problems. An IP address identifies a network destination; a port identifies a listening service on that destination. TCP provides an ordered byte stream between endpoints. HTTP, PostgreSQL's protocol and AMQP use those streams for different application conversations. DNS maps names to addresses; it does not carry the CSV or authenticate the user.

### The private browser access path

```mermaid
sequenceDiagram
    participant B as Laptop browser
    participant S as Laptop SSH local forward
    participant H as Infrastructure SSH server
    participant F as Host kubectl port-forward
    participant K as Kubernetes API and kubelet stream
    participant N as Frontend pod
    B->>S: HTTP to 127.0.0.1:18080
    S->>H: Encrypted SSH tunnel over TCP 22
    H->>F: Connect host loopback listener
    F->>K: Authorized pod-forward stream
    K->>N: Forward to selected pod port 80
    N-->>B: Response along the same reverse path
```

**There are two forwards, not a public website endpoint.** The laptop's SSH `-L` listener forwards local 18080 to the infrastructure host's loopback 18080. The remote `kubectl port-forward service/frontend` selects a backing pod and opens a Kubernetes-authorized forwarding stream to it. The same pattern exposes Grafana at laptop 13000 and Prometheus at 19090. Browsing `127.0.0.1` means “this computer”; another computer cannot use your loopback URL as a shared public link.

Port-forwarding a Service is an operator access convenience, not the ordinary Service virtual-IP routing path used by pods. It is tied to selected pods/processes and can need reconnection after disruption. It must not be interpreted as proof that NetworkPolicy permits a normal unauthorized pod to connect. SSH host-key checks authenticate the server; the private SSH key authenticates the operator. Both matter when public IP addresses change.

The SSH leg encrypts transport from laptop to node. The Kubernetes administrative stream uses its own authenticated channel. Internal application SQL/AMQP/HTTP traffic has not been upgraded to application TLS in this lab; a private VPC and VXLAN encapsulation are not substitutes for application encryption in transit in a production threat model.

### Service names and pod-to-pod communication

A pod can be replaced and get a different IP. A Kubernetes **Service** supplies a stable name and virtual IP, and selects current eligible endpoints. CoreDNS answers names such as `postgres` within the application namespace. Service routing rules, normally implemented with kube-proxy's network rules in this K3s setup, direct traffic to backing pods; the Service is not itself a document-processing container. [Kubernetes Services](https://kubernetes.io/docs/concepts/services-networking/service/) explains this abstraction.

The full broker DNS name is `rabbitmq.timesheet-lab.svc.cluster.local`: service, namespace, service domain and cluster domain. A short `rabbitmq` lookup inside `timesheet-lab` works for application pods. KEDA runs in namespace `keda`, so that same short name resolves relative to a different namespace. The first scaling setup failed for exactly this reason; the corrected management endpoint uses the full name and the failure evidence was retained. A namespace naming rule became a real operational issue, not just a vocabulary item.

### The physical network and the pod overlay

```mermaid
flowchart LR
    W[Worker pod on compute] --> V[Pod virtual interface and node routing]
    V --> O[Flannel VXLAN outer packet]
    O -->|UDP 8472 over private 10.80.1.x addresses| I[Infrastructure node]
    I --> D[Decapsulate and deliver to destination pod]
    D --> P[PostgreSQL pod TCP 5432]
```

**This diagram separates the underlay from the overlay.** The AWS VPC network connecting the two EC2 interfaces is the underlay. Flannel supplies an overlay so pods on different nodes can communicate using pod addresses. VXLAN wraps an inner packet in an outer UDP packet, roughly like putting a letter inside a separately addressed envelope. The receiver removes the outer wrapper and forwards the original packet. The TCP SQL stream is inside this path; PostgreSQL is not suddenly using UDP as its application protocol.

This deployment leaves K3s's default pod/service ranges, normally `10.42.0.0/16` and `10.43.0.0/16`, distinct from the VPC `10.80.0.0/16`. Overlapping ranges would make routing ambiguous. The bootstrap discovers the EC2 private interface and pins node IP/Flannel to it; it does not copy a VirtualBox adapter name. Default Flannel VXLAN is encapsulation, not encryption. K3s documents the [network backends](https://docs.k3s.io/networking/basic-network-options) and its [CoreDNS/policy/service networking](https://docs.k3s.io/networking/networking-services).

### What each port is for

| Port / protocol | Purpose and exposure |
| --- | --- |
| 22 / TCP | Operator SSH from the current single public IPv4 `/32`. `/32` denotes exactly one IPv4 address. |
| 6443 / TCP | Kubernetes API/node registration, allowed only between the lab node security-group members. |
| 8472 / UDP | Private Flannel VXLAN node-to-node transport, never an internet entry point. |
| 10250 / TCP | Kubelet/node operations and metrics paths within the node group. |
| 80 / TCP | Frontend pod HTTP; accessible for the demo through forwarding, not public EC2 ingress. |
| 8000 / TCP | FastAPI, reached from frontend and permitted monitoring inside the cluster. |
| 5432 / TCP | PostgreSQL, permitted to API/publisher/worker/migration roles. |
| 5672 / TCP | RabbitMQ AMQP, permitted to publisher/worker roles. |
| 15672 / TCP | RabbitMQ management HTTP used by KEDA, not a consumer connection. |
| 15692 / TCP | RabbitMQ metrics for Prometheus. |
| 9001 and 9002 / TCP | Publisher and worker process metrics. |
| 9090 and 3000 / TCP | Prometheus and Grafana service ports; forwarded as laptop 19090 and 13000. |

### Security boundaries are layered

The EC2 security group rejects public app/database/broker/control-plane traffic. Kubernetes policies default-deny ingress to application-namespace pods, then allow specific roles and ports. The frontend's port-80 policy has no source selector, so it permits reachable sources at that policy layer; public reachability is still constrained by the AWS/forwarding arrangement. Namespaces alone do not enforce traffic isolation. K3s includes policy enforcement; Flannel alone is not a generic claim that every CNI implements NetworkPolicy.

The EC2 egress policy permits broad IPv4 egress except metadata destinations `169.254.169.254` and `169.254.170.2`; it is not a comprehensive deny-by-default outbound allowlist. NetworkPolicy rules are additive, so future broad policies need review. The live test confirmed an unauthorized pod could resolve service names but could not connect to PostgreSQL, RabbitMQ or metadata, while normal application access and a host metadata positive control worked.

Authentication still matters even on an allowed network path. Kubernetes Secrets are sensitive; base64 output is readable by anyone allowed to retrieve it. Bootstrap enables K3s secret encryption at rest, and EBS encryption protects stored disk blocks, but an authorized cluster administrator can still obtain runtime credentials. Application pods receive database/broker credentials, not AWS operator credentials or application JWTs for background processing. Monitoring uses its own Kubernetes ServiceAccounts/RBAC. No application JWT grants cluster administrative privileges.

The lab uses one shared `lab-secrets` object, mounted through `envFrom` into API/publisher/worker. That is convenient but exposes more keys to each role than it needs, including the JWT signing key. “Workers do not use user tokens” should not be confused with least-privilege secret distribution. A production design should separate per-role secret mounts and database permissions and review pod security/service-account defaults. The frontend has no need for those backend secrets.

<a id="scaling"></a>
## 19. KEDA, HPA and how one worker becomes two

Scaling starts with a question: **how much processing capacity should exist right now?** Our chosen signal is broker backlog, not the number of people on the website or a CPU threshold. More waiting work suggests that the current consumers are not draining demand quickly enough.

**KEDA**, Kubernetes Event-driven Autoscaling, extends Kubernetes so an external source such as RabbitMQ can supply a scaling signal. It installs custom resources and controllers plus an external-metrics adapter. A **ScaledObject** names the target Deployment and trigger configuration. **TriggerAuthentication** tells KEDA how to retrieve the broker management credentials from a Secret. A **CRD**, or custom resource definition, teaches the Kubernetes API what these new object types are.

**HPA**, the Horizontal Pod Autoscaler, is Kubernetes' controller for changing replica counts from metrics. In our 1–2 range, KEDA supplies the external metric and manages the HPA configuration; the HPA adjusts the worker Deployment. Deployment/ReplicaSet controllers create/remove pods, the scheduler assigns them to compute, and kubelet/containerd start them. The autoscaler does not itself execute CSV code.

```mermaid
flowchart LR
    Q[RabbitMQ exports queue] -->|HTTP management queue counts| K[KEDA scaler and external metrics adapter]
    K --> H[HPA desired replica decision]
    H --> D[worker Deployment replica count]
    D --> R[ReplicaSet and scheduler]
    R --> P[One or two Ready worker pods]
    P -->|Consume and ACK work| Q
```

**The arrow back to the queue completes the feedback loop.** Demand influences capacity; capacity changes demand by processing work. That loop takes time because metrics are sampled, decisions reconcile, pods start and readiness changes. Prometheus/Grafana independently observe it; our KEDA trigger reads RabbitMQ directly and does not rely on the Grafana dashboard to scale.

The actual policy in `infra/k8s/scaling/scaled-object.yaml` is:

| Setting | Value and interpretation |
| --- | --- |
| Trigger | RabbitMQ HTTP, `QueueLength`, queue `exports` |
| Outstanding count | Ready plus unacknowledged; `excludeUnacknowledged: false` |
| Target | Five outstanding messages per worker |
| Minimum / maximum | One / two replicas |
| Scale-up stabilization | Zero configured seconds; controller/metric/startup delays still exist |
| Scale-down stabilization | Sixty seconds, with one-pod-per-fifteen-second policy |

A useful approximation is `desired = clamp(ceil(outstanding / 5), 1, 2)`. `ceil` rounds up; `clamp` enforces the bounds. Thus zero work keeps one worker, five messages suggest one, six suggest two, and forty still cap at two. Actual HPA behavior also depends on metric availability, tolerance, recommendation history and controller timing. It is an explanatory formula, not a promise of instantaneous exact decisions. [KEDA's RabbitMQ scaler](https://keda.sh/docs/2.21/scalers/rabbitmq-queue/) and [HPA's control behavior](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/) provide the underlying mechanisms.

Why count unacknowledged messages? With prefetch one, some work has left the ready queue but is still processing. Looking only at ready messages can understate outstanding demand. This still does not include unpublished PostgreSQL outbox rows; a broker outage can produce zero visible broker backlog while accepted demand accumulates elsewhere.

The sixty-second downscale stabilization retains recent recommendations before reducing capacity, helping avoid **flapping**, repeated scale-up/scale-down around a threshold. The observed 2->1 delay is governed by the HPA behavior here, not KEDA's separate cooldown setting for scale-to-zero. Our minimum is one, so this experiment does not scale to zero. See the [ScaledObject specification](https://keda.sh/docs/2.21/reference/scaledobject-spec/).

Fixed-one and fixed-two runs deliberately remove the ScaledObject and its HPA before manual capacity changes. Otherwise a human/script and autoscaler would compete over the same replica count. Applying a static overlay alone does not automatically delete the earlier autoscaler; cleanup explicitly removes it and waits for readiness.

Finally, pod elasticity is constrained by the already provisioned compute node. Two pods are twice as many consumers, not twice as many machines, guaranteed twice the throughput, or half the AWS bill. Database contention, scheduling limits, serial admission, CPU caps, VM performance and the work's nature all affect the result.

**Scalability** asks how the system handles more load when resources increase. **Elasticity** asks whether allocation adapts as demand changes over time. Kubernetes replacing a crashed pod to maintain the same desired count is self-healing; KEDA/HPA deliberately changing that desired count is autoscaling. The demo exercises both behaviors and should name them separately.

<a id="observability"></a>
## 20. Observability and how to interpret the dashboard

**Observability** means using outputs from the system to understand its internal behavior. We use metrics for trends/counts, logs for specific events and database evidence for authoritative business outcomes. A green dashboard is useful, but it cannot replace checking whether every accepted task produced the correct artifact.

**Prometheus** periodically scrapes HTTP metrics endpoints and stores timestamped values as time series. A time series is a sequence such as queue depth at 02:30:00, 02:30:05 and 02:30:10. **Grafana** queries those series and draws panels; it does not generate the measurements or process timesheets. Our scrape/evaluation interval is five seconds. A short event between scrapes can be missed, so a chart's largest sample is not necessarily the physical peak.

```mermaid
flowchart LR
    A[API metrics on 8000] --> P[Prometheus]
    X[Publisher metrics on 9001] --> P
    W[Worker metrics on 9002] --> P
    R[RabbitMQ per-object metrics on 15692] --> P
    K[kube-state-metrics: declared and observed Kubernetes state] --> P
    C[Kubelet cAdvisor: container CPU and memory] --> P
    P --> G[Grafana panels]
    P --> E[Raw range-query evidence export]
```

**The arrows represent metrics collection, not work messages.** RabbitMQ reports ready/unacknowledged messages. Application processes expose counters, gauges and histograms using `prometheus-client`. Kube-state-metrics converts Kubernetes API object state into metrics such as desired/available worker replicas; it does not measure CPU. cAdvisor metrics describe running containers' resource usage. Prometheus accesses node cAdvisor paths through the authenticated Kubernetes API proxy using its monitoring ServiceAccount permissions.

A **counter** accumulates events, such as deliveries or ACK outcomes, until its process resets. A **gauge** is a current measured value, such as pending outbox rows. A **histogram** counts observations into duration buckets so queries can estimate distributions such as p95. p95 is a value at or below which roughly 95% of observations fall; it is not the average or maximum. A histogram-derived p95 is bucket/sample dependent, unlike calculating exact task latencies from saved timestamps.

| Question | Useful signals | Interpretation |
| --- | --- | --- |
| Is demand waiting? | RabbitMQ ready + unacknowledged; PostgreSQL outbox pending/age | Look at both queue and outbox. Broker-zero during an outage does not mean no accepted work. |
| Did capacity actually arrive? | Desired worker replicas and available/Ready workers | A desired second replica can precede a usable second consumer. |
| Is useful work completing? | DB-derived completed tasks, result rows/checksums, completion timestamps | Count unique tasks, not deliveries, retries or selected employers. |
| Are we recovering? | Worker restarts, redelivery/duplicate outcomes, error logs, backlog drain | A restart alone does not prove the result survived correctly. |
| What resources were used? | CPU-core rate, memory, desired/ready replica timeline | Integrate over comparable covered windows before claiming resource efficiency. |
| How long did users wait? | Accepted-to-commit timestamps and latency histograms | Distinguish one task's latency from whole-burst completion and sampling observation time. |

The dashboard panel currently titled **Unpublished requests** uses `lab_outbox_pending`, which counts unpublished task intents. One separate-mode user request can create several intents. Interpret the unit as outbox rows/tasks, not browser requests. The **Unique completed tasks** panel uses PostgreSQL-derived task counts refreshed by the publisher. Those gauges can become stale if PostgreSQL is unavailable; stale or missing is not zero.

Worker counters and histograms are in process memory. They reset on restart, and a crash can occur after database commit but before the corresponding measurement is scraped. Prometheus `rate`/`increase` functions account for observed counter resets, but cannot reconstruct an event never observed. For correctness and final completion time, use committed records and checksums. Logs such as `task_received`, `result_committed` and `injected_crash_after_commit` link a specific task to a failure; task IDs are kept out of metric labels to avoid creating an unbounded number of time series.

CPU usage expressed in cores is a rate of consumed CPU seconds over wall time. Integrating 0.5 cores for ten seconds gives about five CPU-seconds. Integrating replica count gives worker-seconds: two workers for sixty seconds means 120 worker-seconds. These are resource/allocation measures, not AWS dollars. Both EC2 instances remain provisioned throughout the pod-scaling demonstration.

<a id="deployment"></a>
## 21. How repository files become the running AWS system

The repository contains both the software and declarations describing how to run it. There is no automatic GitHub-to-AWS deployment pipeline in this prototype, and local Git commits do not upload code or update the cloud by themselves.

```mermaid
flowchart TB
    CF[infra/aws/lab.yaml] --> AWS[CloudFormation VPC, EC2 and EBS]
    BS[bootstrap-node.sh] --> K[K3s server and agent]
    AWS --> K
    B[backend and frontend Dockerfiles plus lockfiles] --> I[Built image archive]
    I --> C[Import images into each node's containerd]
    BASE[infra/k8s/base] --> KU[Kustomize renders manifests]
    OV[EC2 overlays and monitoring resources] --> KU
    KEDA[install-keda.sh and Helm values] --> EXT[KEDA custom types and controllers]
    C --> APPLY[Apply reviewed application manifests]
    KU --> APPLY
    K --> APPLY
    EXT --> APPLY
    APPLY --> GATE[Stateful readiness, Alembic migration, deployment rollout]
    GATE --> RUN[Serve users and run verified scenarios]
```

**Each arrow changes a different layer.** CloudFormation creates machines/network/storage. Bootstrap installs/configures K3s on those machines. Docker creates application images, which are imported into the runtime. Kustomize combines Kubernetes base definitions and environment-specific patches. Applying the result asks Kubernetes to reconcile workloads. Helm installs KEDA's packaged Kubernetes resources. The deployment gate waits for required initialization before treating the application as ready.

**YAML** is the structured configuration format in these manifests; indentation expresses nested fields. **Kustomize** transforms a base set of manifests through overlays, such as adding EC2 placement or changing replica count. It does not create AWS virtual machines. **Helm** is a Kubernetes package manager; a chart packages resources and configurable values. We pin Helm 3.22.1 and KEDA chart/app 2.21.1, checksum-check downloads and place its components away from the compute node.

| Repository area | Runtime consequence |
| --- | --- |
| `backend/src/timesheet_lab/api/` | FastAPI application in the `api` Deployment. |
| `backend/src/timesheet_lab/publisher/` | Outbox relay in the `publisher` Deployment. |
| `backend/src/timesheet_lab/worker/` | Consumer/result generation in the `worker` Deployment. |
| `backend/src/timesheet_lab/shared/` | Models, configuration, broker topology, snapshots, CSV rendering and metrics reused by all roles. |
| `backend/migrations/` | Alembic schema history run by `migrate-v1`. |
| `frontend/src/` and `frontend/nginx.conf` | Built browser assets and the frontend's API reverse proxy. |
| `infra/k8s/base/` | Namespace, ConfigMaps, process Deployments/Services, stateful storage and ingress policies. |
| `infra/k8s/overlays/ec2-common/` | Infrastructure/compute selectors, monitoring inclusion and metadata egress restriction. |
| `ec2-static-one/`, `ec2-static-two/`, `ec2-autoscale/` | One consumer, two consumers, or the same environment plus KEDA scaling resources. |
| `infra/k8s/scaling/` | Shared ScaledObject and TriggerAuthentication definitions. |
| `infra/monitoring/` | Prometheus/Grafana/kube-state-metrics workloads, scrape rules and dashboard provisioning. |
| `infra/aws/` | EC2 lifecycle, K3s/KEDA bootstrap, private credential initialization and isolated verification definitions. |
| `tools/`, backend `scenarios.py` | Operator controls and reproducible evidence, not public product operations. |

`deploy-application.py` creates independent random cloud credentials if the lab Secret is absent, and preserves it when already present. Replacing only a Secret does not magically rotate a database/broker's existing on-disk password; those services and their clients need coordinated rotation. The script applies fixed-one, waits for PostgreSQL/RabbitMQ, waits for migrations, then waits for the Deployments.

The three overlays share the same images, worker limits and placement. This keeps the comparison focused on allocation policy. A static render check can verify those declarations, but cannot prove live networking, successful scheduling or recovery. We separately ran actual PostgreSQL/RabbitMQ integration and deployed scenario checks.

For normal rehearsals, none of this bootstrap/build sequence repeats. Start the retained nodes, refresh public addresses, check readiness, establish browser forwards and run helpers. Rebuilding/reinstalling before a presentation introduces unnecessary variables. Application source changes would require a deliberate image rollout; operator helper Sync transfers only its four Python files to the host.

<a id="dependencies"></a>
## 22. Dependencies and tools with their reasons

The tables separate libraries embedded in the application from infrastructure and operator tooling. A library imported by Python is not necessarily a separate network service. A tool used to build or validate deployment is not necessarily required on the presentation laptop.

| Application dependency | What it does and why it is used |
| --- | --- |
| Python | Shared backend language, suitable for HTTP orchestration, SQL and deterministic CSV generation in a small auditable codebase. |
| FastAPI and Uvicorn | Route/serve HTTP requests. FastAPI integrates validation/OpenAPI; Uvicorn runs the application server. |
| Pydantic and email-validator | Parse/validate public data shapes and email syntax. Validation at the boundary prevents malformed input becoming an accepted task. |
| SQLAlchemy | Maps Python records/queries to relational operations, explicit sessions and row-locking transactions. It does not remove the need to understand PostgreSQL isolation. |
| Psycopg | PostgreSQL driver carrying SQL/parameters/results between Python and PostgreSQL. |
| Alembic | Applies versioned database schema changes so a running DB matches the code's expectations. |
| Pika | AMQP client chosen for direct visibility/control of confirms, manual ACK/NACK, prefetch and connection behavior. |
| PyJWT and Argon2 | Signed access-token encoding/verification and password hashing respectively; different security functions. |
| Standard Python csv/hashlib/zoneinfo plus tzdata | CSV quoting/encoding, byte fingerprints and timezone rules. Deterministic output and calendar interpretation do not require an external document-generation service. |
| prometheus-client | Exposes process metrics without inventing a custom metric transport. |
| HTTPX | HTTP client for scenarios/tests and data collection; the worker does not need it to talk AMQP. |
| React, React Router and TypeScript | UI state, client navigation and development-time type checks for the three operations. |
| Vite, Tailwind and npm | Build browser assets/styles from source with a locked dependency installation. |
| Nginx | Serve the built UI and proxy `/api` to FastAPI under one browser origin. |

| Infrastructure/operator tool | What it does and why it is used |
| --- | --- |
| PostgreSQL 17.7 | Relational system of record, transaction isolation, constraints, JSONB snapshots and atomic small-result storage. |
| RabbitMQ 4.2.1 | Explicit durable work queue and delivery/acknowledgement behavior that the failure scenarios can expose. |
| Docker and OCI images | Reproducible packaging of runtime/code/dependencies; Docker is the builder, containerd is the deployed runtime. |
| Compose | Convenient single-host development and real-service integration setup, separate from the evaluated K3s cluster. |
| K3s, kubectl and containerd | Kubernetes distribution, its administrative client and container runtime; handle orchestration, inspection and execution. |
| Flannel, CoreDNS, kube-proxy and policy controller | Pod connectivity, name resolution, stable Service routing and traffic enforcement. These solve different network layers. |
| Kustomize and Helm | Compose our own manifests/overlays and install packaged KEDA resources with pinned configuration. |
| KEDA and HPA | Translate RabbitMQ demand into a worker Deployment replica decision. |
| Prometheus 3.2.1, Grafana 11.6.0, kube-state-metrics 2.15.0 | Collect/query/display application/container/cluster state, separating demand, capacity and outcomes. |
| Ubuntu, systemd and cloud-init | Node OS, service/timer lifecycle and initial machine configuration. |
| EC2, EBS, VPC and CloudFormation | Actual VM compute, persistent disks, network boundaries and reproducible AWS resource declarations. |
| OpenSSH/SCP and PowerShell | Authenticated encrypted operator access, small file transfer and the tested Windows demo entry point. |
| uv, pytest, Ruff and Playwright | Locked Python installation, correctness/integration tests, source checks and real browser workflow tests. |
| cfn-lint and cfn-guard | Check CloudFormation structure/service rules and project-specific guardrails before deployment. They are validators, not evidence that workloads are healthy. |
| Git | Local history and reviewable source/configuration/evidence-summary changes; generated environments, private keys and raw artifacts are ignored. |
| AWS MCP and Agent Toolkit | Assisted operator access to AWS documentation/APIs and setup guidance. They are not components in the timesheet request path. The app does not depend on an AI assistant staying connected. |

No Celery framework hides worker acknowledgement policy; no in-process API background task replaces RabbitMQ. No Redis cache, object store, service mesh or external AI call is required by the present application. Each additional service would need a reason and another failure/security/operational boundary to explain.

<a id="helpers"></a>
## 23. What the helper scripts do and why they exist

A demo helper is an **operator program** that performs a known sequence of real actions, checks the resulting state and saves evidence. It is not a simulated version of the system. Using a script makes timing and correctness checks more repeatable than clicking arbitrary controls and assuming a chart looks right.

The tested laptop entry point is `tools/demo.ps1`. It uses the existing SSH key and authenticated host keys; no local Kubernetes admin config or AWS CLI is needed for its application/demo actions. Starting/stopping the retained EC2 instances remains an AWS console/operator action described in [LIVE_DEMO.md](LIVE_DEMO.md).

| Action | Actual behavior and reason |
| --- | --- |
| `Configure` | Accept fresh instance public IPs, rebind the original trusted host keys, and write ignored local connection settings. Stops stale-IP confusion without disabling host verification. |
| `Sync` | Copy the four Linux demo/helper files to the infrastructure checkout. Preserves images, data, secrets and deployment configuration. |
| `Status` | Check nodes, deployments, stateful services, PVCs, metrics API, fixed-one/no delay, pending work and remaining shutdown time. A listed failed check needs resolution before presenting. |
| `Serve` | Maintain frontend/Grafana/Prometheus pod forwards on infrastructure plus the laptop SSH forwards. Keep the terminal open; close normally when finished. |
| `Recovery` | Run the real crash-after-commit/redelivery and broker-outage/outbox scenarios, verify results and restore the baseline. |
| `FixedOne`, `FixedTwo` | Run equal forty-task, two-second-delay workloads at fixed consumer counts, recording completion/throughput and available queue samples. |
| `Scaling` | Run the same workload with KEDA; verify two workers become Ready, work completes, then capacity returns to one. |
| `Reset` | Restore broker/one worker, remove the lab autoscaler and delay, wait for work/readiness; preserve all application records/volumes. |
| `Shell` | Enter the infrastructure host for operator inspection such as node/pod placement; it does not authenticate as an application user. |
| `CopyGrafanaPassword` | Retrieve the credential privately into the clipboard. Use before screen sharing; the password is not printed. Clipboard mutation itself was not exercised in verification. |
| `Export` | Archive EC2 evidence, download it into ignored laptop artifacts and compare remote/local SHA-256 before reporting success. |

On Linux, `demo_control.py` implements readiness, reset and browser forwarding. `kubernetes_demo_support.py` provides the exclusive operator lock, unique run directories, private helper ports, signal handling and baseline restoration. A Linux advisory lock prevents two participating helpers/resets from changing the lab simultaneously. It does not prevent an administrator using unrelated kubectl commands, or a browser producing extra traffic; operator discipline still matters.

`verify_kubernetes_recovery.py` creates an isolated synthetic user and uses real API/SQL/operator calls to arm and verify the failure windows. `verify_kubernetes_scaling.py` supports automatic/fixed modes, a disclosed delay and checksum downloads. Both refuse competing autoscalers/unfinished work at the start, use separate random loopback frontend ports so they can coexist with the visible browser, keep fresh evidence directories and restore one ready worker. Their disposable application accounts' requests deliberately do not appear in your presentation user's history.

Cleanup is implemented in `finally` with handled interruption paths. A forced kill, host failure or EC2 shutdown can still interrupt cleanup; reconnect, inspect, Reset and Status instead of treating a missing terminal as proof of a clean baseline. A deliberately interrupted run is saved as failed, not silently promoted to success.

### Other tools in the repository

| Tool | Purpose and when to use it |
| --- | --- |
| `timesheet-scenarios seed` in backend `scenarios.py` | Create/reuse a synthetic account and four named jobs, populate only empty non-empty-designated jobs, retain one intentionally empty job. Useful for the broader evaluation dataset. |
| `timesheet-scenarios burst` | Submit real exports, save admission/request/task IDs and sampled state, verify downloaded bytes against the accepted snapshot, calculate completion and latency. It is a serial producer; measure admission overhead before claiming worker saturation. |
| `tools/labctl.py` | Explicit Compose/Kubernetes scaling, bounded broker outage and one-shot crash arming; keeps timestamped operator markers. Requires suitable operator/database access. |
| `tools/verify_recovery.py` | Functional crash/broker recovery checks for the Docker Compose environment, not the EC2/K3s deployment driver. |
| `tools/capture_metrics.py` | Save raw Prometheus range queries for CPU, memory, replicas, queue and outbox over a chosen comparable window. Missing series stay missing. Its default port differs from the laptop demo's 19090, so pass the proper URL. |
| `tools/verify_ec2_manifests.py` | Render manifests and assert placement, equal workers, fixed/scaled separation and metadata policy. No live firewall/capacity claim follows from rendering. |
| `tools/generate_openapi.py` | Regenerate or check the HTTP contract snapshot from the application definitions. |
| `infra/aws/bootstrap-node.sh` | Install a checksum-verified pinned K3s binary, configure the actual private interface/role and systemd service, refuse incompatible existing setup. Initial provisioning, not every rehearsal. |
| `infra/aws/install-keda.sh` | Install checksum-verified Helm/KEDA with reviewed placement and bounded release history. Initial setup, not a required live-demo step. |
| `infra/aws/deploy-application.py` | Preserve/create credentials, apply the EC2 fixed-one overlay and wait for stateful/migration/deployment gates. |
| `integration-check.yaml`, `network-check.yaml` | Temporary isolated real-service tests and unauthorized-connectivity checks; remove their temporary Jobs/policies afterward. |
| Frontend Playwright workflow | Use a real browser against the local stack or EC2 tunnel, testing signup, job/entry workflow, output modes, empty file, download and responsive screenshots. |

The dedicated PostgreSQL integration fixture truncates **test** tables and refuses database names without `_test`; the test broker queue is separate. It must never target the presentation database. Correctness tests and a demo reset are very different operations: Reset does not truncate your data.

<a id="demo"></a>
## 24. What each demo scenario is supposed to surface

The live demo should answer an engineering question at every stage. “A command passed” is less useful than explaining the state transition that makes it pass.

### Normal user workflow

Show jobs, one eight-hour entry, two selected jobs, separate files including an empty successful result, and one consolidated file. This surfaces selection semantics, request-versus-task count and owned downloads. Explain that the UI is the way a user initiates work, while the reliability mechanism lives behind the Generate button. The actual browser workflow passed in UTC and America/Chicago.

### Worker crash after commit and before ACK

The helper pauses consumers, accepts one export, arms its pending task and restores the worker. The worker commits, clears the one-shot flag and exits 86 before ACK. Kubernetes restarts the container, RabbitMQ redelivers, and the replacement finds the existing result. The helper requires restart/redelivery evidence, exactly one result and correct file bytes, then restores the baseline.

Point to **the committed result**, not only a restart count. The behavior demonstrates idempotent persistence across a real ambiguous acknowledgement window. It does not show all possible worker crashes, replicated databases or exactly-once computation.

### Broker outage while the API accepts work

The helper scales RabbitMQ to zero, waits for its pod to disappear, accepts three exports, verifies three unpublished outbox rows and checks API readiness. It restores RabbitMQ and verifies all three requests produce correct results. During the outage the API keeps its acceptance capability because PostgreSQL is available. Completion waits for broker restoration.

The chart to explain is outbox depth/age followed by publication and queue drain. A broker queue that cannot be scraped during downtime is **unavailable telemetry**, not a measured zero. The restoration is intentionally operator-controlled in the scenario; do not call it automatic broker failover.

### Fixed one versus two workers

The helper submits ten separate-mode requests across four empty jobs, producing forty tasks. It adds a two-second delay to each new result so concurrency is observable. Each condition uses the same per-pod limits and equivalent workload. One worker processes tasks serially; two can process two at a time. Both still share one compute VM and the same database/broker.

This surfaces how concurrent consumers reduce elapsed processing under a controlled latency-heavy workload. The delay is not hidden real CSV complexity. A sleep releases execution time rather than consuming CPU continuously, so the observed near-twofold difference does not prove CPU-bound scalability.

### Automatic allocation and return to baseline

The same forty tasks create a backlog. KEDA/HPA requests two replicas, two worker pods become Ready, backlog drains and after stabilization the count returns to one. The helper waits for that entire 1->2->1 path and verifies every artifact. Use the waiting interval to explain metric sampling, readiness and downscale stabilization; the system is not “stuck” merely because two pods remain briefly after completion.

A good narration is: “Demand changes the desired capacity; the scheduler and runtime turn that decision into actual consumers; completed and acknowledged work reduces demand; stabilization prevents immediately oscillating back down.”

### Supporting checks and fallback

We also verified PostgreSQL pod replacement with preserved result checksums/PVC identity, a cold stop/start retaining earlier results, unauthorized pod denial and visible monitoring targets/series. These support specific persistence/isolation claims; avoid replaying destructive initialization before class. If venue networking fails, show the locally saved measurements/screenshots/CSV as **recorded evidence** while clearly identifying the unavailable live path.

<a id="results"></a>
## 25. What we measured and what remains unproven

Three recovery, three fixed-one, three fixed-two and three automatic runs passed sequentially on the EC2 lab on December 1. All twelve passing summaries include successful baseline restoration. The raw details and exact run directory names are in [LIVE_DEMO_RESULTS.md](LIVE_DEMO_RESULTS.md).

| Condition | Mean completion over three runs | Completion range | Mean unique-task throughput |
| --- | --- | --- | --- |
| Fixed one worker | 88.87 seconds | 88.75–89.04 seconds | 0.450 tasks/second |
| Fixed two workers | 44.77 seconds | 44.67–44.88 seconds | 0.894 tasks/second |
| Automatic one–two workers | 53.11 seconds | 52.87–53.42 seconds | 0.753 tasks/second |

These nine allocation trials each used forty header-only CSV tasks and a disclosed two-second delay. Completion is workload start immediately before the first submission to the latest unique result's committed timestamp. It includes admission/publication/queueing, but not initial rollout or final cleanup. Both nodes reported synchronized clocks. These are small, controlled latency/concurrency observations, not a general production benchmark.

Automatic work finished in roughly 53 seconds, while the entire helper took approximately 111–113 seconds because it also waited for scale-in and cleanup. Recovery helpers took approximately 31–32 seconds each. Plan the presentation around total helper duration, not only work completion time.

Final pre-stop state retained **502 results**, zero unfinished tasks/outbox and fixed-one. Those 502 rows are accumulated history across earlier verification, browser workflows, rehearsals and an interruption test; they are not the denominator of a single throughput run. The deliberate interruption was preserved as a failed run and is separate from the twelve passing scenarios. Before that, the cold restart retained the earlier 84 results.

The verified boundary is process/pod recovery and ordinary retained-instance restart. Permanent infrastructure-node/root-volume loss, AZ outage, replicated broker/database failover, multi-tenant hostile administration, large-file scaling, long-duration sustained CPU behavior and dollar savings were not established. CPU/resource-efficiency comparison and burst-idle-second-burst evaluation remain further work in [EVALUATION.md](EVALUATION.md). M7i-flex performance, producer serialization, per-pod CPU limits and shared services would need to be controlled or explicitly analyzed.

### How to make the next evaluation stronger

Freeze input size/content, request arrival schedule, mode, limits, image digests, prefetch, scaling settings and observation window. Warm the same images and fixed capacity before measuring. Rotate condition order and repeat enough to report variation. Verify every accepted task's terminal state and artifact; keep failed/timeout evidence instead of deleting inconvenient cases.

Measure queue/outbox together, desired and actual capacity separately, and resource use over the same time horizon. For CPU-bound evaluation, replace the sleep with representative larger CSV inputs or a calibrated disclosed compute loop, and verify the producer/database do not dominate. For an elasticity-efficiency study, use a fixed burst -> idle -> second burst schedule and integrate worker/CPU-seconds over that fixed interval. Do not infer cloud cost reduction solely from fewer worker pods while both EC2 instances remain running.

<a id="walkthroughs"></a>
## 26. Five end-to-end explanations you should be able to give

### A. Follow one Generate click to a download

The React page sends selected job IDs, dates and mode through Nginx to FastAPI with a bearer token. FastAPI authenticates the caller, validates the input and owns the export acceptance transaction. It copies a consistent set of job/entry values, creates task/outbox rows and commits before returning 202. The publisher later confirms task publication. A worker receives the ID, reads the saved snapshot, generates the CSV and commits bytes plus completion. It then ACKs. The browser's next poll sees the completed task; an authenticated download returns bytes from PostgreSQL through API/Nginx and the private tunnel.

The result is not returned from RabbitMQ, placed on a shared worker directory, or computed inside React. Polling delay affects when the screen notices completion, not the authoritative database completion timestamp.

### B. Follow a worker replacement

The original container exits. Kubelet restarts containers according to pod policy; if a pod is removed, the Deployment/ReplicaSet maintains the desired count by creating a replacement pod and the scheduler places it on compute. A new process loads the same imported image/configuration. RabbitMQ detects the lost connection and redelivers unacknowledged work. The application consults task/result state to decide whether to compute or deduplicate. Kubernetes restores execution capacity; PostgreSQL constraints and application transaction rules restore the correct business outcome. Neither layer substitutes for the other.

### C. Follow a backlog into a new pod

Forty task intents become confirmed broker messages. Ready plus unacknowledged count exceeds the per-worker target. KEDA's RabbitMQ metric reaches HPA, which changes the Deployment's desired replicas. The second pod must be created, fit the compute node and start the worker before it contributes. Each consumer receives one delivery at a time. Work drains, the metric drops, and after stabilization HPA returns the count to one. The removed worker tries to drain; any forced interruption remains safe only through commit-before-ACK and idempotent handling.

### D. Follow a database write to persistent bytes

A worker's SQL insert/update reaches PostgreSQL over its Service/private pod network. PostgreSQL commits its transaction according to its WAL/storage rules. Its data files are under a mounted PVC directory on infrastructure's filesystem, which is backed by encrypted gp3 EBS. Replacing the PostgreSQL pod can remount the same local-path data. Stopping the retained EC2 instance preserves the disk. Terminating it deletes that root by the configured policy. Copying a CSV result into PostgreSQL is not itself a separate off-node backup.

### E. Follow a source change to cloud behavior

Editing a backend Python file changes source only. A deployed application change needs the locked build, new image identity, transfer/import or registry distribution, and a Kubernetes rollout. Editing a Kubernetes manifest changes desired configuration only until it is applied. Editing CloudFormation changes infrastructure declarations only until reviewed/executed. A local Git commit records a change but does none of these deployments by itself. Demo helper Sync is a narrower host-script transfer, and it deliberately avoids rebuilding application images or replacing secrets.

<a id="readiness"></a>
## 27. Study checkpoints, common misconceptions and quick vocabulary

After chapters 1–8, try explaining why one selected empty job still gets a result, why separate and consolidated mode have different task counts, and why editing an entry cannot change an already accepted export. After chapters 9–12, identify the three acknowledgement/commit boundaries and predict the outcome of a crash immediately before or after each. After chapters 13–19, trace the difference between adding a pod, adding a VM, moving a disk and replicating data. After chapters 20–25, explain what each measurement can and cannot prove.

These are reading checkpoints, not the start of the requested oral drilling. When you say you have absorbed the guide, later rounds can progress from a plain-language story to failure reasoning, deployment/network interpretation and engineering tradeoffs. Comfort with the core decisions matters more than memorizing ports or reproducing every API field.

| Tempting claim | More accurate explanation |
| --- | --- |
| “We have two clusters.” | One K3s cluster, two nodes. Namespaces are scopes inside it. |
| “KEDA launches another EC2 worker.” | KEDA/HPA changes application worker pods on the existing compute VM. |
| “The queue guarantees exactly once.” | Delivery can repeat; task state/constraints make one result authoritative. |
| “202 means the CSV is ready.” | 202 means acceptance committed; completion is a later task state. |
| “Publisher confirmation means the report finished.” | Confirmation covers broker acceptance, not consumer completion. |
| “A snapshot is a database backup.” | The export snapshot is saved input values; it is not an EBS backup or database replica. |
| “StatefulSet means replicated and highly available.” | It supplies identity/storage association; our database and broker each have one replica. |
| “A private IP encrypts traffic.” | Reachability/isolation and encryption are different properties. |
| “Grafana scales the system.” | Grafana displays; KEDA/HPA controls replicas using RabbitMQ metrics. |
| “Zero broker queue means no work.” | Work may be unpublished in the outbox, in flight, or telemetry may be unavailable. |
| “Two workers prove 2x CPU performance.” | The measured workload uses sleep; it demonstrates latency/concurrency under those settings. |
| “Stopping means all costs stop.” | Retained storage still consumes usage; no hard dollar cutoff was implemented. |

Additional vocabulary you will encounter in code/configuration:

| Term | Meaning to keep in mind |
| --- | --- |
| Reconciliation | A controller repeatedly moves observed state toward declared state. |
| Failure domain | Resources that can fail together, such as one node, disk or AZ. |
| Race condition | Outcome depends on timing between concurrent operations; locks/constraints guard the final result. |
| Row lock | Database coordination restricting concurrent modifications of a selected record. |
| Backpressure | Demand outruns current processing; queues expose/absorb the backlog, but finite storage still needs limits. |
| Poison message | Input that repeatedly fails and should be diagnosed/dead-lettered rather than retried forever. |
| Jitter | Random variation added to retry waits to avoid synchronized retry bursts. |
| Grace period | Time allowed for orderly termination before a forced stop. |
| Underlay / overlay | Machine network carrying the encapsulated logical pod network. |
| CIDR | Address-range notation; a larger suffix length specifies a smaller IPv4 set, with /32 one address. |
| Endpoint | A destination address/port; Kubernetes also tracks which pod destinations back a Service. |
| Control plane / data plane | Management decisions versus application work/traffic. Neither name describes a physical second network by itself. |
| IAM / RBAC | AWS permission system versus Kubernetes API permission system; neither is the application's ownership JWT model. |
| Rollout | Replace/update a workload's pod template instances under controller management. |
| Throughput / latency | Work completed per unit time versus elapsed time for an individual operation. |
| Deterministic | Same accepted inputs/settings produce the same output bytes. |

<a id="alternatives"></a>
## 28. Alternative cloud designs and the engineering tradeoffs

The right architecture depends on what we want to optimize. For this course demonstration, keeping Kubernetes, RabbitMQ and failure boundaries visible is valuable. For a small real timesheet product, operating every platform component ourselves would need a separate justification. Managed infrastructure can reduce operations, but it does not remove ownership, accepted-work atomicity, retries or result correctness.

The alternatives below are **design studies, not deployed resources or a request to migrate the lab**. Actual new-experience plan eligibility, selected-Region support, permissions, current pricing and operating scope would need checking before implementation. None of these comparisons authorizes a Paid upgrade or new spending.

### 28.1 A simpler synchronous application

One web service and PostgreSQL could generate small CSVs during the HTTP request. This removes the publisher, broker, worker allocation controller and several deployment/monitoring responsibilities. The simplest initial product can be the better engineering decision when files are predictably tiny and request latency is acceptable.

The tradeoff is that long or bursty generation competes with interactive requests and is tied to web timeouts/process lifetime. Making it asynchronous with an in-memory background callback would not preserve the durable accepted-work mechanism we study: losing that process can lose its scheduled work. Simplicity is a legitimate alternative; pretending a transient task list has the same guarantees is not.

### 28.2 Keep K3s but use managed stateful services

We could keep our API/publisher/worker images and Kubernetes allocation experiment while moving PostgreSQL to a managed PostgreSQL service and RabbitMQ to managed Amazon MQ. This reduces direct responsibility for database/broker host lifecycle and offers configured backup/availability options. It also introduces service-specific networking, permission, cost and operational constraints.

For a production migration preserving the current PostgreSQL transaction/locking semantics, **evaluate Aurora PostgreSQL as the primary managed-engine path**, with RDS for PostgreSQL as the credible alternative when standard community-engine portability and small-workload economics matter more than Aurora's storage/capacity model. The choice must preserve the actual SQLAlchemy/Alembic schema, JSONB, constraints, REPEATABLE READ and `FOR UPDATE SKIP LOCKED` behavior; “PostgreSQL-compatible” alone is not a migration test. A different SQL/key-value engine would be a refactor, not a transparent hosting change.

Managed does not mean every availability option is automatically enabled. For example, an RDS Multi-AZ DB instance explicitly adds a synchronous standby in another AZ and failover support; that standby is not a read-scaling replica. [RDS Multi-AZ behavior](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZSingleStandby.html) describes this distinction. Aurora serverless capacity can scale within configured/version-supported bounds; scale-to-zero depends on supported engine/settings, not the word serverless alone. [Aurora PostgreSQL](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.AuroraPostgreSQL.html) is a different managed storage/operations model from our single PostgreSQL pod.

[Amazon MQ](https://docs.aws.amazon.com/amazon-mq/latest/developer-guide/welcome.html) would let us retain RabbitMQ/AMQP concepts with managed broker infrastructure. It would not make consumer ACK-before-commit safe, remove duplicates or supply database atomicity. We would still test the chosen broker deployment mode, queues, client reconnection and network access. This path preserves more application code while trading platform visibility/control for managed operations.

### 28.3 EKS instead of operating K3s ourselves

**Amazon EKS** is managed Kubernetes. AWS manages the Kubernetes control plane; node/application responsibility depends on whether we use managed node groups, Fargate or a mode that also manages node capacity. The same broad Deployment/Service/Secret/NetworkPolicy/CRD concepts remain relevant, but storage/network integration and supported versions/configuration must be reviewed. [EKS's management models](https://docs.aws.amazon.com/eks/latest/userguide/what-is-eks.html) separate standard control-plane management from Auto Mode's broader infrastructure management.

EKS would be appropriate if Kubernetes portability, operators such as KEDA and a larger platform ecosystem are product requirements. It removes our single self-hosted API-server machine as a control-plane operations burden, but it does not make one PostgreSQL pod on one disk highly available. Moving all business state to a single-node PVC would preserve that weakness. Control-plane charges, cloud permissions and greater configuration scope are material for a temporary two-node class lab.

### 28.4 ECS/Fargate for container services without Kubernetes operations

```mermaid
flowchart LR
    B[Browser and hosted static frontend] --> A[API container service]
    A --> P[(Managed PostgreSQL)]
    X[Publisher container service] --> P
    X --> Q[Managed RabbitMQ or SQS]
    Q --> W[Worker container service on Fargate]
    W --> P
    M[Queue metric and service autoscaling] --> W
```

**This is the same application separation with a different scheduler/runtime management model.** ECS maintains container tasks/services, and Fargate supplies their compute without us managing an EC2 node fleet. An ECS task is a container execution unit, not automatically the same thing as our export task. The API, publisher and consumers can remain independent services. [Fargate's compute model](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html) describes the server-management reduction.

This would be my first container-platform direction to evaluate for a small production version **if operating Kubernetes itself is no longer a requirement**. The existing Python roles are long-running processes that fit containers, so this can preserve more code than a function rewrite while reducing cluster administration. Queue-driven ECS service scaling would replace our KEDA/HPA configuration; an ALB/HTTPS or another reviewed front door would replace laptop tunnels for actual users.

The tradeoffs are service/task/network/IAM configuration, compute minimums and billing, supported storage patterns, startup/drain behavior and greater AWS coupling. Fargate being serverless means the operator does not manage the host fleet; servers still exist, and long-running provisioned services still consume resources while idle. An alternative ECS EC2 capacity-provider design gives more host control but returns some node-management responsibility.

### 28.5 A serverless event-driven redesign

```mermaid
flowchart LR
    B[Static frontend and HTTPS delivery] --> G[API Gateway]
    G --> A[Python Lambda API handlers]
    A --> P[(Managed database: accepted state and outbox)]
    X[Outbox relay] --> P
    X --> Q[SQS work queue]
    Q -->|Lambda event source mapping| W[Python Lambda generation handler]
    W --> P
    W --> S[S3 artifacts if files become large]
    A -->|Owned download authorization| S
```

**The diagram replaces always-running consumer pods with event-triggered executions.** API Gateway supplies an HTTP front door. A Python Lambda handler processes API requests or queued generation work. SQS supplies a managed queue. An event source mapping polls SQS, batches records and invokes the generation handler. These are Lambda **event functions** for Python/event handlers; a Node.js web-server-specific form factor is not a drop-in description of our Python processes.

For the small, intermittent, queue-triggered generation represented by this prototype, **Lambda event functions with On-Demand capacity and SQS are the serverless path to evaluate**. They can reduce idle compute management and move queue polling/scaling into managed services. If future work requires long-running CPU-heavy rendering, particular binaries/resources or unsuitable execution durations, container workers may be a better fit. Limits/quotas and actual workload behavior need verification rather than assuming every Python process can simply become a handler.

SQS uses visibility timeouts and deletion to manage successful processing. If processing fails or the success response is lost, a message can become visible again. Lambda's event source integration deletes successfully handled messages; batch failures need partial-batch handling so one failed record does not unnecessarily replay all the successful ones. **Idempotence remains necessary.** [Lambda with SQS](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html) explicitly describes at-least-once processing and batch/retry behavior.

The outbox problem also remains if an API writes a managed database and sends SQS separately. Using Lambda does not make those separate calls atomic. A relational outbox relay can preserve the current pattern; a change-data-capture/stream design is another option with its own ordering, duplicate and checkpoint semantics. A managed function timeout is not a safe reason to ACK/delete a message before its result is committed.

The database is a separate decision from compute. Keeping managed PostgreSQL preserves relational constraints and much of the data logic. DynamoDB could suit carefully designed key-based access patterns and conditional writes, but would require remodeling joins, ownership constraints, snapshots and transactional boundaries; it is not a connection-string replacement. This app's current relational model and concurrency requirements favor preserving PostgreSQL for a low-risk migration. We should not add a second database just to display more cloud logos.

### 28.6 S3 for artifacts and the new consistency problem it creates

S3 is **object storage**: applications put/get byte objects identified by keys, rather than mounting an ordinary database disk. It is useful when artifacts are large, retained independently or served without streaming every byte through the API/database. The API can authorize access and issue a short-lived presigned URL—a temporary signed permission for a particular object—after checking ownership. [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) describes the object model.

But now “upload CSV” and “mark task completed in PostgreSQL” are separate writes. A robust design might use an immutable object key derived from task ID, upload/verify the object first, then commit metadata/checksum/completion, and reconcile orphan objects after failures. Retrying must reuse/verify the same task-specific output rather than creating unlimited unrelated objects. Strong storage consistency does not create an atomic transaction spanning S3 and PostgreSQL. Our tiny-result database choice deliberately avoided that extra protocol.

### 28.7 Multi-step orchestration and other broker choices

If document generation evolves into extraction -> validation -> rendering -> signing -> delivery, a workflow orchestrator such as [Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/welcome.html) becomes useful for explicit steps, retries, waits and progress. Today one snapshot-to-CSV task does not need that extra state machine. A workflow engine can coordinate steps, but each external side effect still needs a safe retry/idempotency design.

SQS is a managed work-queue alternative; RabbitMQ provides direct AMQP/ACK/exchange visibility and portability useful for this course. Kafka-style retained logs suit replayable event streams and multiple independent consumer groups; they would introduce partition/offset/ordering operations for a workload that presently needs competing consumers and one result per task. A cache such as Redis would not automatically replace the authoritative relational database or make transient background tasks durable. Choices should follow access/delivery semantics, not a belief that one popular cloud component is universally superior.

### 28.8 How to defend the architecture choice

| Design | Main benefit for this system | Main tradeoff |
| --- | --- | --- |
| Current EC2 + K3s + self-hosted PostgreSQL/RabbitMQ | Visible infrastructure/control/failure behavior, portable concepts, precise experiments | We operate the entire stack; single-node stateful/control-plane limits. |
| K3s with managed database/broker | Preserve orchestration/consumer code while reducing stateful-host operations | Managed-service networking, costs, availability configuration and migration testing. |
| EKS with reviewed stateful services/storage | Retain Kubernetes ecosystem with a managed control plane | Platform/cost scope beyond the minimal class lab; business-state HA still needs design. |
| ECS/Fargate + managed PostgreSQL/queue | Reuse long-running container roles with less cluster administration | Replace Kubernetes/KEDA controls with AWS service concepts and review idle/scale/drain behavior. |
| API Gateway + Lambda + SQS + managed persistence | Event-triggered capacity and less always-on worker management | Handler rewrite, timeouts/batching/concurrency/connection pressure, duplicates and transaction boundaries remain. |
| One synchronous service + PostgreSQL | Lowest conceptual/operational complexity for tiny predictable CSVs | Interactive latency/process lifetime tied to generation; fewer resilience/elasticity mechanisms exposed. |

For **this demonstration**, keep the verified stack and explain its limits; changing platforms before the talk would invalidate the tested path. For **a small production product retaining the current implementation**, first evaluate ECS/Fargate with managed PostgreSQL and a managed queue, because it preserves the separate roles while reducing node/cluster work. For **a deliberate intermittent-workload redesign**, evaluate Python Lambda event functions with On-Demand capacity and SQS, while keeping the acceptance/result invariants explicit. If Kubernetes itself is a product requirement, EKS becomes the more relevant managed-platform comparison.

The enduring design is the set of guarantees: authenticate the owner, capture stable inputs, commit accepted intent durably, tolerate duplicate delivery, commit one authoritative result before acknowledging work, and measure actual capacity and outcomes. The cloud services can change; those engineering obligations remain.

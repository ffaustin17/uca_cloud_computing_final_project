// Submission sequence: scenario -> concept/mechanisms -> actual lab/evidence -> AWS considerations -> conclusion.
// Presenter timing and operational cues exist only in notes, never as slides.
import {text,rect,node,link,segment,table,rowFlow,chart} from './build_concise_slides.mjs';
import {makeSpeakerNotesParagraphs} from 'file:///C:/Users/fabri/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations/container_tools/artifact_tool_utils.mjs';
const C={bg:'#F7F7F4',ink:'#222624',muted:'#626862',rule:'#C4C8C2',accent:'#586762',pale:'#E4E8E2',white:'#FFFFFF'};
const ROOT='C:/dev/projects/uca_cloud_computing_final_project';
const D=n=>`${ROOT}/docs/${n}`;
const refs={
 confirms:'https://www.rabbitmq.com/docs/4.2/confirms',
 consumers:'https://www.rabbitmq.com/docs/4.2/consumers',
 queue:'https://www.rabbitmq.com/docs/4.2/queues',
 quorum:'https://www.rabbitmq.com/docs/4.2/quorum-queues',
 sqs:'https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html',
 dlq:'https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html',
 fargate:'https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html',
 s3:'https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html',
 rds:'https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZSingleStandby.html',
 claims:'https://www.postgresql.org/docs/17/sql-select.html',
 keda:'https://keda.sh/docs/2.21/scalers/rabbitmq-queue/'
};
export const slides=[];
function add(n,title,subtitle,type,section,short,full,core,transition,detail=[],operator=[],sources=['PRESENTATION_STORY.md','SYSTEM_GUIDE.md']){slides.push({n,title,subtitle,type,section,short,full,core,transition,detail,operator,sources});}

add(2,'Month-end reports arrive together','A timesheet request is a small example of a broader document-generation problem','scenario','Problem',35,60,
 ['Imagine someone who works for several employers. At the end of a reporting period, they need timesheets for the jobs they select. A document service may receive many such requests together.',
 'A quick CSV can be returned immediately. But if generation becomes slow, bursts compete with ordinary web traffic. A process interruption can also leave the user unsure whether accepted work will finish.',
 'We want a clear answer to two questions: can accepted work survive selected failures, and can processing capacity adapt to demand?'],
 'First separate accepting the request from carrying out its work.',
 ['This opening scenario is illustrative, not a measured production traffic claim. The lab uses small CSVs deliberately to expose the coordination and control mechanisms. There is no universal duration threshold that makes synchronous generation wrong.']);

add(3,'Accept the request, then generate independently','Return a receipt after durable acceptance, and expose status and a result','concept','Concept',35,60,
 ['The API records the request and returns an identifier rather than keeping the original HTTP connection open. Independent workers later generate the document. The browser can check status and download it.',
 'This separates interactive capacity from processing capacity. It also creates responsibilities: unfinished work must outlive the API, retries must preserve its meaning, and completion must be observable.'],
 'Returning early is useful only if the receipt corresponds to work that cannot quietly disappear.',
 ['Asynchronous describes acceptance and completion happening at different times, not merely a language async keyword. One request can create several document tasks. A request-local background thread does not provide the durable accepted-work boundary studied here.']);

add(4,'A crash can split saving from sending','A database commit does not include publication to a separate broker','outbox','Concept',55,90,
 ['If the API saves the request and crashes before sending its work message, no worker hears about it. Sending first can instead expose a task whose database transaction never commits. This is the dual-write problem.',
 'Save the request, copied inputs, tasks and a promise to publish in one database transaction. That saved promise is the outbox. Only after commit does the API return acceptance.',
 'A separate publisher reads the committed promise and retries delivery independently of the user request. A saved input snapshot keeps retries tied to what the user originally requested.'],
 'The publisher dispatches committed work. The next component must hold it until processing capacity is available.',
 ['The prototype uses REPEATABLE READ while copying inputs. Persisted JSONB inputs, an MVCC view and a disk backup are distinct. The publisher marks an intent published only after successful routing and broker confirmation.',
 'A crash after confirm and before the publication mark can republish the same task. The outbox favors possible duplicates over losing accepted work. SKIP LOCKED can coordinate claims, but cannot remove this cross-system gap.'],[],['PRESENTATION_STORY.md','SYSTEM_GUIDE.md',refs.confirms]);

add(5,'A queue absorbs bursts and shares the work','The broker holds work until a consumer can process it','queue','Concept',45,85,
 ['A broker is a server that receives messages and arranges their delivery. Its queue buffers work when requests arrive faster than workers can finish it.',
 'A worker is the application process that makes a file. Workers share the queue, so each task goes to an available consumer rather than every worker receiving every document.',
 'The publisher can focus on dispatching accepted work. The API can remain responsive while worker count changes independently.'],
 'Receiving a message is not proof that a file has been saved. We need a safe rule for retiring that delivery.',
 ['The actual lab later maps this role to RabbitMQ, durable classic queues, persistent task-ID messages, publisher confirms and prefetch one. A subscription and acknowledgements control deliveries, but do not make the single broker replicated.',
 'Queueing does not create unlimited capacity. Oldest-work age, queue size, storage and downstream pressure still need limits and monitoring.'],[],['PRESENTATION_STORY.md','SYSTEM_GUIDE.md',refs.consumers]);

add(6,'Save the result before acknowledging delivery','Arrange the crash window so a repeat can find a committed result','ack','Concept',40,80,
 ['The worker generates from saved inputs, commits the file and completed status together, then acknowledges the delivery. ACK means the broker can consider that delivery handled.',
 'If the worker stops after commit but before ACK, the task can return. Its identifier and saved result let a replacement recognize completion without another committed artifact.',
 'The order matters. Acknowledging first could remove the only remaining ticket before any result exists. Repeated computation is possible, so the promise is duplicate-safe persistence, not exactly-once execution.'],
 'These acceptance, dispatch and completion rules now fit into one system.',
 ['The prototype generates outside row locks, then locks and rechecks task state before final persistence. export_results.task_id is the primary key. Early already-done checks alone would race.',
 'Duplicate safety applies to this enforced result boundary. Email, payment and object-storage side effects need their own coordination. A repeated browser POST can create a different request because client request idempotency is absent.'],[],['PRESENTATION_STORY.md','SYSTEM_GUIDE.md',refs.confirms]);

add(7,'The responsibilities form one durable pipeline','User requests, task messages and result persistence have different roles','pipeline','Concept',30,60,
 ['Follow the upper path: a browser sends HTTP to the API, which records accepted work and later serves status and owned downloads.',
 'The publisher reads committed intents and sends task identifiers to the broker. Workers consume those identifiers, load the saved inputs and commit results to the database.',
 'The database is authoritative for accepted work and completion. The broker tracks work delivery. No single transaction encloses both systems.'],
 'Now map this general design to the specific cloud prototype and its demonstration.',
 ['The figure is the general architecture, before selecting PostgreSQL, RabbitMQ or a hosting platform. The task message is a notification, not the document itself. Internal processing does not depend on a stored user JWT.']);

add(8,'One implementation runs on two EC2 VMs','Timesheet Lab uses self-managed K3s, PostgreSQL and RabbitMQ','placement','Prototype',45,90,
 ['Our implementation uses one K3s cluster across two Ubuntu VMs in us-east-2a. Docker packages images; containerd runs containers inside Kubernetes pods. A node is a VM and a pod is the scheduled container unit.',
 'Infrastructure hosts the frontend, API, publisher, data services, controls and monitoring. Compute hosts one or two application worker pods. A second worker shares that existing compute VM.',
 'Browser access is privately forwarded through SSH. Internal SQL and AMQP cross the node network. Database and broker data persist on the infrastructure root disk, which remains one failure boundary.'],
 'The application gives us a concrete request to follow through this deployed arrangement.',
 ['The backend is one package/image with separate API, publisher and worker processes. The built frontend is served by Nginx. K3s is not EKS; worker pod elasticity does not provision EC2 instances.',
 'Each VM is m7i-flex.large with 2 vCPU/8 GiB. Workers have equal 500m CPU and 256 MiB limits. Local-path PVCs use separate directories on infrastructure EBS, not extra disks or replicas. Single-node disk/AZ failover remains unproven.',
 'VirtualBox/K3s remains the accepted course baseline; EC2 primary evaluation acceptance is pending. This diagram shows the saved verified arrangement. No lab startup or new cloud verification is performed for slide authoring.'],[],['ARCHITECTURE.md','SYSTEM_GUIDE.md','PROGRESS.md']);

add(9,'Follow one export from receipt to download','The user chooses owned jobs and reporting dates, then checks progress','workflow','Prototype',60,90,
 ['Use the prepared account to select a reporting period and a job, request an export, observe completion and download it. A job means an employment relationship; a task means work to produce one file.',
 'The receipt arrives after acceptance commits. The status and download arrive later through the authenticated API. This is the same lifecycle introduced before the implementation details.'],
 'A normal result is the starting point. The next test interrupts the components that should still preserve that work.',
 ['Separate mode creates one task per selected job. Consolidated mode creates one combined-file task. Empty selected jobs intentionally produce header-only separate output. These are useful longer-demo examples, not a required feature tour.'],
 ['Use one prepared path. Sign in shortly before presenting because the memory-only token expires after thirty minutes. Keep Serve active.',
 'Use the local screenshot/CSV as clearly labelled recorded fallback if live access fails. The screenshot upload was previously rejected and remains local. Do not retry uploading it.'],['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md']);

add(10,'Test the failure windows, then verify the files','The recovery scenario interrupts both a worker and the broker','recovery','Prototype',75,110,
 ['First stop a worker after it commits a result but before ACK. Check actual restart and redelivery, one persisted artifact and a matching checksum.',
 'Then stop the broker, accept three tasks through the API, restore the broker and check that the three durable intents become correct files.',
 'A passing result supports those recovery paths. The helper deliberately restores the broker. It is not failover to another broker, and restarting a pod alone is weaker evidence than checking the results.'],
 'The workers can recover correctly. Next test whether their number can also follow changing demand.',
 ['Three combined recovery rehearsals passed. Helper wall durations were 32.25, 30.80 and 31.93 seconds. The worker exits 86 after clearing a one-shot crash flag in its result commit. The replacement therefore does not crash indefinitely.'],
 ['Run .\\tools\\demo.ps1 -Action Recovery once with Serve alive. Do not run separate copies for each fault.',
 'Wait for passed and restore_requests_succeeded. Keep secrets and raw KEDA errors off screen. On failure preserve evidence, explain the obstruction, and use a labelled recorded run if needed. Reset/Status only after reconnection and cleanup.'],['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md']);

add(11,'Queue demand changes the requested worker count','KEDA supplies the metric, HPA changes replicas, Kubernetes maintains them','scaling','Prototype',40,80,
 ['Kubernetes maintains the desired number of pods. KEDA reads outstanding queue work and supplies a signal to the Horizontal Pod Autoscaler, or HPA, which changes that desired count.',
 'The lab targets five ready-plus-unacknowledged messages per worker, with a minimum of one and a maximum of two. Consumers drain the backlog, closing the feedback loop.',
 'A sixty-second HPA downscale stabilization slows the return to one. We observe Ready capacity, not only a recommendation. This is pod allocation within the existing compute VM.'],
 'Compare three allocations using the same work, while the automatic scenario runs.',
 ['The RabbitMQ HTTP QueueLength trigger reads the broker directly. Prometheus/Grafana observe it independently. The approximation clamp(ceil(outstanding/5),1,2) is subject to timing, tolerance, history and metric availability.',
 'HPA stabilization governs two-to-one behavior here. KEDA scale-to-zero cooldown is distinct; minimum one means no scale-to-zero. Desired pods may remain Pending without eligible capacity.'],[],['SYSTEM_GUIDE.md',refs.keda]);

add(12,'Hold the burst constant and vary allocation','Compare fixed one, fixed two and automatic worker allocation','method','Prototype',35,35,
 ['Each trial submits ten requests across four empty jobs, giving forty tasks. Every task produces a header-only CSV and includes a disclosed two-second synthetic delay.',
 'Per-worker limits stay equal. We repeat each condition three times and download every result to verify its checksum. These measurements test concurrency and controller response under this workload.'],
 'The recorded completion times show what changed when consumers could overlap the controlled waits.',
 ['Clocks reported synchronized. Completion starts immediately before first admission and ends at the last unique database completion timestamp. It includes admission, publication, queueing and execution, and excludes initial rollout/final cleanup. No browser exports overlapped trials.'],
 ['Launch .\\tools\\demo.ps1 -Action Scaling once at the start of this slide, with Serve alive. Avoid other exports. Discuss this slide and the next results slide while it runs, then return for verification.',
 'Slides 12–14 allocate 115 seconds short or 140 full, already including the recorded 110.60–112.93-second helper execution. Use contingency if necessary; do not count another wait or call an unfinished helper passed.'],['LIVE_DEMO_RESULTS.md','LIVE_DEMO.md','EVALUATION.md']);

add(13,'Two consumers completed this burst sooner','Forty tasks per trial, with header-only output and a two-second delay','results','Prototype',40,55,
 ['Mean completion was 88.87 seconds with one consumer, 44.77 with two and 53.11 under automatic allocation. Each condition shows all three trial points and its mean.',
 'Two consumers overlap waiting work. Automatic allocation begins with one and takes time to add another. This explains its later completion than fixed-two in this burst.',
 'The result establishes this controlled concurrency comparison. It does not establish CPU efficiency, production capacity or dollar savings.'],
 'Return to the actual automatic run and check both its output and its return to baseline.',
 ['Exact trials: fixed-one 88.749168 / 89.036682 / 88.833417; fixed-two 44.880418 / 44.744105 / 44.672069; automatic 53.422598 / 52.871394 / 53.047572 seconds. Means are arithmetic means. Mean throughput averages 40/completion_seconds per trial: 0.450 / 0.894 / 0.753 tasks/s.',
 'Horizontal point spacing only separates markers. Three-run ranges are not confidence intervals. Sampled ready maxima were 39 / 36 / 39, not guaranteed instantaneous peaks. Raw samples retain ready/unacked/outbox/replicas.',
 'Raw archive artifacts/demo/evidence-20261201-023829.tar.gz; SHA-256 818ce33e3f57208b2b9a5caba83be06b981b8949ca0f2b3dc2083ff1e632b7fd. See LIVE_DEMO_RESULTS.md for individual run directories and exclusions.'],[],['LIVE_DEMO_RESULTS.md']);

add(14,'Completion is followed by a return to one worker','All three automatic rehearsals observed one, two, then one Ready workers','verify','Prototype',40,50,
 ['Check the actual observed worker count, the forty matching downloads and the final restored baseline. Work finishes before the helper ends because it also waits for scale-in.',
 'The saved automatic rehearsals all completed correctly and returned from one to two to one Ready consumers. A live result should be called passed only after the same checks finish.'],
 'This demonstrates one implementation. A production design must now address what the lab deliberately leaves outside its guarantees.',
 ['One infrastructure node still holds database, broker and control state. Pod persistence and retained cold restart passed, but permanent node/disk/AZ loss and representative CPU/resource efficiency remain unestablished.',
 'Helper accounts are isolated from the presenter account, so helper exports do not appear in the presenter UI. This is ownership isolation, not missing results.'],
 ['Wait for Scaling passed/restoration, then .\\tools\\demo.ps1 -Action Status. Check one ready worker, no test delay/lab HPA, no unfinished work/outbox. If blocked use clearly labelled saved evidence.',
 'After the actual presentation Export and stop the retained nodes per LIVE_DEMO.md. Do not terminate roots or rebuild the lab merely to present.'],['LIVE_DEMO_RESULTS.md','LIVE_DEMO.md']);

add(15,'Large files can move out of the transactional database','Proposed AWS extension: S3 objects with owned result metadata','objects','Further considerations',30,60,
 ['Small CSV bytes fit our database transaction and let file content and completed status commit together. Large reports, long retention or frequent downloads can put too much storage and serving load there.',
 'S3 is a candidate for file bytes while the database retains ownership, task state and object metadata. The API can authorize a download and issue time-limited access.',
 'Now upload and completion are separate writes. Verify task-specific output before committing completion, and reconcile objects left behind after a failure.'],
 'Moving file bytes does not remove the database as the authority for accepted work. Its failure needs a separate plan.',
 ['Use immutable task-specific output with checksum/version verification and concurrency control. Merely reusing an S3 key does not make nondeterministic concurrent writes safe. Presigned URLs are bearer access and must follow authorization.',
 'This is a proposed extension, not a deployed or priced lab service. Retention/lifecycle, orphan reconciliation and access policy are part of the design.'],[],['SYSTEM_GUIDE.md',refs.s3]);

add(16,'Database failure still stops durable acceptance','A replicated database and a tested restore plan address different failures','database','Further considerations',35,75,
 ['Without a usable authoritative database, the API must not claim a new durable acceptance, and workers must not ACK an unsaved result. A queue cannot replace that missing commit.',
 'A managed PostgreSQL deployment such as RDS Multi-AZ can add failover across Availability Zones. Backups and restore tests address data recovery. The application still has to reconnect and retry safely.',
 'Connection limits, write capacity and transaction semantics remain relevant as other components scale.'],
 'With durable state protected, choose how work executes and how messages reach it.',
 ['The illustrated RDS Multi-AZ DB instance has a synchronous standby in another AZ. That standby does not serve reads. Availability, read scaling and backup/restore are separate decisions.',
 'Aurora PostgreSQL is another managed-engine path to evaluate when its storage/capacity model fits. Preserve the actual PostgreSQL transaction, JSONB, constraint and locking behavior in migration tests. No connection-string-only migration is claimed.',
 'Review acceptable recovery time/data loss, cross-AZ latency, uncertain transaction outcomes and client retry idempotence. More API/worker replicas multiply potential database connections. No new resource or price result is implied.'],[],['SYSTEM_GUIDE.md',refs.rds]);

add(17,'Execution and delivery are separate choices','Both container workers and functions can respond to queued events','compute','Further considerations',40,90,
 ['For long or steady work and custom dependencies, managed container services such as ECS/Fargate can preserve long-running worker roles. RabbitMQ, including a managed Amazon MQ option, pushes deliveries over consumer subscriptions.',
 'For intermittent work that fits the selected execution mode, Lambda with SQS is another candidate. An event source mapping polls SQS and invokes the function. Successfully handled messages can then be removed.',
 'A container can also poll SQS. Hosting does not determine push versus pull. Both designs still need bounded concurrency, retries and duplicate-safe persistence.'],
 'Scaling these workers is only one part of scaling the service. Ingress and the relay may need their own capacity.',
 ['ECS/Fargate removes customer-managed EC2 fleet operations for its container tasks. It still requires resource, networking, identity, rollout and drain configuration. Reuse current long-running roles when preserving implementation matters.',
 'SQS/Lambda delivery can repeat. Use suitable visibility/timeout settings and partial-batch responses, and bound concurrency against database capacity. Verify current runtime/startup/payload limits for the chosen mode rather than repeating universal fixed numbers.',
 'SQS long polling retrieves messages. RabbitMQ basic_consume uses a subscription. Lambda can integrate with other sources too; this comparison describes the specific shown combinations, not a universal function delivery model.'],[],[refs.fargate,refs.sqs,refs.consumers,'SYSTEM_GUIDE.md']);

add(18,'API and publisher replicas solve different bottlenecks','Scale from the observed pressure, and budget their shared database load','replicas','Further considerations',40,90,
 ['Scale API replicas when interactive traffic or availability needs more serving capacity. An AWS Application Load Balancer can distribute traffic, but the application must remain stateless across replicas and protect shared database capacity.',
 'Scale publisher replicas when unpublished intent age or dispatch throughput shows the relay is falling behind. They need coordinated row claims so they do useful independent work.',
 'More relays still allow confirm-before-mark duplicates, and parallelism can change ordering. More API replicas also make client request idempotence and connection budgets more important.'],
 'If the broker itself becomes the constrained resource, more application replicas will not remove that bottleneck.',
 ['The prototype uses FOR UPDATE SKIP LOCKED to coordinate due outbox rows, though only one publisher is deployed. Review claim duration, recovery of unfinished claims, ordering needs, confirm latency and retry backoff before expanding.',
 'A production API design should coordinate JWT verification configuration, rate/admission limits, per-request idempotency keys and DB pool sizes across replicas. HTTP resubmission idempotency is a proposed addition, not present in the prototype.'],[],['SYSTEM_GUIDE.md',refs.claims,refs.fargate]);

add(19,'Plan for queue capacity and failed messages','Replication, partitioning and dead-letter handling solve different problems','queueops','Further considerations',40,90,
 ['Scale the broker side when queue age, storage, network or queue-leader throughput becomes the constraint. Replication improves resilience; partitioning can distribute load. Their costs and guarantees differ.',
 'Partitioning requires a routing and ordering plan, consumers that can use the parallelism, and enough database capacity. AWS SQS reduces broker operations; managed RabbitMQ preserves more AMQP behavior.',
 'Messages that repeatedly fail need a bounded retry policy and a dead-letter queue. Alert, investigate, fix and deliberately redrive them. A DLQ isolates failed work; it does not repair it.'],
 'The conclusion is about preserving the same work contract as each part of the platform changes.',
 ['RabbitMQ quorum queues replicate using majority consensus. Replicas are not independent queue shards and are not a guarantee of linear message-throughput scaling. Node count alone does not distribute one classic queue.',
 'The current lab uses a single classic queue and an application generation-failure threshold of three, not a universal broker redelivery limit. Its dead-letter route is implemented; the broader scaling topology discussed here is proposed.',
 'For SQS configure a redrive policy and retention/monitoring deliberately. Consider how DLQ movement/redrive affects ordering and external side effects. Avoid blind replay into the same permanent fault.'],[],[refs.quorum,refs.queue,refs.dlq,'SYSTEM_GUIDE.md']);

add(20,'Preserve the work contract as the platform grows','The lab validates a bounded design. Production adds explicit operating guarantees','conclusion','Conclusion',25,45,
 ['The tested system kept accepted work through a temporary broker outage, recovered one correct result after worker redelivery, and changed consumer allocation with queue demand.',
 'The broader design obligation remains the same: make acceptance durable, keep inputs stable, tolerate repeats and commit completion before acknowledging work.',
 'A production design then chooses storage, execution and availability around real workload and recovery needs. Next evaluate representative document work and resource use, with the same correctness checks.'],
 '',
 ['Do not infer CPU speedup, dollar savings, replicated failover or permanent node/AZ recovery from the synthetic concurrency trials. The course environment approval and representative resource evaluation remain separate open work.'],[],['LIVE_DEMO_RESULTS.md','EVALUATION.md','SYSTEM_GUIDE.md']);

function notes(s,d){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[`Presenter timing: core ${d.short}s, expanded ${d.full}s. This cue is not audience content.`,...d.core.map(x=>`Spoken core: ${x}`),...(d.transition?[`Transition: ${d.transition}`]:[]),...d.detail.map(x=>`Optional reference / expanded explanation: ${x}`),...d.operator.map(x=>`Operator only: ${x}`)],sources:d.sources.map(x=>x.startsWith('https:')?x:D(x))});}
function footer(s,d){const source=d.section==='Prototype'&&d.n>=9?'Source: Verified live-demo rehearsals, December 1, 2026':d.section==='Further considerations'?'Sources: AWS service documentation and RabbitMQ references in notes':'Source: Timesheet Lab system guide and presentation story';text(s,source,64,672,1060,22,10,false,C.muted,'Source');text(s,String(d.n),1154,669,62,24,11,false,C.muted,'Slide number','right');}
function heading(s,d){const section=d.section==='Further considerations'?'Further considerations: proposed AWS design':d.section==='Prototype'?'Timesheet Lab: implementation and evidence':d.section==='Conclusion'?'Conclusion':d.section==='Problem'?'Reporting scenario':'System design';text(s,section,64,22,1120,23,11,false,C.muted,'Section');text(s,d.title,64,50,1152,66,32,true,C.ink,'Title');text(s,d.subtitle,64,132,1152,64,20,false,C.muted,'Subtitle');footer(s,d);}
function body(p,d){const s=p.slides.add({width:1280,height:720});s.background.fill=C.bg;heading(s,d);notes(s,d);render(s,d);return s;}
export async function initialize({presentation}){
 const title=presentation.slides.getItem(1).shapes.items.find(s=>s.name==='Title')?.text.toString();
 if(presentation.slides.items.length!==20||title!=='Why not return the finished file immediately?')throw Error('Inspect current deck before replacing its authored body');
 const fs=await import('node:fs/promises');await fs.mkdir(`${ROOT}/artifacts/presentation-submission`,{recursive:true});await fs.writeFile(`${ROOT}/artifacts/presentation-submission/before.json`,JSON.stringify(presentation.toProto()));
 presentation.slides.keep([0]);presentation.slides.getItem(0).speakerNotes.text=makeSpeakerNotesParagraphs({cues:['Presenter timing: core 10s, expanded 15s.','Introduce the project title and yourself. The next slide establishes the reporting scenario before any design question is asked.'],sources:[D('PROJECT_SPEC.md')]});return {slides:presentation.slides.items.length};
}
export async function buildBatch({presentation,input}){
 const ds=slides.filter(d=>input.numbers.includes(d.n));const titles=new Set(presentation.slides.items.flatMap(s=>s.shapes.items.filter(a=>a.name==='Title').map(a=>a.text.toString())));if(ds.some(d=>titles.has(d.title)))throw Error('Inspect saved body before retrying an already committed batch');for(const d of ds)body(presentation,d);return {added:ds.map(d=>d.n),slides:presentation.slides.items.length};
}
export async function audit({presentation}){return {slides:presentation.slides.items.length,coreSeconds:10+slides.reduce((a,d)=>a+d.short,0),expandedSeconds:15+slides.reduce((a,d)=>a+d.full,0),titles:presentation.slides.items.map(s=>s.shapes.items.find(a=>a.name==='Title')?.text.toString()),notesCount:presentation.slides.items.filter(s=>s.speakerNotes.text.includes('Sources')).length};}
export async function refresh({presentation,input}){for(const n of input.numbers){const d=slides.find(x=>x.n===n),s=presentation.slides.getItem(n-1);if(s.tables.items.length||s.charts.items.length)throw Error('Edit native evidence objects directly');for(const a of [...s.shapes.items])a.delete();heading(s,d);notes(s,d);render(s,d);}return {repaired:input.numbers};}

function panel(s,title,copy,x,y=238,w=530){text(s,title,x,y,w,72,25,true,C.ink,'Panel heading');rect(s,x,y+80,w,2,C.rule,C.rule);text(s,copy,x,y+116,w,240,23);}
function render(s,d){
 if(d.type==='scenario'){
  panel(s,'Several jobs, one reporting period','Record work for several jobs.\n\nAsk for the selected timesheets at the end of a reporting period.',64);
  panel(s,'What can go wrong?','A burst outpaces generation.\n\nA process stops after acceptance.\n\nThe user needs a trustworthy outcome.',664);
 }
 else if(d.type==='concept'){
  let prev;[['Accept','Save the request'],['Wait','Retain pending work'],['Generate','Use independent workers'],['Retrieve','Check status and download']].forEach((a,i)=>{let z=node(s,`${a[0]}\n\n${a[1]}`,64+i*310,245,220,210);if(prev)link(s,prev,z);prev=z;});text(s,'Interactive requests and document processing can now use separate capacity',64,553,1152,70,23);
 }
 else if(d.type==='outbox'){
  rect(s,64,228,810,270,C.pale,C.accent);text(s,'Commit accepted work + publish intent together',88,248,750,68,24,true,C.ink,'Panel heading');node(s,'Request + copied inputs\nSnapshot',92,335,340,132);node(s,'Tasks + promise to send\nOutbox',480,335,360,132);node(s,'Return receipt\n202 Accepted',946,280,250,170);segment(s,874,365,72,0,false,true);text(s,'The publisher retries dispatch from committed intent',64,548,1152,55,24,true);text(s,'A crash before sending leaves a saved promise. Later edits leave saved inputs unchanged.',64,616,1152,40,18,false,C.muted);
 }
 else if(d.type==='queue'){
  const p=node(s,'Publisher\nDispatch committed tasks',64,300,235,170),q=node(s,'Message queue\nBuffer and track deliveries',439,285,280,200,C.pale),w1=node(s,'Worker 1\nGenerate a file',942,215,250,165),w2=node(s,'Worker 2\nGenerate another file',942,435,250,165);link(s,p,q);link(s,q,w1);link(s,q,w2);text(s,'Workers scale independently of the interactive API',64,562,775,76,23,true);
 }
 else if(d.type==='ack'){
  rowFlow(s,[['1  Generate','Read the saved inputs'],['2  Commit','Save file + completion\nfor this task'],['3  ACK','Allow the broker to\nretire the delivery']]);text(s,'Crash after commit? Redelivery finds the existing result.',64,540,1152,68,24,true);text(s,'Task identity and a guarded final commit prevent another authoritative artifact',64,615,1152,44,18,false,C.muted);
 }
 else if(d.type==='pipeline'){
  const b=node(s,'Browser',64,224,190,135),a=node(s,'API\nAccept / status / download',414,224,255,135),db=node(s,'Database\nAccepted state + results',906,224,290,135,C.pale,'can');link(s,b,a);link(s,a,db);text(s,'HTTP',294,254,100,32,17,false,C.muted);text(s,'Read / write',715,254,160,32,17,false,C.muted);
  const p=node(s,'Publisher\nRead saved intents',64,471,235,145),q=node(s,'Broker queue\nTask notifications',435,471,250,145),w=node(s,'Workers\nRead inputs / save results',900,471,290,145);link(s,p,q);link(s,q,w);segment(s,1020,359,0,43);segment(s,181,402,839,0);segment(s,181,402,0,69,false,true);segment(s,1140,359,0,112,true);text(s,'Read committed intent',340,369,355,32,16,false,C.muted);text(s,'Task ID',315,510,120,32,16,false,C.muted);text(s,'Delivery',720,510,155,32,16,false,C.muted);text(s,'Result commit',900,420,220,32,16,false,C.muted);
 }
 else if(d.type==='placement'){
  rect(s,64,223,1152,342,C.bg,C.accent);text(s,'One K3s cluster / us-east-2a / one Availability Zone',86,239,1100,42,23,true,C.ink,'Panel heading');rect(s,86,301,652,236,C.white,C.rule);text(s,'Infrastructure VM',106,317,610,44,24,true,C.ink,'Panel heading');text(s,'Nginx frontend / FastAPI / publisher\nPostgreSQL / RabbitMQ\nControl plane / monitoring / KEDA',106,382,610,128,21);rect(s,782,301,410,236,C.white,C.rule);text(s,'Compute VM',802,317,370,44,24,true,C.ink,'Panel heading');node(s,'Worker\npod 1',804,380,170,134);node(s,'Worker\npod 2\nwhen needed',996,380,174,134,C.pale);text(s,'Private browser access uses SSH. Cross-node work uses SQL and AMQP.',64,590,1152,48,20);text(s,'Data persists on the infrastructure disk. Pod replication does not replicate that state.',64,638,1152,30,17,false,C.muted);
 }
 else if(d.type==='workflow'){
  rowFlow(s,[['1  Select','Owned jobs\nReporting dates'],['2  Request','Receive acceptance\nObserve progress'],['3  Download','Retrieve the finished\nauthenticated CSV']]);text(s,'One normal request establishes the baseline for the failure tests',64,546,1152,70,24);
 }
 else if(d.type==='recovery'){
  table(s,[['Question','Controlled interruption','Evidence to check'],['Worker stops after saving?','Exit after commit, before ACK','Restart / redelivery, one correct result'],['Broker stops before dispatch?','Accept three tasks while down, then restore','Three saved intents become three correct files']],[330,350,472],225,350,20);text(s,'The test checks durable outcomes as well as process recovery',64,612,1152,50,23,true);
 }
 else if(d.type==='scaling'){
  let prev;[['RabbitMQ','Ready + unacked work'],['KEDA + HPA','Recommend replica count'],['Deployment','Maintain desired pods'],['Ready workers','Consume and drain']].forEach((a,i)=>{let z=node(s,`${a[0]}\n\n${a[1]}`,64+i*310,232,220,220);if(prev)link(s,prev,z);prev=z;});segment(s,1104,452,0,35,false,false,true);segment(s,174,487,930,0,false,false,true);segment(s,174,452,0,35,true,false,true);text(s,'Target 5 outstanding messages per worker, bounded to 1–2 pods',64,530,1152,64,23,true);text(s,'60-second HPA downscale stabilization. VM count stays fixed.',64,615,1152,40,20,false,C.muted);
 }
 else if(d.type==='method'){
  table(s,[['Control','Same across conditions'],['Work submitted','10 requests × 4 empty jobs = 40 tasks'],['Generation','Header-only CSV + 2-second synthetic delay per task'],['Allocation','Fixed one / fixed two / automatic, with equal per-pod limits'],['Evidence','3 repeats per condition, every artifact checksum-checked']],[330,822],223,375,20);
 }
 else if(d.type==='results'){
  chart(s);for(const a of [...s.shapes.items])if(a.position.left>=840&&a.position.top>=200&&a.position.top<635)a.delete();text(s,'Mean completion / throughput',842,217,360,64,21,true,C.ink,'Panel heading');[['Fixed one','88.87 s / 0.450 tasks/s'],['Fixed two','44.77 s / 0.894 tasks/s'],['Automatic','53.11 s / 0.753 tasks/s']].forEach((a,i)=>{text(s,a[0],842,300+i*100,360,36,21,true);text(s,a[1],842,342+i*100,360,40,19);});text(s,'Dots: trials. Diamond: mean.',842,607,360,28,16,false,C.muted);
 }
 else if(d.type==='verify'){
  table(s,[['Observed in passing rehearsals','What it establishes'],['Ready workers: one, two, then one','Capacity increased and returned after the burst'],['40 correct downloaded artifacts','The accepted workload completed correctly'],['Stable one-worker baseline','The temporary extra allocation was released']],[576,576],230,340,20);text(s,'Work can finish while the controller still holds extra capacity',64,612,1152,48,22);
 }
 else if(d.type==='objects'){
  text(s,'Large artifacts and frequent downloads can outgrow database file serving',64,218,1152,74,23);rowFlow(s,[['Upload + verify','S3 object\nTask-specific key'],['Commit metadata','Owner / checksum / key\nCompleted task state'],['Serve authorized access','API ownership check\nTime-limited download']],323);text(s,'Reconcile uploaded objects that have no committed completion record',64,608,1152,52,20,false,C.muted);
 }
 else if(d.type==='database'){
  text(s,'RDS PostgreSQL Multi-AZ example',64,224,650,48,23,true,C.ink,'Panel heading');const p=node(s,'Primary\nAvailability Zone A',64,324,270,190,C.white,'can'),st=node(s,'Standby\nAvailability Zone B',444,324,270,190,C.pale,'can');link(s,p,st);text(s,'Replicate',335,371,108,36,18,false,C.muted);text(s,'During a database outage',774,224,420,70,24,true,C.ink,'Panel heading');text(s,'Reject new durable acceptance\n\nDo not ACK unsaved results\n\nReconnect and retry safely',774,324,420,250,21);text(s,'Failover addresses availability. Backups and restore tests address data recovery.',64,608,1152,55,21,false,C.muted);
 }
 else if(d.type==='compute'){
  text(s,'Containers for steady, long or customized work',64,211,1152,42,23,true,C.ink,'Panel heading');const q=node(s,'Amazon MQ for RabbitMQ',64,269,350,116),w=node(s,'Worker service\nECS / Fargate',840,269,350,116);link(s,q,w);text(s,'Push over a subscription',454,281,355,35,18,false,C.muted);
  text(s,'Functions for intermittent work that fits service limits',64,423,1152,42,23,true,C.ink,'Panel heading');const sq=node(s,'SQS queue',64,483,260,114),poll=node(s,'Event source mapping\nPoll and invoke',468,483,300,114),fn=node(s,'Lambda function',916,483,280,114);link(s,sq,poll);link(s,poll,fn);text(s,'Both are event-driven. Hosting and push/poll delivery are separate choices.',64,628,1152,35,18,false,C.muted);
 }
 else if(d.type==='replicas'){
  text(s,'API: more interactive traffic',64,229,530,64,24,true,C.ink,'Panel heading');text(s,'Publisher: older unpublished work',664,229,530,64,24,true,C.ink,'Panel heading');const api=node(s,'ALB + stateless\nAPI replicas',64,330,240,140),db=node(s,'Shared\ndatabase',414,330,180,140,C.pale,'can'),pub=node(s,'Publisher\nreplicas',664,330,240,140),out=node(s,'Outbox\nclaims',1014,330,180,140,C.pale,'can');link(s,api,db);link(s,pub,out);text(s,'Coordinate identity and HTTP retries.\n\nBudget database connections and apply admission limits.',64,502,530,143,21);text(s,'Coordinate claims and confirm handling.\n\nPreserve duplicate safety and review ordering under parallelism.',664,502,530,143,21);
 }
 else if(d.type==='queueops'){
  text(s,'Capacity and availability',64,225,530,64,24,true,C.ink,'Panel heading');text(s,'Find the bottleneck: storage, network or queue leader.\n\nReplication adds resilience.\nPartitioning can spread load.',64,326,530,196,22);text(s,'Check ordering, consumer parallelism and downstream headroom.',64,556,530,94,21,false,C.muted);
  text(s,'Repeated failures need a recovery path',664,225,530,72,24,true,C.ink,'Panel heading');const q=node(s,'Work queue',664,337,205,126),dead=node(s,'Dead-letter\nqueue',1007,337,205,126,C.pale);link(s,q,dead);text(s,'Bounded retries',871,302,190,32,17,false,C.muted);text(s,'Alert, inspect and fix before redrive.\n\nA DLQ holds failed work for investigation.',664,512,530,140,22);
 }
 else if(d.type==='conclusion'){
  [['Durable acceptance','Accepted intent survived the tested broker outage.'],['Safe repeated delivery','Worker redelivery preserved one correct committed result.'],['Bounded, observable capacity','Queue demand changed consumer allocation as configured.']].forEach((a,i)=>{const y=222+i*132;text(s,a[0],64,y,1152,44,25,true,C.ink,'Panel heading');text(s,a[1],64,y+53,1152,55,22);});text(s,'Next: representative workloads, resource evidence and explicit recovery objectives',64,626,1152,34,19,false,C.muted);
 }
}
// Reuse the reviewed native exhibits in subsequent narrative revisions.
export { render };

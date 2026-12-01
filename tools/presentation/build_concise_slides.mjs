// Revised, question-first deck. These callbacks edit only the connected new artifact.
// The original 43-slide source/deck remain available as a separate preparation reference.
import { buildCover } from './build_slides.mjs';
import { makeSpeakerNotesParagraphs } from 'file:///C:/Users/fabri/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations/container_tools/artifact_tool_utils.mjs';
export { buildCover };

const C={bg:'#F7F7F4',ink:'#222624',muted:'#626862',rule:'#C4C8C2',accent:'#586762',pale:'#E4E8E2',white:'#FFFFFF'};
const ROOT='C:/dev/projects/uca_cloud_computing_final_project';
const doc=n=>`${ROOT}/docs/${n}`;
export const slides=[];
function add(id,title,subtitle,type,content,full,short,core,extended=[],reference=[],operator=[],sources=['PRESENTATION_STORY.md','SYSTEM_GUIDE.md']){
 slides.push({id,title,subtitle,type,content,full,short,core,extended,reference,operator,sources});
}

add('R02','Why not return the finished file immediately?','A short request can stay simple. Unpredictable work needs another plan','compare',[
 ['Finish inside the request','Works well when files are predictably small and quick.','The browser waits while the API makes the file.'],
 ['Accept now, finish later','Useful when work arrives in bursts or needs independent capacity.','The API records the work. Workers finish it later.']
],100,40,
 ['Suppose a user asks for a timesheet. Reading a few rows and returning a CSV immediately can be a sensible design. Our tiny file format alone does not need a distributed platform.',
 'The question changes when requests arrive together, processing takes longer, or a process stops after accepting work. This project studies whether accepted work survives those interruptions and whether capacity can follow demand.',
 'Basically, we separate recording the order from making the file. The next slide makes that distinction concrete in the application.'],
 ['For the longer route, ask what happens to an expensive report when the browser disconnects. The uncertainty is not only waiting time: the user also needs a durable way to discover whether the work completed.',
 'Explain the tradeoff: independent workers separate document capacity from interactive API capacity, but add persistent status, retry behavior and operational components. There is no universal duration threshold that makes asynchronous execution compulsory.']);

add('R03','A timesheet request returns a receipt first','Select a job and date range, request an export, then download it','workflow',{},120,60,
 ['A job here is an employment relationship. The user records time, chooses the jobs and reporting dates, and requests a file. The browser receives acceptance first and checks status until the result is ready.',
 'Show one prepared export and its authenticated download. The point is the work lifecycle, not a tour of every screen. A request can create more than one task when separate files are selected.',
 'Now follow the request beyond the browser. Which component records it, and which one actually makes the file?'],
 ['In the longer route, compare separate output with one consolidated file. One request selecting two jobs produces two independent tasks in separate mode or one task in consolidated mode. A selected empty job intentionally produces a header-only separate file.',
 'Use a prepared eight-hour entry rather than typing account fields. Show that only selected owned jobs contribute to the requested export.'],
 ['Frontend status updates use HTTP polling. The JWT lives in browser memory and expires after thirty minutes by default. Accepted work survives logout/expiry because background roles use internal credentials.'],
 ['Before presenting, sign in to the prepared account. Keep Serve active. Show one selection, generation, completed status and download.',
 'Recorded fallback: open local artifacts/browser/timesheets-desktop.png and demo-timesheet.csv, clearly calling them saved evidence. Screenshot upload was previously rejected by automatic approval review, so it remains local. Do not retry that upload or imply the diagram is a live UI.'],
 ['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md','PRESENTATION_STORY.md']);

add('R04','The API records the work. Workers make the file','PostgreSQL remembers the state while RabbitMQ carries work tickets','pipeline',{},110,55,
 ['Read the top path first. The browser sends HTTP through the frontend to our API. The API validates the request and saves authoritative work state in PostgreSQL. It later serves owned status and downloaded bytes.',
 'A separate publisher sends committed work tickets to RabbitMQ. A broker is the server that holds and distributes those messages. A worker is the process that receives a task and makes its CSV using the saved inputs.',
 'The arrows distinguish browser HTTP requests, database reads/writes and task deliveries using AMQP, the broker communication protocol. The file stays in PostgreSQL; the message is a task identifier. Next, ask how the API can promise work before a worker sees it.'],
 ['Follow one task around the lower path. RabbitMQ delivers it to one subscribed consumer, rather than broadcasting every task to every worker. More consumers can share the backlog.',
 'Define publisher confirmation as the broker accepting a publication. It does not mean the CSV exists. Completion is a later database state that the browser discovers through the API.'],
 ['The worker uses basic_consume, so RabbitMQ pushes over its established subscription. Browser status and publisher outbox discovery poll. Containers do not determine push versus polling.',
 'The same backend image runs separate API/publisher/worker process roles. Nginx serves built static assets and proxies /api paths. No user JWT travels in the task message.']);

add('R05','Returning early needs a durable promise','Save the request and the promise to send its work ticket together','acceptance',{},125,55,
 ['If we save in PostgreSQL and then send a message, a crash between those actions can strand accepted work. Reversing the order can notify a worker before its task exists. Two systems do not share an ordinary database transaction.',
 'We save the request, copied inputs, tasks and a promise to publish together. That saved promise is the outbox. A separate publisher can keep trying if the broker is unavailable.',
 'Only after the database commit does the API return 202 Accepted. A snapshot is the saved input copy: later timesheet edits change future exports, not the meaning of this accepted task.'],
 ['Illustrate acceptance with an eight-hour entry later edited to six hours. The old task still uses eight. A retry should not silently become a different report.',
 'Ask what would happen to request-local fire-and-forget work if the API died. Our durable rows outlive that process. The outbox addresses this boundary, while the broker supplies independent delivery and buffering.'],
 ['Acceptance uses REPEATABLE READ for consistent source queries. The persisted JSONB snapshot, MVCC read view and a disk backup are different things.',
 'The publisher uses mandatory routing and persistent messages. A crash after broker confirm but before published_at commit can republish the same task. SKIP LOCKED coordinates claims without removing that duplicate window. HTTP resubmission has no client idempotency key.']);

add('R06','Save the result before retiring the work ticket','A crash may bring a task back, so the saved result must identify it','completion',{},125,55,
 ['The worker renders the saved inputs, commits the CSV and completed status together, then tells RabbitMQ it can remove this delivery. That final signal is an acknowledgement, or ACK.',
 'Suppose the worker stops after the save but before ACK. The broker can redeliver the task. The replacement recognizes its committed result and acknowledges without saving another artifact.',
 'Repeated computation remains possible. The guarantee we enforce is one authoritative saved result per task. The recovery scenario tests this exact order.'],
 ['Contrast the failure points using the diagram. An ACK before save can leave no recoverable ticket and no result. Saving first leaves a repeatable ticket pointing to an existing result.',
 'Explain idempotence in plain terms: repeating the task has no additional committed effect within this result boundary. That does not automatically make sending an email or charging a card twice safe.'],
 ['The worker generates outside row locks, then locks/rechecks terminal state before final persistence. export_results.task_id is the primary key. Together, transaction logic and constraints handle concurrent duplicates.',
 'Prefetch one limits each consumer to one unacknowledged delivery. Result commit and broker ACK remain separate operations. An existing completed task missing its result is an invariant failure, not a safe ACK.']);

add('R07','Can accepted work survive an interruption?','Run the controlled failure, then inspect the recovered results','recovery',{},150,90,
 ['We ask two questions. If a worker stops after saving, does redelivery preserve one correct result? If the broker stops, can the API keep accepting work and complete it after restoration?',
 'Run Recovery once. It creates a real worker exit after commit and then a controlled broker outage. Point to the redelivery, one matching result, three durable outbox intents and their recovered files.',
 'A passing run checks correct results, not just a restarted pod. We deliberately restore the broker. This demonstrates temporary outage recovery, not failover to another broker.'],
 ['Before the worker stage, ask which side still remembers the work when the process exits. PostgreSQL has the result; RabbitMQ still has the unacknowledged delivery. Their overlap explains recovery.',
 'Before the broker stage, ask where new demand waits. It sits in PostgreSQL outbox rows until publication resumes. SQL/result evidence anchors correctness while logs and metrics show the sequence.',
 'Saved evidence contains three passing combined recovery rehearsals. The longer route can pause on the two observed outcomes and explain what each excludes.'],
 ['Saved helper durations were 32.25, 30.80 and 31.93 seconds. Each run checked a real exit/restart/redelivery, one correct crash-target result and three accepted/recovered outbox intents.'],
 ['Keep Serve alive in Terminal A. Run .\\tools\\demo.ps1 -Action Recovery once in Terminal B. Do not run separate worker/broker helper copies.',
 'Pass criteria: passed and restore_requests_succeeded, one checksum-correct crash result, three recovered broker-outage results, restored fixed-one/no delay/no lab HPA. Keep credentials and raw KEDA errors off screen.',
 'If live work fails, preserve evidence and describe the obstruction. Show a clearly labelled saved summary if necessary. After reconnection/cleanup use Reset then Status before retrying.'],
 ['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md','PRESENTATION_STORY.md']);

add('R08','One cluster runs the roles on two existing VMs','Containers run code. Pods group containers. Each node is a VM','placement',{},125,65,
 ['Docker packages code into images. Containerd runs the containers inside pods. K3s manages these two Ubuntu nodes as one Kubernetes cluster: infrastructure on the left, consumer work on the right.',
 'Kubernetes maintains the requested number of pods and replaces failed ones. A second worker pod shares the existing compute machine. It does not create a second compute VM.',
 'Application traffic crosses the private VM network. The presenter reaches the app through an SSH tunnel. PostgreSQL and RabbitMQ persist on the infrastructure root disk, so a pod restart and losing that disk are very different failures.'],
 ['Use the boundary to distinguish node count from worker count. The infrastructure VM hosts API/frontend/publisher, stateful services and cluster/monitoring controls. Compute hosts one or two application consumers.',
 'Define the cluster control plane as the system recording desired workloads and arranging execution. We operate K3s ourselves on EC2. This is not the EKS managed control plane.',
 'Both VMs are in one Availability Zone. Two VMs do not establish physical-host separation or replicated business data. Continue into storage only on the full route.'],
 ['Node type m7i-flex.large, 2 vCPU/8 GiB each. Worker limit 500m CPU/256 MiB. Requests and limits have different scheduler/runtime roles.',
 'The internal SQL/AMQP paths use private Services and cross-node Flannel networking. VXLAN encapsulation does not encrypt application traffic. The application JWT grants no cluster privileges.',
 'Short route skips R09. Bridge: the persistent disk kept data across tested restarts, but remains one shared failure boundary. Now consider what should happen when its queue grows.']);

add('R09','Saved data survives a pod restart','Both stores still depend on the infrastructure disk','storage',{},75,0,
 ['A container can be replaced while its data remains. The database and broker mount persistent local-path directories rather than relying on the disposable container filesystem.',
 'Both directories sit on the same forty-GiB root EBS disk. A persistent claim here does not create another disk or a replica. Saved checks covered pod replacement and retained cold restart.',
 'This works within that boundary. Permanent disk, node or Availability Zone loss needs a different availability and backup design.'],
 ['Explain why the tiny CSV bytes live in PostgreSQL: the file and completed status can appear in one commit. Large files would make database storage, backups and serving load less attractive.',
 'Walk from CSV bytes through database files, local-path mount and root disk. The separate RabbitMQ directory has the same physical backing. Neither is an off-node backup.'],
 ['PostgreSQL PVC requests 2 GiB, RabbitMQ 1 GiB, on the existing encrypted forty-GiB root. Claims are not enforced quotas. Ordinary stop/start retains roots, explicit termination deletes them under this template.',
 'Skip bridge: state survives the tested pod restarts, but both services still depend on infrastructure storage.']);

add('R10','What should change when the queue grows?','Keep enough consumers running, then release the extra capacity','scaling',{},120,60,
 ['Kubernetes can keep the same number of pods running after a failure. Autoscaling asks a different question: should that number change as demand changes?',
 'KEDA reads waiting and in-progress messages from RabbitMQ. It supplies a signal to the Horizontal Pod Autoscaler, or HPA. The controller changes the worker Deployment and Kubernetes starts or removes pods.',
 'Our policy targets five outstanding messages per worker, bounded from one to two. Extra consumers drain the queue. A sixty-second downscale stabilization prevents an immediate drop when demand falls.'],
 ['Follow the return arrow. Capacity changes the very backlog that triggered it, which makes this a feedback loop. The effect takes time: metric reads, controller decisions and pod startup are separate steps.',
 'Distinguish desired pods from Ready pods. A requested second consumer supplies no useful capacity until it actually runs. Prometheus and Grafana observe this loop; they do not decide this scaler metric.',
 'The existing compute VM bounds capacity. Desired work can remain Pending without eligible resources. This experiment changes pods, not EC2 node count.'],
 ['The RabbitMQ HTTP QueueLength trigger includes ready plus unacknowledged messages. Approximation: clamp(ceil(outstanding/5),1,2), subject to controller tolerance/timing/history and metric availability.',
 'HPA downscale stabilization governs the two-to-one behavior. KEDA cooldown for scale-to-zero is a different setting; minimum one means this experiment never scales to zero.']);

add('R11','Can worker capacity follow a burst?','Submit a burst, watch capacity change, then check the results','allocation',{},20,15,
 ['Now submit one controlled burst and watch worker capacity move from one to two, then return to one. We will discuss the saved comparison while the live scenario runs.',
 'We will return to its actual completion and scale-in outcome on R14.'],[],[],
 ['Run .\\tools\\demo.ps1 -Action Scaling once in Terminal B with Serve alive. Avoid other exports. Launch before extra narration and immediately advance to R12/R13.',
 'R11–R14 together allocate 140 seconds full or 115 short, already including execution. Recorded helper wall time was 110.60–112.93 seconds, so the short route needs contingency. Do not add another two-minute wait.',
 'If networking prevents completion, show labelled saved evidence. Never call an unfinished or failed scenario passed.'],['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md']);

add('R12','Change allocation, keep the work the same','A controlled concurrency comparison, repeated three times per condition','method',{},35,25,
 ['Each run submitted ten separate-mode requests across four empty jobs: forty tasks. Every task included a disclosed two-second synthetic delay and produced a header-only CSV.',
 'We kept per-worker limits equal, admitted requests sequentially and downloaded every result to check its checksum. This comparison measures latency and concurrency under those settings, not CPU rendering speed.'],[],
 ['Both nodes reported synchronized clocks. Completion spans workload start immediately before admission through the last unique database completion timestamp. Initial worker rollout and final cleanup are outside that interval.',
 'The second repetition used fixed-two before fixed-one. Three repeats are a small controlled sample. No simultaneous browser exports ran during measurements.'],[],['LIVE_DEMO_RESULTS.md','EVALUATION.md']);

add('R13','Two workers finished this burst sooner','Forty header-only tasks per trial, with a two-second delay per task','results',{},55,40,
 ['The chart shows three trials per condition and a diamond for the mean. Completion averaged 88.87 seconds with one worker, 44.77 with two and 53.11 with automatic allocation.',
 'Two consumers overlap the controlled waits. Automatic allocation begins with one, then takes time to add the second. It finished later than fixed-two in this burst.',
 'This establishes the measured concurrency behavior. It does not establish CPU efficiency or dollar savings. Now return to the live run to check completion and the return to one.'],[],
 ['Three-run ranges are not confidence intervals. The exact trials and throughput are in B02. Mean throughput is 0.450/0.894/0.753 tasks per second. Horizontal spacing only separates overlapping trial/mean markers within a condition; the vertical axis encodes completion time.',
 'Work completion near fifty-three seconds in automatic mode differs from helper wall time near 111–113 seconds, which includes verification, stabilized scale-in and cleanup.'],[],['LIVE_DEMO_RESULTS.md']);

add('R14','Did the extra worker leave after the work finished?','Check observed capacity and correct results before calling the run passed','verify',{},30,35,
 ['Return to the live terminal and dashboard. Show the observed Ready count changing from one to two and back to one, rather than only showing a desired count.',
 'The passing scenario verifies forty correct downloads and baseline restoration. Work can finish before the helper exits because it also waits for scale-in and cleanup.'],[],
 ['The helper account is isolated from the presenter account, so its exports do not appear in the presenter UI. That absence demonstrates ownership rather than missing work.'],
 ['Wait for Scaling passed and successful restoration, then run .\\tools\\demo.ps1 -Action Status. Baseline: one ready worker, zero synthetic delay, no lab ScaledObject/HPA, no unfinished tasks/outbox.',
 'If the run is still active, use presentation contingency. If it fails, preserve its evidence and explain the obstruction. Use a labelled recorded run when necessary. After the actual talk Export and stop the existing nodes through LIVE_DEMO.md.'],['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md']);

add('R15','The evidence supports a specific failure boundary','Recovery of processes does not establish availability after losing a node','limits',{},75,45,
 ['Across the saved rehearsals, accepted intents completed after broker restoration, redelivery preserved one correct crash-target result, and all automatic trials observed the one–two–one capacity pattern.',
 'The database, broker and control plane still share one infrastructure node and disk. These checks do not establish replicated failover, permanent node or AZ recovery, CPU efficiency or cost savings.',
 'The next evaluation should use representative document work and covered resource measurements. Next ask which architecture fits the requirements if this becomes a product.'],
 ['A stopped process and destroyed storage are different failures. Kubernetes replacing a pod cannot reconstruct a missing database disk. Explain that limit beside the successful recovery rather than treating it as a broad production guarantee.',
 'SQL results and downloaded checksums establish the business outcomes. Five-second metric samples show behavior but can miss brief peaks; missing telemetry is not zero.'],
 ['Cold retained restart and unauthorized pod network denial also passed. Instructor acceptance of EC2 as the primary environment remains pending; VirtualBox/K3s is the accepted course baseline.',
 'No measured dollar savings: the official pricing estimate stayed unavailable. A twenty-dollar credit allowance was an operating bound, not a price result.']);

add('R16','Choose the simplest design that fits the work','Alternatives change operating responsibilities, while correctness still matters','choices',{},105,55,
 ['For predictably fast, small files, synchronous generation can be the best starting point. For long-running or steady work, containers keep control over execution. Managed containers and queues can reduce cluster operations.',
 'For intermittent event work that fits the service constraints, functions and a managed queue are another candidate. For large files or many downloads, object storage can hold bytes separately from database metadata.',
 'The cost is the new responsibility each choice introduces: timeouts, execution constraints, idle capacity, or coordinating an object upload with the record that says it is ready. The platform never removes the need to preserve accepted work and handle repeats safely.'],
 ['For a small production version preserving the current long-running Python roles, first evaluate ECS/Fargate with managed PostgreSQL and a suitable managed broker. It reduces node/cluster operations while retaining much of the code.',
 'For a deliberate intermittent redesign, evaluate Python Lambda event functions and SQS. SQS integration polls and can repeat deliveries, so handler completion, batch failures and database connection pressure need testing.',
 'Keep the teaching goal distinct from the product goal. The current stack makes orchestration, acknowledgements and failure boundaries visible. We do not need to redeploy it to discuss when another choice fits.'],
 ['These alternatives were neither deployed nor priced. Verify service mode, selected-Region availability, experience eligibility, current runtime limits and costs before implementation. Avoid universal function-timeout or cold-start numbers.',
 'S3 would add an upload/metadata-commit gap. Use task-specific immutable output, verify it, commit metadata, and reconcile orphan objects. Duplicate safety applies within explicit boundaries, not every arbitrary external side effect.'],[],
 ['PRESENTATION_STORY.md','SYSTEM_GUIDE.md','https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html','https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html']);

add('R17','Accepted work needs a durable path to completion','The platform can change. The acceptance and result boundaries still matter','closing',{},50,30,
 ['We used a timesheet request to make two cloud questions visible. Saved intent lets accepted work wait through the demonstrated broker outage. Saving before ACK lets the demonstrated worker failure recover with one correct result.',
 'Queue-driven control changed consumer pods as configured. The next step is representative workload and resource evaluation, with the same correctness checks.',
 'That is the useful result: an explainable path from an accepted request to a durable result, with measured behavior and a clear limit on what we have established.'],
 ['Invite a question about where work waits, what has committed at a crash point, or what changes when the second consumer starts. Use B02/B03 only when needed.'],[],[],['LIVE_DEMO_RESULTS.md','EVALUATION.md','PRESENTATION_STORY.md']);

add('B01','Presenter routes and reserve material','The same cloud argument, with different explanation depth','routes',{},0,0,
 ['Short route: all main slides except R09. Use only the spoken core, one prepared UI path and one-minute questions. R08 already supplies the storage/access boundary needed when R09 is skipped.',
 'Long route: include R09, use the extended explanations and diagram discussion, and spend longer on why each design fits. Keep implementation-reference paragraphs out of normal narration.',
 'Recovery executes once at R07. Scaling starts once at R11 and runs during R12/R13 before verification at R14. Both route totals already include those live segments.'],[],
 ['Main IDs R01–R17 replace the original S sequence. Mapping is recorded in tools/presentation/CONCISE_DECK.md. B02 contains exact trials, B03 the two duplicate windows. API/ports/threads and detailed platform internals remain in the system guide and optional notes.',
 'The full route budgets 23:55 plus 60 seconds questions = 24:55. The short budgets 12:15 plus 60 seconds questions = 13:15. These are practice budgets, not guaranteed runtimes. Allow the remaining short-route contingency for live delays.'],[],['PRESENTATION_HANDOFF.md','LIVE_DEMO.md']);

add('B02','Exact trial values and evidence','Completion seconds from workload start to the last unique result commit','trials',{},0,0,
 ['These are the original nine observations behind the chart. Throughput is forty divided by each run completion interval, then averaged per condition. Repeats are a small controlled sample.'],[],
 ['Fixed-one completion mean 88.873089, min–max 88.749168–89.036682. Fixed-two mean 44.7655306667, min–max 44.672069–44.880418. Automatic mean 53.1138546667, min–max 52.871394–53.422598.',
 'Largest sampled ready counts were 39/36/39 by condition, not guaranteed instantaneous peaks. Raw samples also cover unacked, outbox and replica state. Resource-efficiency and CPU-throughput claims remain separate work.',
 'Archive artifacts/demo/evidence-20261201-023829.tar.gz, SHA-256 818ce33e3f57208b2b9a5caba83be06b981b8949ca0f2b3dc2083ff1e632b7fd. Individual run locators are in LIVE_DEMO_RESULTS.md. The final accumulated 502 retained results are not a trial sample size.',
 'Key mechanism references: RabbitMQ confirms https://www.rabbitmq.com/docs/4.2/confirms, KEDA scaler https://keda.sh/docs/2.21/scalers/rabbitmq-queue/, K3s architecture https://docs.k3s.io/architecture.'],[],['LIVE_DEMO_RESULTS.md']);

add('B03','Why can the same task arrive again?','Both cross-system gaps favor a recoverable duplicate','duplicate',{},0,0,
 ['Publication gap: the broker can confirm before the database records publication. A restarted publisher then sees a pending outbox row and can send the same task again.',
 'Completion gap: the database can commit before ACK reaches the broker. A replacement worker can receive a task whose result already exists.',
 'The worker makes a final locked decision and uses task ID as result primary key. Repeated execution is possible; a second committed artifact is prevented within this persistence boundary.'],[],
 ['An early already-done check alone can race. Generation runs outside row locks, so the final transaction rechecks completed state before inserting bytes/checksum/status together.',
 'Publisher confirms and consumer ACKs cover separate conversations. A newly published duplicate may lack the broker redelivered flag. Deduplicate from task identity and committed state.',
 'Do not extend this claim to arbitrary email/payment/object-store side effects. They require their own coordination. POST /exports also has no client idempotency key, so browser resubmission can create a different request.'],[],
 ['PRESENTATION_STORY.md','SYSTEM_GUIDE.md','https://www.rabbitmq.com/docs/4.2/confirms']);

const coverNotes={id:'R01',full:15,short:10,core:['A user asks for a document. We study what must remain true when that request becomes background work, a component fails, or the queue grows. The timesheet application supplies the concrete workflow.'],extended:[],reference:[],operator:[],sources:['PROJECT_SPEC.md','PRESENTATION_HANDOFF.md']};
function notes(s,d){
 const cues=[d.full?`ROUTE ${d.id}: Full ${d.full}s. Short ${d.short?`${d.short}s`:'skip, use the bridge in R08'}.`:`RESERVE ${d.id}: outside both timed routes.`,...d.core.map(t=>`Spoken core: ${t}`),...d.extended.map(t=>`Long-route explanation: ${t}`),...d.reference.map(t=>`Optional deeper reference: ${t}`),...d.operator.map(t=>`Operator only: ${t}`)];
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources:d.sources.map(n=>n.startsWith('https:')?n:doc(n))});
}
function text(s,t,x,y,w,h,pt=22,bold=false,color=C.ink,name='Text',align='left'){
 const a=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});a.text=t;a.text.style={typeface:'Arial',fontSize:`${pt}pt`,bold,color,alignment:align,verticalAlignment:'top',insets:0,autoFit:'none'};return a;
}
function rect(s,x,y,w,h,fill=C.white,stroke=C.rule){return s.shapes.add({geometry:'rect',name:'Boundary',position:{left:x,top:y,width:w,height:h},fill,line:{fill:stroke,width:1.5}});}
function node(s,t,x,y,w,h,fill=C.white,geometry='rect'){
 const a=s.shapes.add({geometry,name:'Diagram node',position:{left:x,top:y,width:w,height:h},fill,line:{fill:C.accent,width:1.5}});a.text=t;a.text.style={typeface:'Arial',fontSize:'18pt',color:C.ink,alignment:'center',verticalAlignment:'middle',insets:12,autoFit:'none'};return a;
}
function link(s,a,b,from='right',to='left',dash=false){return s.shapes.connect(a,b,{kind:'straight',fromSide:from,toSide:to,line:{fill:C.accent,width:2,style:dash?'dashed':'solid'},tail:{type:'triangle',width:'sm',length:'sm'}});}
function segment(s,x,y,w,h,head=false,tail=false,dash=false){return s.shapes.add({geometry:'connector',kind:'straight',position:{left:x,top:y,width:w,height:h},line:{fill:C.accent,width:2,style:dash?'dashed':'solid'},...(head?{head:{type:'triangle',width:'sm',length:'sm'}}:{}),...(tail?{tail:{type:'triangle',width:'sm',length:'sm'}}:{})});}
function table(s,values,widths,y=222,h=350,pt=20){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:64,top:y,width:1152,height:h,columnWidths:widths,values});t.borders.assign({fill:C.rule,width:1});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){const z=t.getCell(r,c);z.fill=r===0?C.accent:r%2?C.white:C.pale;z.text.style={typeface:'Arial',fontSize:`${pt}pt`,bold:r===0,color:r===0?C.white:C.ink,alignment:r&&/^\d+(?:\.\d+)?(?::\d+)?$/.test(String(values[r][c]))?'right':'left',verticalAlignment:'middle'};}return t;
}
function rowFlow(s,items,y=235){let prev;items.forEach((a,i)=>{const n=node(s,`${a[0]}\n\n${a[1]}`,64+i*404,y,344,235);if(prev)link(s,prev,n);prev=n;});}
function base(p,d){const s=p.slides.add({width:1280,height:720});s.background.fill=C.bg;text(s,d.title,64,50,1152,66,32,true,C.ink,'Title');text(s,d.subtitle,64,132,1152,64,20,false,C.muted,'Subtitle');text(s,d.sources.includes('LIVE_DEMO_RESULTS.md')?'Source: Verified live-demo rehearsals, December 1, 2026':'Source: Timesheet Lab presentation story and system guide',64,670,1080,24,10,false,C.muted,'Source');text(s,d.id,1140,668,76,24,11,false,C.muted,'Slide ID','right');notes(s,d);return s;}

function render(s,d){
 if(d.type==='compare'){d.content.forEach((a,i)=>{const x=64+i*600;text(s,a[0],x,232,530,58,25,true,C.ink,'Panel heading');rect(s,x,302,530,2,C.rule,C.rule);text(s,a[1],x,337,530,150,24);text(s,a[2],x,525,530,106,20,false,C.muted);});}
 else if(d.type==='workflow'){rowFlow(s,[['1  Choose','Owned job\nCalendar range'],['2  Request','Save the export\nReceive acceptance'],['3  Download','Check progress\nFetch the finished CSV']]);text(s,'The demo follows one request from a receipt to a downloadable result',64,540,1152,85,24);}
 else if(d.type==='pipeline'){
  const b=node(s,'Browser',64,224,180,130),f=node(s,'Frontend\nNginx',304,224,180,130),a=node(s,'API\nFastAPI',544,224,180,130),pg=node(s,'PostgreSQL\nRequests / inputs / results',926,224,270,130,C.pale,'can');link(s,b,f);link(s,f,a);link(s,a,pg);text(s,'HTTP',255,250,70,32,15,false,C.muted);text(s,'SQL writes',760,250,150,32,16,false,C.muted);
  const p=node(s,'Publisher\nSend committed tickets',64,468,220,145),q=node(s,'RabbitMQ\nHold and deliver tickets',400,468,250,145),w=node(s,'Workers\nGenerate CSVs',850,468,290,145);link(s,p,q);link(s,q,w);segment(s,1061,354,0,48);segment(s,174,402,887,0);segment(s,174,402,0,66,false,true);segment(s,1110,354,0,114,true);text(s,'Read accepted work',340,369,365,30,16,false,C.muted);text(s,'Save result',900,419,200,30,16,false,C.muted);text(s,'AMQP',296,510,100,30,15,false,C.muted);text(s,'Delivery',680,510,150,30,16,false,C.muted);
 }
 else if(d.type==='acceptance'){
  rect(s,64,230,810,270,C.pale,C.accent);text(s,'One database commit',88,249,750,48,25,true,C.ink,'Panel heading');node(s,'Request + saved inputs\nSnapshot',92,324,340,145);node(s,'Tasks + promise to publish\nOutbox',480,324,360,145);const r=node(s,'Then return\n202 Accepted',946,282,250,170);segment(s,874,367,72,0,false,true);text(s,'The publisher retries the saved promise if the broker is unavailable',64,546,1152,64,24);text(s,'Later edits leave the accepted snapshot unchanged',64,617,1152,36,18,false,C.muted);
 }
 else if(d.type==='completion'){
  rowFlow(s,[['1  Generate','Use the saved inputs'],['2  Commit','Store CSV + completion\nfor the same task'],['3  Acknowledge','Tell RabbitMQ it can\nremove this delivery']]);
  text(s,'Crash after step 2? Redelivery checks the saved result before ACK.',64,535,1152,80,24,true);text(s,'At-least-once delivery with one authoritative saved result per task',64,619,1152,38,18,false,C.muted);
 }
 else if(d.type==='recovery'){
  table(s,[['Question','Controlled action','Evidence to check'],['Worker stops after saving?','Exit after commit, before ACK','Redelivery, one result, matching checksum'],['Broker becomes unavailable?','Stop it, accept three tasks, restore it','Three durable intents become three correct results']],[330,350,472],225,350,20);text(s,'Correct recovered files demonstrate the successful outcome',64,610,1152,48,23,true);
 }
 else if(d.type==='placement'){
  rect(s,64,223,1152,342,C.bg,C.accent);text(s,'One K3s cluster / us-east-2a / one Availability Zone',86,239,1100,42,23,true,C.ink,'Panel heading');
  rect(s,86,301,652,236,C.white,C.rule);text(s,'Infrastructure VM',106,317,610,44,24,true,C.ink,'Panel heading');text(s,'Frontend / API / publisher\nPostgreSQL / RabbitMQ\nK3s control plane / monitoring / KEDA',106,382,610,128,21);
  rect(s,782,301,410,236,C.white,C.rule);text(s,'Compute VM',802,317,370,44,24,true,C.ink,'Panel heading');node(s,'Worker\npod 1',804,380,170,134);node(s,'Worker\npod 2\nwhen needed',996,380,174,134,C.pale);
  text(s,'Private access: laptop SSH tunnel. Internal SQL and AMQP cross the node network.',64,590,1152,52,19);text(s,'Persistent state uses the infrastructure disk. Consumer count changes within the compute VM.',64,636,1152,30,17,false,C.muted);
 }
 else if(d.type==='storage'){
  const p=node(s,'PostgreSQL\nSmall CSVs + task state',64,235,335,170),q=node(s,'RabbitMQ\nQueue / message files',64,449,335,170),disk=node(s,'Separate local-path mounts\n\nOne encrypted root EBS disk\nInfrastructure node',760,277,420,250,C.pale,'can');link(s,p,disk);link(s,q,disk);text(s,'Pod persistence and retained restart passed. Permanent disk loss remains untested.',430,567,760,80,19,false,C.muted);
 }
 else if(d.type==='scaling'){
  const arr=[['Read outstanding work','RabbitMQ\nReady + unacked'],['Choose replica count','KEDA metric + HPA'],['Maintain that count','Deployment\nStart / stop pods'],['Drain the backlog','Ready consumers']];let prev;arr.forEach((a,i)=>{const n=node(s,`${a[0]}\n\n${a[1]}`,64+i*310,232,220,220);if(prev)link(s,prev,n);prev=n;});segment(s,1104,452,0,35,false,false,true);segment(s,174,487,930,0,false,false,true);segment(s,174,452,0,35,true,false,true);text(s,'Target: 5 outstanding messages per worker. Bounds: 1–2 worker pods.',64,528,1152,64,23,true);text(s,'Scale-in uses 60-second HPA stabilization. The compute VM count stays fixed.',64,612,1152,44,19,false,C.muted);
 }
 else if(d.type==='allocation'){
  rowFlow(s,[['Start with one','Submit the same\ncontrolled burst'],['Add a second','Observe Ready capacity\nwhile backlog drains'],['Return to one','Wait for stable scale-in\nand verify the outcome']]);text(s,'Watch backlog rise and drain as Ready capacity changes',64,545,1152,74,23);text(s,'Complete the work, then verify the return to one worker',64,620,1152,34,18,false,C.muted);
 }
 else if(d.type==='method')table(s,[['Keep constant','All conditions'],['Work submitted','10 requests × 4 empty jobs = 40 tasks'],['Generation','Header-only CSV + 2-second synthetic delay per task'],['Worker resources','Equal per-pod limits; one task in flight per worker'],['Evidence','3 repeats per condition; every download checksum-checked']],[330,822],222,375,20);
 else if(d.type==='results')chart(s);
 else if(d.type==='verify'){
  table(s,[['Look for','A passing run establishes'],['Observed Ready pods: 1, 2, 1','Capacity increased and returned to baseline'],['40 correct downloaded artifacts','The accepted workload completed correctly'],['Drained backlog and stable allocation','The extra processing capacity was released']],[530,622],230,330,20);text(s,'A desired count alone does not prove that a worker became Ready',64,607,1152,55,23);
 }
 else if(d.type==='limits')table(s,[['Established in this lab','Still outside the evidence'],['Correct recovery after worker crash / broker outage','Permanent disk, node or AZ loss'],['Ready workers changed from one to two to one','Replicated database / broker failover'],['Repeated delay-based completion comparison','CPU efficiency, dollar savings, production scale']],[576,576],230,360,20);
 else if(d.type==='choices')table(s,[['If the work is…','A candidate is…','The cost is…'],['Small and predictably fast','Synchronous API generation','Work shares interactive capacity'],['Steady, long or customized','Managed containers + queue','Execution capacity and service operations'],['Intermittent and event-driven','Functions + managed queue','Runtime constraints and handler redesign'],['Large files / many downloads','Object storage + metadata','Coordinate upload and completion']],[330,405,417],222,395,19);
 else if(d.type==='closing'){
  text(s,'Accepted work survived the broker interruption',64,226,1152,44,25,true,C.ink,'Panel heading');text(s,'Saved intents completed after the broker returned.',64,280,1152,50,22);
  text(s,'Redelivery preserved one correct result',64,356,1152,44,25,true,C.ink,'Panel heading');text(s,'A crash after commit recovered without another saved artifact.',64,410,1152,50,22);
  text(s,'Queue demand changed worker capacity',64,486,1152,44,25,true,C.ink,'Panel heading');text(s,'Automatic trials observed one, two, then one Ready consumer pods.',64,540,1152,50,22);
  text(s,'Next: representative document work and resource measurements',64,624,1152,36,20,false,C.muted);
 }
 else if(d.type==='routes')table(s,[['Route','How to use it','With 60s questions'],['Short: 12:15','R01–R17, skip R09; spoken core only','13:15'],['Long: 23:55','Include R09; extended explanation / discussion','24:55'],['Live overlap','Start Scaling R11, discuss R12/R13, verify R14','Already included']],[260,645,247],230,350,19);
 else if(d.type==='trials'){
  table(s,[['Condition','Trial 1','Trial 2','Trial 3','Mean tasks/s'],['Fixed one','88.749168','89.036682','88.833417','0.450'],['Fixed two','44.880418','44.744105','44.672069','0.894'],['Automatic','53.422598','52.871394','53.047572','0.753']],[260,223,223,223,223],230,325,18);
  text(s,'Raw archive, integrity hash, definitions and mechanism references are in the notes',64,607,1152,50,19,false,C.muted);
 }
 else if(d.type==='duplicate'){
  [['After broker confirmation','Outbox mark can be missing. Publisher retries the same task.'],['After result commit','ACK can be missing. Redelivery finds the same saved result.']].forEach((a,i)=>{const x=64+i*600;text(s,a[0],x,236,530,60,25,true,C.ink,'Panel heading');rect(s,x,307,530,2,C.rule,C.rule);text(s,a[1],x,349,530,170,24);});text(s,'The final locked state check and task-key uniqueness protect committed results',64,592,1152,64,23,true);
 }
}

export const TRIALS=[[88.749168,89.036682,88.833417],[44.880418,44.744105,44.672069],[53.422598,52.871394,53.047572]];
function chart(s){
 const colors=['#A1AAA3','#78877D','#C4C8C2'];const series=TRIALS.map((v,i)=>({name:['Fixed one','Fixed two','Automatic'][i],xValues:v.map((_,j)=>i+1-0.12+j*0.08),values:v,marker:{symbol:'circle',size:7,fill:colors[i]},line:{fill:'none',width:0}}));series.push({name:'Mean',xValues:[1.18,2.18,3.18],values:TRIALS.map(v=>v.reduce((a,b)=>a+b,0)/3),marker:{symbol:'diamond',size:13,fill:C.ink},line:{fill:'none',width:0}});
 s.charts.add('scatter',{position:{left:64,top:212,width:730,height:400},series,scatterOptions:{style:'marker'},hasLegend:false,xAxis:{min:0.5,max:3.5,majorUnit:1,tickLabelPosition:'none',majorGridlines:null},yAxis:{min:0,max:100,majorUnit:20,title:{text:'Completion seconds',textStyle:{typeface:'Arial',fontSize:'16pt'}},textStyle:{typeface:'Arial',fontSize:'16pt'},majorGridlines:{fill:C.rule,width:1}},chartFill:C.bg,plotAreaFill:C.bg});
 ['Fixed one','Fixed two','Automatic'].forEach((t,i)=>text(s,t,170+i*200,594,170,34,16,false,C.ink,'Chart category','center'));text(s,'Mean completion',842,230,350,42,23,true,C.ink,'Panel heading');text(s,'88.87 s   Fixed one\n44.77 s   Fixed two\n53.11 s   Automatic',842,294,360,160,22);text(s,'Each dot = one trial\nDiamond = mean\n3 trials per condition',842,480,350,115,18);text(s,'This tests overlapping waits and allocation, not CPU performance or dollar savings',64,638,1152,30,16,false,C.muted);
}

export async function buildBatch({presentation,input}){
 const selected=slides.filter(d=>input.ids.includes(d.id));for(const d of selected)render(base(presentation,d),d);return {added:selected.map(d=>d.id),count:presentation.slides.items.length};
}
export async function finish({presentation}){
 notes(presentation.slides.getItem(0),coverNotes);for(let i=0;i<slides.length;i++)notes(presentation.slides.getItem(i+1),slides[i]);
 return {slides:presentation.slides.items.length,fullSeconds:15+slides.reduce((n,d)=>n+d.full,0),shortSeconds:10+slides.reduce((n,d)=>n+d.short,0)};
}
export async function refresh({presentation,input}){
 for(const id of input.ids){const i=slides.findIndex(d=>d.id===id);if(i<0)throw Error(`Unknown slide ${id}`);const s=presentation.slides.getItem(i+1);if(s.charts.items.length||s.tables.items.length)throw Error('Preserve native data objects when repairing');for(const a of [...s.shapes.items])a.delete();const d=slides[i];text(s,d.title,64,50,1152,66,32,true,C.ink,'Title');text(s,d.subtitle,64,132,1152,64,20,false,C.muted,'Subtitle');text(s,d.sources.includes('LIVE_DEMO_RESULTS.md')?'Source: Verified live-demo rehearsals, December 1, 2026':'Source: Timesheet Lab presentation story and system guide',64,670,1080,24,10,false,C.muted,'Source');text(s,d.id,1140,668,76,24,11,false,C.muted,'Slide ID','right');notes(s,d);render(s,d);}return {repaired:input.ids};
}

// Reuse drawing primitives without regenerating the earlier deck or its presenter routes.
export { text, rect, node, link, segment, table, rowFlow, chart };

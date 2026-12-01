// Source for the saved presentation. Run buildBatch inside its connected Artifact Session.
// All technical diagrams use native shapes/connectors; measured exhibits remain editable.
import { makeSpeakerNotesParagraphs } from 'file:///C:/Users/fabri/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations/container_tools/artifact_tool_utils.mjs';

const C = {bg:'#F7F7F4',ink:'#222624',muted:'#626862',rule:'#C4C8C2',accent:'#586762',pale:'#E4E8E2',white:'#FFFFFF'};
const ROOT='C:/dev/projects/uca_cloud_computing_final_project';
const src=(s)=>`${ROOT}/docs/${s}`;
export const slides=[];
const add=(id,title,sub,type,content,full,short,notes,sources=['SYSTEM_GUIDE.md'])=>slides.push({id,title,sub,type,content,full,short,notes,sources});

add('S02','Can accepted work survive failure?', 'A timesheet application makes reliability and elasticity observable', 'columns',[
 ['Reliability','After acceptance, can a broker outage or worker crash lose a result or create a second committed artifact?'],
 ['Elasticity','Can queued demand change capacity from one to two consumers, then return it to one?']
],45,25,[
 'The product records work and generates selected timesheets. The study asks what the system promises after it accepts background work. Asynchronous means acceptance and completion happen at different times.',
 'Tiny CSVs alone do not demand this architecture. The prototype deliberately exposes mechanisms relevant to slower document work and bursty demand. The two-second delay used later is an experimental control.',
 'Define reliability as preserving these tested correctness rules. Elasticity means changing allocation with demand. Availability and durability depend on the failure being considered.',
 'Transition: first follow an ordinary user request, then inspect the boundaries that make it safe.'
]);
add('S03','The user chooses which timesheets to make','Owned jobs, calendar ranges and authenticated downloads', 'screenshot',{},120,75,[
 'Live demo: use the prepared account, three owned jobs and an eight-hour entry. A job means an employment relationship. Show Jobs and Time entries briefly, then select Acme Corporation and Empty Studio, leaving Burger King unchecked.',
 'Generate separate exports and download Acme plus the header-only Empty Studio file. Then select consolidated output and download one combined file. Explain the inclusive calendar range and America/Chicago timezone. The CSV stores 28,800 seconds for the prepared eight-hour entry.',
 'Short route: sign in beforehand and avoid typing signup fields. The browser token lives only in memory, disappears on reload and expires after thirty minutes. Signup and login are separate HTTP operations.',
 'Fallback: open the locally retained artifacts/browser/timesheets-desktop.png and demo-timesheet.csv if live networking fails. The screenshot remains outside the cloud deck because upload approval review rejected its account/workspace metadata. This slide uses an editable workflow illustration. Label any displayed screenshot as recorded evidence.',
 'Transition: the selected mode changes how much work one request creates.'
],['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md','SYSTEM_GUIDE.md']);
add('S04','One request can create several tasks','A task produces one CSV artifact', 'lanes',[
 ['Separate mode','1 request','2 selected jobs','2 tasks / 2 files'],
 ['Consolidated mode','1 request','2 selected jobs','1 task / 1 file']
],40,20,[
 'Read each row left to right. Separate mode creates one independent task per selected job, including an empty job. Consolidated mode creates one task with a job column, and empty jobs contribute no data rows.',
 'A UI job is an employer. An export task is work to generate one file. A Kubernetes Job is a different infrastructure object, used here for migrations and verification.',
 'Request counts, outbox rows and completed task counts have different denominators. Ten separate requests across four jobs create forty tasks.',
 'Transition: PostgreSQL remembers these units while separate processes move and execute work.'
]);
add('S05','PostgreSQL holds authoritative work state','The broker carries task notifications', 'overview',{},60,45,[
 'Read the upper path as browser, Nginx frontend, API and database. The frontend proxies JSON calls to FastAPI and polls owned status. The API commits the request into PostgreSQL.',
 'The publisher is a dispatcher: a separate process reading committed publish intents. RabbitMQ is the broker, a server holding waiting tickets. A consumer is an executor that receives a ticket, reads the saved inputs and generates a file.',
 'The lower path sends a small task identifier through RabbitMQ to one or two competing consumers. Workers commit results into the same database. The user reads status and downloads through the API, never directly from RabbitMQ.',
 'All three backend roles share one package/image but run as independent processes. Background processing uses internal credentials and survives the user logging out or the JWT expiring.',
 'Transition: the work must keep the meaning it had at acceptance.'
]);
add('S06','A snapshot preserves accepted inputs','Illustrative edit, not an additional measured trial', 'lanes',[
 ['Accepted export','Live entry: 8 hours','Saved snapshot: 8 hours','Every retry: 8 hours'],
 ['Later export','User edits to 6 hours','New snapshot: 6 hours','New result: 6 hours']
],45,25,[
 'A snapshot is a saved copy of selected job metadata, clipped entries, range and timezone. The application treats it as immutable after acceptance. A later rename or edit changes future exports, not accepted ones.',
 'Distinguish three meanings: PostgreSQL MVCC supplies a consistent read view, the application persists copied JSONB inputs, and a disk backup would be a separate storage artifact. We created the first two, not an EBS backup.',
 'REPEATABLE READ means the snapshot queries see one consistent committed view even while other transactions edit source records. It is not SERIALIZABLE isolation. Workers render the saved JSON, not a fresh query of mutable entries.',
 'Transition: keeping input stable solves one issue. Safely recording and notifying work introduces another.'
]);
add('S07','Two writes create a failure gap','A database commit and a broker publication are separate operations', 'columns',[
 ['Save, then publish','A crash after the save can leave accepted work without a broker notification.'],
 ['Publish, then save','A consumer can receive a task whose database transaction never commits.']
],45,0,[
 'This is the dual-write problem. Reversing the order only moves the gap. Database atomicity does not extend automatically to the RabbitMQ connection.',
 'The outbox replaces the immediate second network write with a row in the same database transaction. The publisher retries the notification later.',
 'Skip bridge for the short route: saving a request and sending a message use different systems, so a crash can split them. The next slide shows our acceptance boundary.'
]);
add('S08','Acceptance commits the publish intent too','HTTP 202 follows a successful database commit', 'acceptance',{},60,40,[
 'A transaction is a group of database changes that become authoritative together or roll back together. The outlined boundary encloses request, immutable snapshot, tasks and outbox rows in PostgreSQL.',
 'The API validates ownership of every selected job and uses a separate REPEATABLE READ session before its first snapshot query. It commits the accepted-work group, then returns HTTP 202. The response means accepted, not finished.',
 'An outbox is the database table of work notifications still needing publication. Because the API needs PostgreSQL rather than an immediate broker write, a broker outage can delay execution while acceptance continues.',
 'If the API response is lost after commit, the work still exists but the caller can be uncertain. POST /exports has no client idempotency key, so an HTTP resubmission can create a new request.',
 'Short bridge: the separate publisher later sends these committed intents to the broker. Transition to queue states if S09 is skipped.'
]);
add('S09','A confirmed publication can repeat','The confirm and the outbox update use separate systems', 'flow',[
 ['1  Publish','Persistent task ID\nMandatory routing'],
 ['2  Confirm','RabbitMQ accepts\nthe publication'],
 ['3  Crash window','Publisher exits before\nDB publication mark'],
 ['4  Retry','Same task ID can\nenter the queue again']
],45,0,[
 'Publisher confirms acknowledge broker acceptance, not document completion. Mandatory routing detects an unroutable publication. Only after confirm does the publisher commit published_at.',
 'A crash between confirm and publication-state commit leaves a pending intent even if the broker already accepted the message. The retry can publish the same task again. This deliberately favors a duplicate over losing accepted work.',
 'A broker redelivery flag and a publisher-created duplicate are different. Deduplicate by task ID and persisted state, not only by that flag.',
 'Optional-slide bridge: publication can repeat, so consumers must make repeated delivery safe.'
]);
add('S10','The broker tracks outstanding deliveries','Ready work waits. Unacknowledged work is still in progress', 'broker',{},50,20,[
 'RabbitMQ delivers shared queue work to competing consumers rather than broadcasting every task. Prefetch one permits at most one unacknowledged delivery per consumer on this channel.',
 'A ready message waits for delivery. An unacknowledged message has reached a worker but remains outstanding until its ACK. Connection loss can make it available for redelivery.',
 'Separate three acknowledgements: HTTP 202 is application acceptance, publisher confirm is broker publication acceptance, consumer ACK allows removal after safe handling. A confirm never means a CSV is ready.',
 'The durable classic queue, persistent messages, confirms and broker PVC address different failure windows. A single broker remains a single broker.',
 'Short route: define ACK as the worker telling the broker this delivery can be removed. Transition: our worker delays that signal until after result commit.'
]);
add('S11','Commit the artifact before sending ACK','The final transaction stores CSV bytes and completion together', 'flow',[
 ['1  Copy input','Record attempt\nCopy saved snapshot'],
 ['2  Generate','Render CSV outside\ntask row locks'],
 ['3  Commit','Lock and recheck\nSave result + status'],
 ['4  ACK','Remove delivery only\nafter commit succeeds']
],60,30,[
 'The first short transaction records an attempt and copies the immutable input. Potentially slow generation runs outside the task row lock so computation does not hold that lock for its entire duration.',
 'The final transaction locks the task and checks again. A concurrent duplicate may already have finished. If so, use the existing result. Otherwise insert CSV bytes, checksum and completion atomically.',
 'export_results.task_id is the primary key, enforcing one authoritative result per task. Repeated computation can occur. The worker ACK follows successful commit or verification of an existing committed result.',
 'Pika I/O stays on the connection thread while one processing executor performs work. Heartbeats continue. One pod still processes only one document at a time.',
 'Transition: crash at the narrow point after commit but before ACK.'
]);
add('S12','Redelivery finds the committed result','The injected crash occurs after commit and before ACK', 'flow',[
 ['1  Save','CSV + completion\ncommit for task T'],
 ['2  Exit 86','One-shot crash\nNo ACK sent'],
 ['3  Redeliver','Replacement receives\nthe same task T'],
 ['4  Verify + ACK','Existing result\nNo second artifact']
],45,25,[
 'The helper arms a one-shot crash flag on one pending task using operator access. Its successful result transaction clears that flag, then the process exits 86 before ACK. A replacement can recover without crashing forever.',
 'The broker detects connection loss and redelivers unacknowledged work. The replacement sees completed state and its result, then ACKs. The helper checks the actual exit/restart/redelivery and one correct result, not merely a green pod.',
 'Describe this as at-least-once delivery with idempotent persistence. Do not claim exactly-once execution. An already-completed task missing its result would violate an invariant and must not be silently ACKed.',
 'Transition: the other demo interrupts the broker rather than a consumer.'
],['SYSTEM_GUIDE.md','LIVE_DEMO_RESULTS.md']);
add('S13','Broker loss leaves demand in the outbox','The API can accept while PostgreSQL remains usable', 'flow',[
 ['1  Stop broker','Operator creates a\ncontrolled outage'],
 ['2  Accept','API commits three\ntasks + intents'],
 ['3  Wait','Publisher retries\nOutbox retains work'],
 ['4  Restore','Publisher confirms\nWorkers complete']
],40,20,[
 'The API readiness check uses PostgreSQL, deliberately excluding RabbitMQ. Accepted work remains in the outbox during this broker interruption. Liveness checks process response rather than every dependency.',
 'The publisher retains intents, records visible error types and retries with capped exponential backoff and jitter. Recovery resumes publication when the helper restores RabbitMQ.',
 'The helper deliberately stops and restores the broker. This is controlled outage recovery, not automatic failover to another broker. A database outage would prevent new durable acceptance.',
 'Three intent rows mean three tasks in this scenario. Outbox metrics count task intents, not a universal user-request count.',
 'Transition: execute Recovery once, because it includes both the worker and broker cases.'
]);
add('S14','Live recovery checks the saved result','One helper executes the worker and broker scenarios', 'demo',{
 command:'.\\tools\\demo.ps1 -Action Recovery',
 stages:[['Worker failure','Exit 86, restart, redelivery, one correct CSV'],['Broker interruption','Three accepted intents, restore, three correct results'],['Finish','passed and successful baseline restoration']],
 foot:'Recorded helper durations: 30.80–32.25 seconds across three passing runs'
},80,65,[
 'Keep Terminal A running Serve. In Terminal B run .\\tools\\demo.ps1 -Action Recovery once. Do not run separate copies on S12 and S13. Keep password/token/Secret retrieval and raw KEDA errors off the projector.',
 'Expected stages: actual worker crash after result commit, restart and redelivery, one result with matching bytes/checksum, then broker shutdown, three accepted durable intents, broker restoration and recovered results.',
 'Pass criteria: helper reports passed, one correct result for the crash target, three recovered broker-outage results, and cleanup restores fixed-one/no synthetic delay with no lab ScaledObject/HPA.',
 'Budget 80 seconds full or 65 short including explanation. Recorded helper execution was 32.25, 30.80 and 31.93 seconds. Tool duration alone is not the slide narration budget.',
 'Fallback: show the saved recovery summaries from artifacts/demo/export or the presentation backup and label them recorded evidence. Preserve any live failure evidence. After connection recovery use Reset then Status before retrying if time permits.',
 'Short transition if packaging/control slides are skipped: next place these processes on the two machines that run them.'
],['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md']);

function text(s,t,x,y,w,h,pt=22,bold=false,color=C.ink,name='Text',align='left'){
 const a=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 a.text=t; a.text.style={typeface:'Arial',fontSize:`${pt}pt`,bold,color,alignment:align,verticalAlignment:'top',insets:0,autoFit:'none'};return a;
}
function rect(s,x,y,w,h,fill=C.white,stroke=C.rule,name='Boundary'){
 return s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill,line:{fill:stroke,width:1.5}});
}
function node(s,t,x,y,w=210,h=170,fill=C.white,geometry='rect'){
 const a=s.shapes.add({geometry,name:'Diagram node',position:{left:x,top:y,width:w,height:h},fill,line:{fill:C.accent,width:1.5}});
 a.text=t; a.text.style={typeface:'Arial',fontSize:'18pt',color:C.ink,alignment:'center',verticalAlignment:'middle',insets:12,autoFit:'none'};return a;
}
function arrow(s,a,b,from='right',to='left',dash=false){return s.shapes.connect(a,b,{kind:'straight',fromSide:from,toSide:to,line:{fill:C.accent,width:2,style:dash?'dashed':'solid'},tail:{type:'triangle',width:'sm',length:'sm'}});}
function notes(s,d){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[d.full?`ROUTE ${d.id}: Full ${d.full}s. Short ${d.short?`${d.short}s.`:'SKIP. Use the optional-slide bridge.'}`:`APPENDIX ${d.id}: outside both timed routes.`,...d.notes],sources:d.sources.map(v=>v.startsWith('https:')?v:src(v))});}
function table(s,values,widths,y=216,h=340,pt=20){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:64,top:y,width:1152,height:h,columnWidths:widths,values});
 t.borders.assign({fill:C.rule,width:1});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
  const cell=t.getCell(r,c);cell.fill=r===0?C.accent:(r%2?C.white:C.pale);cell.text.style={typeface:'Arial',fontSize:`${pt}pt`,color:r===0?C.white:C.ink,bold:r===0,alignment:r>0&&/^\d+(?:\.\d+)?(?::\d+)?$/.test(String(values[r][c]))?'right':'left',verticalAlignment:'middle'};
 }
 return t;
}
function flow(s,items){items.forEach((a,i)=>{const n=node(s,`${a[0]}\n\n${a[1]}`,64+i*310,245,220,210);if(i)arrow(s,s._flowPrev,n);s._flowPrev=n;});}
function lanes(s,rows){rows.forEach((r,i)=>{let y=210+i*205;text(s,r[0],64,y,250,40,22,true);let prev;for(let j=1;j<r.length;j++){const n=node(s,r[j],330+(j-1)*310,y,245,150,j===r.length-1?C.pale:C.white);if(prev)arrow(s,prev,n);prev=n;}});}
function footer(s,d){text(s,`Source: ${d.sources.includes('LIVE_DEMO_RESULTS.md')?'Verified live-demo rehearsals, December 1, 2026':'Timesheet Lab system guide and implementation'}`,64,670,1090,24,10,false,C.muted,'Source');text(s,d.id,1140,668,76,24,11,false,C.muted,'Slide ID','right');}
function base(p,d){const s=p.slides.add({width:1280,height:720});s.background.fill=C.bg;text(s,d.title,64,50,1152,66,32,true,C.ink,'Title');if(d.sub)text(s,d.sub,64,132,1152,64,20,false,C.muted,'Subtitle');footer(s,d);notes(s,d);return s;}

export async function buildBatch({presentation,input}){
 const subset=slides.filter(d=>input.ids.includes(d.id));
 for(const d of subset){const s=base(presentation,d);renderContent(s,d);}
 return {added:subset.map(d=>d.id),total:presentation.slides.items.length};
}
export async function buildCover({presentation}){
 const s=presentation.slides.add({width:1280,height:720});s.background.fill=C.ink;
 text(s,'CSCI 6397   /   Individual cloud computing prototype',64,62,1120,40,16,false,C.rule,'Course identity');
 text(s,'A Look into Reliability and Elasticity in Event-Driven Document Generation Systems',64,150,1120,310,42,true,C.bg,'Title');
 text(s,'Fabrice Faustin',64,516,900,44,24,false,C.bg,'Presenter');
 const date=text(s,'December 1, 2026',64,575,900,35,16,false,C.rule,'Date');date.text.style={italic:true};
 for(let i=0;i<5;i++)rect(s,922+i*55,612,24,24,i===4?C.rule:C.accent,'none','Pipeline motif');
 return {slideCount:presentation.slides.items.length};
}
function renderContent(s,d){const c=d.content;
 if(d.type==='columns'){c.forEach((r,i)=>{let x=64+i*600;text(s,r[0],x,232,530,52,26,true);rect(s,x,292,530,2,C.rule,C.rule);text(s,r[1],x,324,520,264,24);});}
 else if(d.type==='flow')flow(s,c);
 else if(d.type==='lanes')lanes(s,c);
 else if(d.type==='screenshot'){
  flow(s,[['1  Record','Choose a job\nSave a work interval'],['2  Select','Pick dates and\nowned jobs'],['3  Generate','Separate files or\none combined CSV'],['4  Download','Poll progress\nFetch owned results']]);
  text(s,'An empty selected job produces a successful header-only separate file',64,542,1152,80,24);
 }
 else if(d.type==='overview'){
  const b=node(s,'Browser',64,226,180,130);const f=node(s,'Nginx\nfrontend',304,226,180,130);const a=node(s,'FastAPI\nAPI',544,226,180,130);const pg=node(s,'PostgreSQL\nAuthoritative state',926,226,270,130,C.pale,'can');arrow(s,b,f);arrow(s,f,a);arrow(s,a,pg);text(s,'HTTP / JSON',120,195,550,30,15,false,C.muted);
  const pub=node(s,'Publisher\nRead outbox',64,460,220,130);const mq=node(s,'RabbitMQ\nTask notifications',400,460,250,130);const w=node(s,'Workers\n1–2 consumers',850,460,290,130);
  s.shapes.add({geometry:'connector',kind:'straight',position:{left:1061,top:356,width:0,height:44},line:{fill:C.accent,width:2}});
  s.shapes.add({geometry:'connector',kind:'straight',position:{left:174,top:400,width:887,height:0},line:{fill:C.accent,width:2}});
  s.shapes.add({geometry:'connector',kind:'straight',position:{left:174,top:400,width:0,height:60},line:{fill:C.accent,width:2},tail:{type:'triangle',width:'sm',length:'sm'}});
  arrow(s,pub,mq);arrow(s,mq,w);
  s.shapes.add({geometry:'connector',kind:'straight',position:{left:1110,top:356,width:0,height:104},line:{fill:C.accent,width:2},head:{type:'triangle',width:'sm',length:'sm'}});
  text(s,'Read committed outbox',340,367,350,30,15,false,C.muted);text(s,'AMQP',294,492,100,30,15,false,C.muted);text(s,'Delivery',679,492,130,30,15,false,C.muted);text(s,'Result commit',870,417,220,30,15,false,C.muted);
 }
 else if(d.type==='acceptance'){
  rect(s,64,224,790,270,C.pale,C.accent);text(s,'One PostgreSQL transaction at REPEATABLE READ',88,245,738,54,23,true);['Request + snapshot','Export tasks','Outbox intents'].forEach((t,i)=>node(s,t,88+i*250,329,220,130));
  const commit=node(s,'COMMIT\nsucceeds',922,266,270,150);text(s,'Then return HTTP 202',900,455,300,90,25,true);text(s,'Publisher sends the committed intents later',64,546,1120,70,24);arrow(s,s.shapes.items.find(x=>x.name==='Boundary'),commit);
 }
 else if(d.type==='broker'){
  const q=node(s,'RabbitMQ exports queue\nReady + unacknowledged',64,258,340,240,C.pale);const w1=node(s,'Worker pod 1\nOne unacked delivery',800,215,350,160);const w2=node(s,'Worker pod 2\nOne unacked delivery',800,435,350,160);arrow(s,q,w1);arrow(s,q,w2);text(s,'ACK follows the saved result',64,544,680,56,25,true);text(s,'Prefetch 1 limits each consumer to one outstanding delivery',64,612,1150,42,20);
 }
 else if(d.type==='demo'){
  rect(s,64,216,1152,96,C.ink,C.ink);text(s,c.command,88,244,1100,52,24,true,C.white);table(s,[['Observe','Pass criteria'],...c.stages],[300,852],342,245,20);text(s,c.foot,64,609,1152,48,17,false,C.muted);
 }
 else renderLater(s,d);
}

add('S15','Images package code. Containers execute it','Docker builds the image. K3s uses containerd to run it', 'flow',[
 ['Source','Code + lockfiles\nVersioned commands'],['OCI image','Packaged filesystem\nRuntime + libraries'],['Container / pod','Isolated process\nShared node kernel'],['Ubuntu VM','Virtual CPU / RAM\nDisk + network']
],40,0,[
 'An image is the packaged starting filesystem and metadata. A container is a running process with isolated resource views and limits. A pod is the Kubernetes scheduling/lifecycle unit containing our container. A node is the VM running those pods.',
 'Linux namespaces isolate views and cgroups control resources. Containers on one node share its kernel. Each VM boots its own kernel on provider-managed physical infrastructure. Two EC2 VMs do not establish physical-host separation.',
 'One backend image runs three independent commands: timesheet-api, timesheet-publisher and timesheet-worker. The frontend builds with Node/Vite but serves static assets with Nginx. Docker Compose supports local development/integration; it does not manage the deployed cluster.',
 'Skip bridge: the same backend image runs separate API, publisher and consumer pods. K3s maintains those workloads on our existing VMs.'
]);
add('S16','Kubernetes reconciles desired workloads','A running container and a Ready application are different observations','flow',[
 ['API + controllers','Record desired state\nCreate required pods'],['Scheduler','Choose an eligible\nnode using requests'],['Kubelet','Node agent maintains\nassigned pods'],['containerd','Start containers\nReport observations']
],55,0,[
 'Reconciliation means repeatedly comparing declared state with observed state and acting to reduce the difference. A Deployment maintains interchangeable replicas, through a ReplicaSet. A scheduler places an unscheduled pod on a suitable node. Kubelet maintains assigned pods using containerd.',
 'The Kubernetes API server is the administrative entry point, separate from the Timesheet API. Single-server K3s stores control objects in embedded SQLite. Application users, entries and results remain in PostgreSQL.',
 'Readiness determines whether traffic should reach a pod. Liveness can trigger process restart. API readiness checks database connectivity, while actual successful work supplies stronger evidence than a Ready label alone.',
 'Skip bridge: a node is a VM, and a pod packages a running container. K3s manages our two nodes as one cluster.'
]);
add('S17','One cluster runs on two existing VMs','Self-managed K3s in us-east-2a, one Availability Zone','topology',{},50,35,[
 'Short-route definitions: a node is one VM, a pod packages a running container, and K3s manages these two nodes as one cluster. Browser access is privately forwarded over SSH.',
 'The infrastructure node runs K3s server/control state, PostgreSQL, RabbitMQ, frontend, API, publisher, Prometheus/Grafana and KEDA. The compute node runs K3s agent and one or two application consumer pods plus required system components.',
 'Each m7i-flex.large exposes 2 vCPU and 8 GiB RAM. Each worker requests 500m CPU/96 MiB and is limited to 500m/256 MiB. 500m means half of one CPU unit. Two worker pods share the existing compute VM.',
 'Node selectors enforce placement. A desired pod can remain Pending if eligible capacity is unavailable. Adding a consumer does not provision another VM. This is K3s on EC2, not EKS.',
 'Diagram shows the verified running arrangement. Both instances were last confirmed stopped at 02:41 Central on December 1. We did not start them to author this deck.',
 'Transition: inspect the storage underneath the stateful pods.'
]);
add('S18','Persistent volumes survive specific failures','Both application data stores use the infrastructure root disk','storage',{},45,25,[
 'Read downward from PostgreSQL result bytes and RabbitMQ files through separate pod mounts/local-path directories to one 40 GiB encrypted gp3 root EBS filesystem. PVCs are storage claims, not extra EBS disks in this deployment.',
 'PostgreSQL requests 2 GiB and RabbitMQ 1 GiB through local-path. Those sizes are not enforced quotas on the shared root filesystem. No EBS CSI driver dynamically creates separate disks here.',
 'Pod replacement can mount the same existing directory. Normal EC2 stop/start retains the root disk. Explicit termination deletes the root under this template. Node/disk/AZ loss remains outside demonstrated availability.',
 'Small CSVs live in PostgreSQL so artifact bytes and completion commit atomically. This trades database growth/file-serving load for an auditable boundary. It does not supply off-node backups or replication.',
 'Short bridge if S19 is skipped: the private network carries SQL and AMQP between these two nodes. Next examine the controller that changes consumer count.'
]);
add('S19a','Browser access uses two private forwards','Operator access stays separate from application identity','flow',[
 ['Laptop browser','HTTP loopback\n127.0.0.1:18080'],['SSH local forward','Encrypted TCP 22\nCurrent operator /32'],['Host port-forward','kubectl authorizes\na pod-forward stream'],['Frontend pod','Nginx serves UI\nand proxies API calls']
],30,0,[
 'The laptop SSH -L listener forwards loopback traffic to a host loopback listener. Remote kubectl port-forward service/frontend selects a backing pod and opens a Kubernetes-authorized stream. Responses follow the reverse path.',
 'This operator path differs from normal pod-to-Service traffic. Another computer cannot use our loopback URL. Public IPs change after stop/start, so fresh endpoints/host-key bindings and venue SSH access must be checked before a live talk.',
 'The application JWT proves a user to FastAPI. It grants no Kubernetes privileges. The operator uses SSH and Kubernetes credentials. No public application/database/broker/control endpoint or load balancer was deployed.',
 'Skip bridge: private operator tunnels reach the app, while ordinary application traffic uses internal service names and cross-node networking.'
]);
add('S19b','Pod packets travel over the VM network','VXLAN encapsulates the SQL packet without encrypting it','flow',[
 ['Worker pod','TCP SQL request\nService DNS lookup'],['Compute routing','Service destination\nResolves to endpoint'],['Private VPC path','Outer VXLAN packet\nUDP 8472'],['Infrastructure pod','Decapsulate\nPostgreSQL TCP 5432']
],30,0,[
 'The VPC network between VM interfaces is the underlay. Flannel supplies the pod overlay. VXLAN wraps an inner packet in an outer UDP envelope addressed to the other node, then removes that envelope at the receiver. SQL remains TCP.',
 'CoreDNS maps Service names to stable service addresses. Service routing chooses current pod endpoints. KEDA runs in another namespace and therefore uses rabbitmq.timesheet-lab.svc.cluster.local rather than an ambiguous short name.',
 'Security groups act at VM interfaces, NetworkPolicy at permitted pod paths, and application authorization at records. VXLAN and private IPs do not provide application TLS. Internal HTTP/SQL/AMQP remain prototype private protocols.',
 'Skip bridge: the scaling controller reads broker demand over the private management endpoint.'
]);
add('S20','Queue demand changes worker replicas','KEDA supplies the metric. HPA adjusts the Deployment','scaling',{},70,45,[
 'KEDA means Kubernetes Event-driven Autoscaling. Its RabbitMQ HTTP QueueLength trigger reads ready plus unacknowledged messages. HPA means Horizontal Pod Autoscaler, the controller adjusting replica count from this external metric.',
 'Follow the loop: queue counts feed KEDA and its metrics adapter, HPA recommends replicas, Deployment/ReplicaSet creates pods, scheduling/kubelet starts them, and consumers drain demand. Prometheus observes independently and is not this trigger source.',
 'Policy: target five outstanding messages per worker, minimum one and maximum two. Approximate desired replicas are clamp(ceil((ready+unacked)/5),1,2). Timing, tolerance, history and metric failures affect real decisions.',
 'HPA retains recent recommendations through sixty-second downscale stabilization. This is the two-to-one control, not KEDA cooldown for scale-to-zero. Minimum one means no scale-to-zero here.',
 'Desired count and Ready count differ during startup. This controller changes pods on the compute VM, not EC2 allocation. Outbox demand during broker loss is outside this broker metric.',
 'Transition: launch the scenario, then explain method/results while it runs.'
]);
add('S21','Start the live allocation scenario','Leave it running while discussing the next two slides','demo',{
 command:'.\\tools\\demo.ps1 -Action Scaling',
 stages:[['Launch once','Keep Serve alive. Avoid other manual exports.'],['Observe','Ready workers change from one to two.'],['Return on S24','Verify completion, scale-in and baseline restoration.']],
 foot:'Recorded total helper time: 110.60–112.93 s, including scale-in and cleanup'
},20,15,[
 'In Terminal B run .\\tools\\demo.ps1 -Action Scaling once. Keep Serve alive in Terminal A. Launch before additional narration and move immediately to method and results.',
 'S21–S24 overlap the actual execution with explanation: full 140 seconds, short 115 seconds. Do not add a separate two-minute wait to the route total. Recorded wall duration was 110.60–112.93 seconds, so the short route has little slack.',
 'Do not create other exports during the helper. Its temporary account isolates its results from the presenter account. This is expected ownership behavior.',
 'If it cannot finish, use overall contingency or show the saved automatic run, explicitly recorded. Do not report an unfinished helper as passed. Return on S24 for actual pass/cleanup checks.'
],['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md']);
add('S22','Hold the workload and pod limits constant','Three trials per allocation condition, December 1, 2026','table',{
 values:[['Control','Common setting'],['Workload','10 requests × 4 empty jobs = 40 tasks'],['Generation','Header-only CSV + 2-second synthetic delay per task'],['Per worker','500m CPU limit, 256 MiB memory limit, prefetch 1'],['Admission','Sequential, no competing browser exports'],['Verification','Download every result and compare SHA-256']],
 widths:[290,862],pt:20,h:370
},35,25,[
 'This is a controlled latency/concurrency and allocation demonstration. Empty-job snapshots generate header-only CSVs. The two-second synthetic delay makes concurrency and the control loop observable, not CPU rendering throughput.',
 'Both nodes reported NTP synchronization before measurements. Completion runs from infrastructure workload start immediately before first admission to the latest unique task database completion timestamp. It includes admission/publication/queue/processing, excludes initial rollout/final cleanup.',
 'All nine comparison runs used forty tasks and equal per-worker limits. Three repetitions per condition are a small sample. The second repetition ran fixed-two before fixed-one, so grouped trial labels do not imply one universal ordering.',
 'Continue while the live Scaling helper runs. Next compare saved measurements using the same units.'
],['LIVE_DEMO_RESULTS.md','EVALUATION.md']);
add('S23','Two consumers reduced completion time','Controlled header-only workload with a 2-second delay per task','results',{},55,40,[
 'Read the vertical axis in seconds, with lower completion time better. Each condition shows three individual trial points and a larger mean marker. Small differences among repeats can overlap at this full zero-based scale. These three-run ranges are not confidence intervals.',
 'Fixed-one mean is 88.87 seconds, fixed-two 44.77, automatic 53.11. Mean per-run throughput is 0.450, 0.894 and 0.753 tasks/s respectively. This experiment supports overlapping waits and controller response under these settings.',
 'Two fixed consumers roughly halved elapsed time here. Automatic starts with one, incurs controller/startup delay, then increases capacity. It completes later than fixed-two in this burst. We did not measure dollars saved or establish CPU efficiency.',
 'Helper wall time is a separate measure: automatic work completes near 53 seconds, but verifying stabilized scale-in and cleanup takes about 111–113 seconds total. Transition: return to the still-running helper and inspect its actual outcome.'
],['LIVE_DEMO_RESULTS.md']);
add('S24','Verify completion and return to one worker','A completed workload precedes the end of the scaling helper','demo',{
 command:'.\\tools\\demo.ps1 -Action Status',
 stages:[['Capacity','Observed Ready count: one, then two, then one'],['Correctness','All 40 artifacts download and match checksums'],['Cleanup','passed, fixed-one, zero delay, no lab HPA']],
 foot:'If the live run is unfinished or failed, identify it clearly and use saved evidence'
},30,35,[
 'Return to the live terminal/Grafana. Show demand draining and Ready worker replicas. A desired replica setting alone is insufficient; verify observed readiness and final one-worker state.',
 'Wait for the Scaling helper final passed and cleanup/restoration result, then run Status. Expected baseline is one ready worker, no synthetic delay, no lab ScaledObject/HPA and no unfinished tasks/pending outbox.',
 'Live scope includes checking all forty downloads/checksums. These helper exports belong to its disposable account, not the presenter account. No result appearing in the presenter UI is not evidence of lost work.',
 'Full block budget across S21–S24 is 140 seconds and short 115, already including execution overlap. Use remaining talk contingency if required. If interrupted, preserve evidence, reconnect/Reset/Status, and report the obstruction without claiming a pass.',
 'After the actual talk: Export evidence and stop both existing instances using the operational guide. Do not terminate their retained root disks merely as demo cleanup.',
 'Short transition if S25 is skipped: these checks support specific recovery and allocation claims, within the boundaries on the next slide.'
],['LIVE_DEMO.md','LIVE_DEMO_RESULTS.md']);
add('S25','Each evidence source answers a different question','Persisted business state anchors correctness','columns',[
 ['SQL and downloaded bytes','Which accepted tasks completed? Is there one result each? Do the checksums match?'],
 ['Metrics and correlated logs','When did backlog, capacity or a process change? Which task attempt crossed the failure window?']
],35,0,[
 'SQL timestamps/result constraints provide durable completion evidence. The stored checksum and actual downloaded bytes establish artifact integrity. Structured logs correlate request/task IDs with attempts, exits and redeliveries.',
 'Prometheus scrapes every five seconds and Grafana queries those series. A sampled maximum may miss a short queue peak. A counter can reset on restart or miss a final in-memory update after commit. Missing telemetry is not zero.',
 'Avoid high-cardinality task IDs in metric labels. Keep exact IDs in logs/SQL/raw evidence. The dashboard panel historically called Unpublished requests actually counts task outbox rows, so explanatory copy uses pending intents.',
 'Optional-slide bridge: multiple evidence sources support the demonstrated claims, but do not expand the failure boundary.'
]);
add('S26','Demonstrated recovery has a clear boundary','Worker replicas do not replicate the database or broker','table',{
 values:[['Supported by saved checks','Still unestablished'],['Process crash, redelivery, one correct result','Permanent node, disk or AZ loss'],['Broker outage, durable intents, recovery','Replicated broker/database failover'],['Pod replacement and retained cold restart','Representative CPU and resource efficiency'],['Queue-driven Ready workers: 1, 2, 1','Dollar savings or general production scale']],widths:[576,576],pt:20,h:365
},50,40,[
 'This lab has one infrastructure failure domain for control plane, database, broker and their node-local state. A second consumer protects neither data availability nor disk loss. Same-AZ EC2 nodes do not prove multi-AZ or known physical-host separation.',
 'The rehearsals test real process/pod paths and a retained cold restart. Broker restoration is operator-controlled. Unauthorized pod network access denial also passed. These do not establish high availability after permanent infrastructure loss.',
 'Prototype tradeoffs include shared backend Secret distribution and private internal protocols. Production work would separate per-role credentials/permissions, review TLS/RBAC and implement tested backups and required availability.',
 'Course scope: VirtualBox/K3s is the accepted baseline. Instructor acceptance of EC2 as primary remains unconfirmed. Budget scope was a $20-credit allowance without Paid upgrade, not measured dollar savings. Official pricing estimate stayed unavailable.',
 'Transition: compare platforms by what they manage and which correctness obligations remain.'
],['SYSTEM_GUIDE.md','LIVE_DEMO_RESULTS.md','PROGRESS.md']);
add('S27','Other platforms preserve the same invariants','Design alternatives only, outside the deployed lab','table',{
 values:[['Platform','What changes','What remains'],['Current K3s / EC2','We operate nodes and cluster','Stable input and durable acceptance'],['ECS / Fargate','Managed container execution','Outbox and duplicate-safe result commit'],['Lambda / SQS','Event-triggered handlers and queue polling','Safe retries, ownership and completion']],widths:[280,435,437],pt:20,h:340
},60,30,[
 'For this course, keeping the verified platform exposes virtualization, orchestration, packet and failure mechanisms. For a small production product retaining the long-running Python roles, evaluate ECS/Fargate and managed PostgreSQL/queue to reduce cluster operations.',
 'For an intermittent queue-driven redesign, evaluate Python Lambda event functions with On-Demand capacity and SQS. An event source mapping polls and invokes handlers. Duplicate delivery, batch failures, timeouts and database connection pressure still need design and tests.',
 'Neither platform makes a database write plus a queue send atomic. The outbox or another explicitly designed durable relay remains. Neither permits ACK/deletion before a committed result.',
 'For larger files, S3 object storage can decouple bytes from PostgreSQL, but object upload and metadata commit create another failure gap. Use task-specific immutable keys, verify the object, commit metadata, then reconcile orphan objects. This is a proposal, not implemented work.',
 'Short route: name reduced platform operations, then state that stable inputs, durable intent and duplicate-safe completion remain. Detailed alternatives are in the appendix.'
]);
add('S28','The tested guarantees are specific and useful','Next: representative workload and resource evaluation','closing',[
 ['Accepted demand survived broker interruption','Three repeated recovery runs retained and completed the test intents.'],
 ['Redelivery preserved one correct result','A real crash after commit/before ACK recovered without another artifact.'],
 ['Queue demand changed consumer capacity','All automatic trials observed one, two, then one Ready workers.']
],40,25,[
 'Conclude from actual evidence: accepted work survived the demonstrated temporary broker outage, a committed result survived redelivery after worker failure, and demand changed consumer allocation as configured.',
 'The comparative trials quantify the disclosed delay-based workload. Next evaluate representative CSV sizes or bounded CPU work, common observation windows and covered resource telemetry. Also implement a fixed-offset second burst before claiming that experiment automated.',
 'For a production objective, first decide required failure tolerance and operating model. Managed hosting can reduce operations but the same acceptance/result invariants remain.',
 'Full timed route is 23:15 plus 90 seconds questions = 24:45. Short is 11:55 plus 60 seconds questions = 12:55. These include the overlapping live execution. Questions can use the appendix. The 10–15-minute course slot uses the short route.'
],['LIVE_DEMO_RESULTS.md','EVALUATION.md']);

function renderLater(s,d){const c=d.content;
 if(d.type==='table')table(s,c.values,c.widths,216,c.h??360,c.pt??20);
 else if(d.type==='topology'){
  rect(s,64,216,1152,370,C.bg,C.accent);text(s,'One K3s cluster / one AZ',86,232,1000,42,22,true);
  rect(s,86,292,660,265,C.white,C.rule);rect(s,792,292,400,265,C.white,C.rule);
  text(s,'Infrastructure node',106,308,615,44,24,true);text(s,'K3s server + control state\nPostgreSQL / RabbitMQ\nFrontend / API / publisher\nPrometheus / Grafana / KEDA',106,374,600,170,21);
  text(s,'Compute node',812,308,360,44,24,true);text(s,'K3s agent + containerd\nWorker pod 1\nWorker pod 2 when allocated',812,374,350,150,21);
  text(s,'Each VM: 2 vCPU / 8 GiB RAM     Each worker limit: 500m CPU / 256 MiB',64,607,1152,44,18,false,C.muted);
 }
 else if(d.type==='storage'){
  lanes(s,[['PostgreSQL','CSV + completion','Local-path PVC','40 GiB root EBS'],['RabbitMQ','Queue / message files','Separate PVC','Same root disk']]);
  text(s,'Pod persistence and retained restart passed. Disk / node / AZ failover remains unproven.',64,618,1152,38,17,false,C.muted);
 }
 else if(d.type==='scaling'){
  flow(s,[['RabbitMQ','Ready + unacked\nHTTP queue metric'],['KEDA / HPA','Target 5 per worker\nMin 1 / max 2'],['Deployment','Desired replicas\nCreate / remove pods'],['Ready workers','Consume and ACK\nReduce backlog']]);
  for(const p of [{left:1104,top:455,width:0,height:30},{left:174,top:485,width:930,height:0}])s.shapes.add({geometry:'connector',kind:'straight',position:p,line:{fill:C.accent,width:2,style:'dashed'}});
  s.shapes.add({geometry:'connector',kind:'straight',position:{left:174,top:455,width:0,height:30},line:{fill:C.accent,width:2,style:'dashed'},head:{type:'triangle',width:'sm',length:'sm'}});
  text(s,'Approximate desired = clamp(ceil(outstanding / 5), 1, 2)',64,506,1152,50,24,true);text(s,'60-second HPA downscale stabilization. Pods share the existing compute VM.',64,585,1152,52,20);
 }
 else if(d.type==='results'){
  const groups=[[88.749168,89.036682,88.833417],[44.880418,44.744105,44.672069],[53.422598,52.871394,53.047572]];
  const colors=['#A1AAA3','#78877D','#C4C8C2'];const series=groups.map((v,i)=>({name:['Fixed one','Fixed two','Automatic'][i],xValues:v.map((_,j)=>i+1+(j-1)*0.065),values:v,marker:{symbol:'circle',size:7,fill:colors[i]},line:{fill:'none',width:0}}));
  series.push({name:'Mean',xValues:[1,2,3],values:groups.map(v=>v.reduce((a,b)=>a+b,0)/3),marker:{symbol:'diamond',size:13,fill:C.ink},line:{fill:'none',width:0}});
  s.charts.add('scatter',{position:{left:64,top:210,width:730,height:400},series,scatterOptions:{style:'marker'},hasLegend:false,xAxis:{min:0.5,max:3.5,majorUnit:1,tickLabelPosition:'none',majorGridlines:null},yAxis:{min:0,max:100,majorUnit:20,title:{text:'Completion seconds',textStyle:{typeface:'Arial',fontSize:'16pt'}},textStyle:{typeface:'Arial',fontSize:'16pt'},majorGridlines:{fill:C.rule,width:1}},chartFill:C.bg,plotAreaFill:C.bg});
  ['Fixed one','Fixed two','Automatic'].forEach((t,i)=>text(s,t,170+i*200,593,170,34,16,false,C.ink,'Chart category','center'));
  text(s,'Mean completion',842,228,350,42,23,true);text(s,'88.87 s   Fixed one\n44.77 s   Fixed two\n53.11 s   Automatic',842,292,360,160,22);text(s,'3 trial points per condition\nDiamond = mean\n40 tasks per trial',842,480,350,115,18);
  text(s,'Latency / concurrency evidence. CPU performance and dollar savings remain unmeasured.',64,637,1152,30,16,false,C.muted);
 }
 else if(d.type==='closing'){c.forEach((r,i)=>{let y=220+i*138;text(s,String(i+1).padStart(2,'0'),64,y,80,80,34,true,C.accent);text(s,r[0],174,y,1042,42,24,true);text(s,r[1],174,y+56,1030,68,21);});}
 else if(d.type==='references'){
  text(s,'Project evidence',64,225,520,45,25,true);text(s,'System guide and architecture\nLive demo guide and measured rehearsals\nEvaluation protocol and progress record\nRaw archive + per-run queue / replica samples',64,302,520,275,21);
  text(s,'Primary technical references',664,225,550,45,25,true);text(s,'RabbitMQ acknowledgements and confirms\nPostgreSQL transaction isolation\nK3s architecture and Kubernetes controllers\nKEDA RabbitMQ scaler / HPA behavior\nAWS Fargate and Lambda with SQS',664,302,550,290,21);
  text(s,'Direct links, run locators and archive integrity hash are in the speaker notes',64,610,1152,44,18,false,C.muted);
 }
 else throw new Error(`Unknown layout ${d.type}`);
}

add('A01','Presenter delivery routes','Appendix material stays outside both timed routes','table',{
 values:[['Route','Use','Narration + demo','With questions'],['Extended preparation','Every main slide, S01–S28','23:15','24:45'],['Course presentation','Skip optional IDs below','11:55','12:55'],['Short-route skips','S07, S09, S15, S16, S19a/b, S25','Use notes bridges','Keep contingency']],widths:[295,447,205,205],pt:19,h:350
},0,0,[
 'Stable IDs appear in the lower right, so S19a/b split the networking budget without renumbering subsequent content. There are 29 main slides including the cover and 14 appendix slides.',
 'Full main narration totals 1,395 seconds, 23:15. Add 90 seconds questions for 24:45. Short totals 715 seconds, 11:55. Add 60 seconds questions for 12:55, leaving roughly two minutes within a fifteen-minute slot.',
 'In the short route, skip S07, S09, S15, S16, S19a, S19b and S25. Follow short cues on other slides. S17 supplies node/pod/cluster definitions omitted with S15–S16.',
 'Execute Recovery once on S14. Launch Scaling once on S21, explain S22/S23 while it runs, and inspect completion on S24. The block is 140 seconds full and 115 short, including actual execution. Do not double-count scenario waiting.',
 'Both routes require practice, network readiness and fallback. Do not call a pending or failed helper passed merely to satisfy a narration budget.'
],['PRESENTATION_HANDOFF.md','LIVE_DEMO.md']);
add('A02','HTTP families and ownership rules','The browser proxy adds /api to these backend paths','table',{
 values:[['API family','Operations / success','Boundary'],['Authentication','POST /auth/signup 201; /login 200','Verified JWT identity, default expiry 30 min'],['Jobs / entries','GET, POST, PUT; entry DELETE 204','Only owned records; archived jobs persist'],['Exports','POST /exports 202; GET status','Snapshot/tasks/outbox commit before 202'],['Files','GET /exports/{request}/files/{task}','Owned request membership + committed bytes'],['Errors','401 auth; 404 missing/foreign; 409 not ready','422 invalid input; no partial acceptance']],widths:[235,485,432],pt:18,h:390
},0,0,[
 'Authentication establishes identity; authorization checks ownership. The API derives user ID from the verified token, never a client owner field. Foreign records generally return the same 404 as missing records.',
 'Memory-only JWT disappears on reload. Logout removes the browser token but does not revoke an issued token immediately. No refresh token/email delivery/password reset in this prototype.',
 'All selected jobs must be owned. Separate output creates N tasks, consolidated one. Date ranges are inclusive locally, converted to a half-open UTC interval; overlapping entries are clipped and durations preserve integer seconds.',
 'POST /exports has no client idempotency key. Worker task deduplication does not deduplicate a repeated HTTP submission.'
],['SYSTEM_GUIDE.md']);
add('A03','Relational data supports two atomic boundaries','Application snapshots persist copied inputs as JSONB','lanes',[
 ['Owned source data','User','Jobs','Time entries'],
 ['Accepted work','Request + snapshot','Tasks + outbox','Result keyed by task']
],0,0,[
 'The top row shows ownership relationships. One user owns jobs and export requests; each job owns entries. Export tasks belong to an accepted request. Separate tasks select a snapshotted job; consolidated task job_id is null.',
 'Acceptance transaction: request, JSONB snapshot, tasks and outbox. Result transaction: result bytes/checksum and terminal task state. Outbox publication state commits separately after broker confirm.',
 'export_results.task_id primary key enforces one result per task. Foreign keys/checks/uniqueness protect integrity, but API ownership queries remain required.',
 'REPEATABLE READ supplies one MVCC read view while copying source data. It does not mean all possible concurrent transactions behave as SERIALIZABLE. The saved JSON snapshot then stabilizes later work.'
]);
add('A04','Concurrent duplicates meet a final row lock','Generation can overlap. Final persistence rechecks completed state','lanes',[
 ['Attempt A','Copy snapshot','Compute outside lock','Lock, save, commit'],
 ['Attempt B','Copy same snapshot','May also compute','Lock, find result, ACK']
],0,0,[
 'This is an illustrative concurrency sequence, not an additional measured trial. At final persistence, both attempts lock the same task. The one arriving second observes the first committed result rather than replacing or duplicating it.',
 'The database primary key on result task ID is a final guard. Application state checks and the transaction keep completed status and artifact bytes aligned. Computation itself can repeat.',
 'Publisher duplication is a different window: RabbitMQ confirm before DB published_at commit. A new publication with the same ID may lack the redelivered flag. Broker connection-loss redelivery may set it. Both use the same task/result check.'
]);
add('A05','Worker threads preserve broker communication','One I/O thread and one processing executor per pod','table',{
 values:[['Condition','Worker outcome'],['Normal or existing result','Commit or verify, then ACK on connection thread'],['Retryable generation failure','Record error, delay, NACK / requeue'],['Malformed / missing / exhausted task','Reject without requeue to dead-letter route'],['PostgreSQL unavailable','Never ACK an uncommitted result'],['SIGTERM','Stop consuming, drain within 60-second grace']],widths:[450,702],pt:20,h:390
},0,0,[
 'The Pika connection thread services AMQP heartbeats and ACK/NACK operations. A single-thread processing executor renders the artifact while the I/O loop remains responsive. This is still one-task concurrency per pod.',
 'AMQP heartbeat is thirty seconds. Prefetch is one. MAX_ATTEMPTS=3 is the persisted generation-failure threshold, not a bound on every dependency reconnect/redelivery.',
 'A graceful stop cancels new consumption and attempts to finish work. Forced termination after sixty seconds can interrupt it. Correctness still comes from unacked redelivery plus idempotent result persistence.',
 'The dead-letter exchange/queue holds rejected deliveries for operator diagnosis. It is not automatic repair or replicated queue durability. Publisher backoff caps at ten seconds plus up to half a second jitter.'
]);
add('A06','Ports belong to different trust boundaries','Principal paths, not a complete firewall rule set','table',{
 values:[['Port / protocol','Role','Boundary'],['22 TCP','Operator SSH','Current public IPv4 /32'],['6443 TCP; 10250 TCP','Kubernetes API / kubelet','Lab nodes and authorized operator stream'],['8472 UDP','Flannel VXLAN','Private node-to-node underlay'],['5432 TCP; 5672 TCP','PostgreSQL / RabbitMQ AMQP','Permitted application roles'],['15672 TCP; 15692 TCP','Scaler management / broker metrics','KEDA / Prometheus'],['8000; 9001; 9002 TCP','API / publisher / worker metrics','Internal and permitted scrapers']],widths:[315,425,412],pt:18,h:410
},0,0,[
 'CoreDNS lookup example: rabbitmq.timesheet-lab.svc.cluster.local. The full name matters from KEDA namespace. The first short-name scaling failure was retained separately from corrected runs.',
 'AWS security group filters VM-interface traffic. Kubernetes NetworkPolicy filters permitted pod paths. App JWT/ownership rules protect records. A namespace alone is not a firewall.',
 'Normal pod-Service routing is not the same path as kubectl port-forward. Successful operator forwarding does not prove an unauthorized pod can connect. Saved policy tests included unauthorized DNS success but SQL/AMQP/metadata denial.',
 'Frontend, Grafana and Prometheus use laptop loopback 18080, 13000 and 19090 through private forwards. Their service ports differ. Internal SQL/AMQP/HTTP do not use application TLS in this prototype.'
]);
add('A07','Source becomes images, manifests and running pods','Operator helper sync differs from application deployment','flow',[
 ['Repository','Python / React\nLockfiles + tests'],['Docker build','Shared backend image\nStatic Nginx image'],['Distribution','Transfer archive\nImport to containerd'],['Deployment','Kustomize manifests\nHelm for KEDA']
],0,0,[
 'Build code with locked dependencies, transfer the image archive and import into both nodes, apply manifests with explicit commands/limits/selectors, then roll out and verify. Changing Windows source does not change an already imported image.',
 'Backend Dockerfile uses Python 3.13.1 slim and uv 0.11.2. Frontend build stage uses Node 24.15.0 and final Nginx 1.28.0. Installed K3s is v1.36.6+k3s1 and KEDA chart/app 2.21.1. These are recorded deployment facts, not proposed upgrades.',
 'Alembic migration Job runs before application readiness gating. Deployments maintain API/publisher/worker/frontend; single-replica StatefulSets associate database/broker identities with PVCs.',
 'CloudFormation declares the EC2/VPC infrastructure. Cloud-init/systemd bootstrap K3s and two-hour boot-relative shutdown. The small operator Python helpers execute directly on infrastructure, so Sync does not rebuild app images.',
 'The lab has no ECR registry or autoscaling VM group. Docker Compose remains separate local integration infrastructure.'
]);
add('A08','Storage lifetimes differ by layer','A persistent claim does not supply a backup','table',{
 values:[['State','Backing','Survives / limits'],['Business data + CSVs','PostgreSQL / local-path / root EBS','Relevant pod replacement, retained stop/start'],['Broker state','Separate local-path directory, same root','Broker restart; no replicated failover'],['Cluster objects / Secrets','Single K3s SQLite on root','Separate control state; privileged access matters'],['Prometheus samples','emptyDir, six-hour retention','Temporary, export before pod/node loss'],['Raw trial evidence','Host files + checksum-verified laptop archive','Offline record independent of dashboard']],widths:[315,415,422],pt:18,h:390
},0,0,[
 'PVC requests are 2 GiB PostgreSQL and 1 GiB RabbitMQ, directories on the existing forty-GiB root. The compute root is twenty GiB. These are not independent replicas or dynamically created EBS volumes per claim.',
 'Explicit EC2 termination deletes its root under this template; ordinary stop/start retains it. Retained disks continue usage while stopped. Cleanup was planned for December 8 within the previously chosen retention window.',
 'EBS encryption and K3s secret encryption at rest do not prevent an authorized cluster administrator reading runtime secrets. The shared backend Secret exposes more role keys than needed. Split per-role mounts and DB permissions for a production design.',
 'No root-disk deletion recovery or node/AZ failover was established. Do not infer it from a StatefulSet or a successful pod restart.'
]);
add('A09','Individual trials and exact units','Completion seconds from workload start to last committed task','table',{
 values:[['Condition','Trial 1','Trial 2','Trial 3','Mean tasks/s'],['Fixed one','88.749168','89.036682','88.833417','0.450'],['Fixed two','44.880418','44.744105','44.672069','0.894'],['Automatic','53.422598','52.871394','53.047572','0.753']],widths:[260,223,223,223,223],pt:18,h:330
},0,0,[
 'Mean completion equals the arithmetic mean of the three completion intervals. Displayed means are 88.87, 44.77 and 53.11 seconds. Throughput for each trial is 40 divided by that interval, then averaged across repetitions.',
 'Observed completion min–max: fixed-one 88.749168–89.036682, fixed-two 44.672069–44.880418, automatic 52.871394–53.422598 seconds. Three-run ranges are not confidence intervals.',
 'Sampled ready maxima by condition are 39, 36 and 39 messages, not guaranteed instantaneous peaks. Automatic helper wall time is 110.60–112.93 seconds. Recovery helper wall time is 32.25/30.80/31.93 seconds. Do not mix these denominators.',
 'Raw archive: artifacts/demo/evidence-20261201-023829.tar.gz. SHA-256: 818ce33e3f57208b2b9a5caba83be06b981b8949ca0f2b3dc2083ff1e632b7fd. Individual directories and scope are in LIVE_DEMO_RESULTS.md.',
 'Final history of 502 retained results is accumulated state, not a trial sample size. Keep the intentional failed interruption separate from twelve passing rehearsal helpers.'
],['LIVE_DEMO_RESULTS.md']);
add('A10','A container alternative retains process roles','Proposed ECS / Fargate design, not deployed','flow',[
 ['API service','Authenticate owner\nCommit accepted intent'],['Managed PostgreSQL','Snapshots / outbox\nOne result per task'],['Publisher + queue','Relay durable intent\nAllow duplicates'],['Worker service','Fargate execution\nCommit, then ACK']
],0,0,[
 'This diagram groups roles for comparison rather than showing every request direction. API and publisher each access PostgreSQL. Publisher sends to a reviewed managed broker/queue. Workers consume and read/write the same authoritative state.',
 'ECS manages container services/tasks. Fargate supplies execution capacity without a customer-managed EC2 node fleet. An ECS task is a container execution unit, distinct from our export task. Preserve independent API/publisher/worker services.',
 'Queue-driven ECS service scaling would replace KEDA/HPA. Review front door/TLS, service networking/IAM, runtime resources, drain behavior and managed stateful services. Long-running services can consume allocation while idle.',
 'This direction can preserve more current code than a function rewrite when Kubernetes is no longer a requirement. It does not remove the acceptance/outbox and duplicate-safe completion protocols. No eligibility, pricing or deployment result is claimed.'
],['SYSTEM_GUIDE.md']);
add('A11','A serverless redesign uses queue-triggered handlers','Proposed Python Lambda / SQS design, not deployed','flow',[
 ['HTTP API','API Gateway\nPython handlers'],['Database + relay','Accepted snapshot\nDurable outbox'],['SQS','Visibility timeout\nRepeatable delivery'],['Lambda handler','Generate + commit\nSuccessful batch response']
],0,0,[
 'The API handler commits accepted state. A separate durable outbox relay sends task IDs into SQS. Lambda event-source integration polls messages and invokes generation handlers. The handler uses authoritative snapshots and persists completion safely.',
 'For an intermittent queue-driven redesign, evaluate Python Lambda event functions with On-Demand capacity. This is a proposed operating model, not a migration completed for the lab. Review real generation duration/dependencies, concurrency, quotas and DB connection pressure.',
 'Lambda/SQS integration can redeliver messages. Successful handling lets integration delete them. Implement partial-batch responses so one failed record does not unnecessarily replay successful peers. Database idempotence remains necessary.',
 'Changing from a daemon to handlers is a code/design change. Keep managed PostgreSQL to preserve relational semantics if that is the objective. A different database engine is not a transparent connection-string change.',
 'Keep all eventual project resources in selected Region us-east-2 and verify experience eligibility and scope/cost before any implementation. This comparison itself creates nothing.'
],['SYSTEM_GUIDE.md']);
add('A12','Large objects introduce another write gap','Proposed object-storage extension, not implemented','flow',[
 ['Generate','Render bytes from\nimmutable snapshot'],['Upload + verify','Task-specific\nimmutable object key'],['Commit metadata','Checksum + key\nTask completion'],['Reconcile','Find orphan objects\nRetry safely']
],0,0,[
 'Object storage keeps bytes under keys rather than storing them in a database row. It can serve larger artifacts independently. The API must still check ownership before returning a short-lived download permission.',
 'An object upload and PostgreSQL metadata commit use separate systems. Strong storage consistency does not give an atomic cross-service transaction. Proposed protocol: use task-specific immutable keys, verify upload, commit metadata/completion, then reconcile orphan objects.',
 'Retry should verify/reuse the same task output rather than create unlimited unrelated keys. The current tiny CSV design deliberately keeps bytes and status inside one database commit, avoiding this protocol.'
]);
add('A13','The next evaluation needs representative work','Planned work, beyond the saved concurrency rehearsals','columns',[
 ['Workload and repetition','Freeze dataset, arrival schedule and per-pod limits. Add representative CSV sizes or disclosed CPU work. Use a fixed-offset second burst.'],
 ['Resource evidence','Measure covered CPU-seconds and Ready worker-seconds over a common window. Retain failures and validate every result checksum.']
],0,0,[
 'Calibrate once, freeze parameters, and repeat at least three times per condition with rotated order. Measure producer/admission timing so shared database or load generator bottlenecks remain visible.',
 'Current CLI supports one burst and observation tail. Schedule or implement the second burst at a fixed offset before claiming a burst-idle-second-burst experiment automated.',
 'Use covered CPU-core time series to compute CPU-seconds, Ready replica histories to compute worker-seconds, and report missing telemetry coverage. These are resource/allocation measures, not dollar cost.',
 'Preserve unsuccessful trials with causes/exclusions. Continue ownership/snapshot/outbox/duplicate/post-commit-crash checks using real PostgreSQL/RabbitMQ. SQLite cannot establish PostgreSQL concurrency semantics.',
 'Resolve instructor acceptance of EC2 as primary separately from measured engineering results. Do not restart, resize or expand the stopped lab merely to finish slide authoring.'
],['EVALUATION.md','LIVE_DEMO_RESULTS.md']);
add('A14','Sources and reproducible evidence','Local evidence establishes lab claims. Primary references explain mechanisms','references',{},0,0,[
 'Local sources: docs/PROJECT_SPEC.md, docs/SYSTEM_GUIDE.md, docs/LIVE_DEMO.md, docs/LIVE_DEMO_RESULTS.md, docs/EVALUATION.md and docs/PROGRESS.md. The report and slide source do not substitute for raw evidence.',
 'RabbitMQ: https://www.rabbitmq.com/docs/4.2/confirms and https://www.rabbitmq.com/docs/4.2/reliability. PostgreSQL: https://www.postgresql.org/docs/17/transaction-iso.html.',
 'K3s: https://docs.k3s.io/architecture. Kubernetes: https://kubernetes.io/docs/concepts/overview/components/ and https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/.',
 'KEDA: https://keda.sh/docs/2.21/scalers/rabbitmq-queue/ and https://keda.sh/docs/2.21/reference/scaledobject-spec/.',
 'Alternatives: https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html and https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html. These are design comparisons, not deployed components.',
 'Raw archive integrity hash and individual run paths are on A09 and in LIVE_DEMO_RESULTS.md. Generated screenshots and raw evidence stay local/ignored, with no private keys, passwords or tokens in this deck.'
],['SYSTEM_GUIDE.md','LIVE_DEMO_RESULTS.md']);

export async function repairAndInspect({presentation}){
 const cover=presentation.slides.getItem(0);
 cover.speakerNotes.text=makeSpeakerNotesParagraphs({cues:['ROUTE S01: Full 15s. Short 10s.','Opening: I use a timesheet app to study what accepted background work means when a broker or worker fails, and how queued demand changes consumer capacity. The application is the concrete workflow. The architecture and measured behavior are the study.','Use the short route for the recorded 10–15-minute course requirement. A01 lists the skips and timing. Transition to the engineering question on S02.'],sources:[src('PROJECT_SPEC.md'),src('PRESENTATION_HANDOFF.md')]});
 for(let i=0;i<slides.length;i++)notes(presentation.slides.getItem(i+1),slides[i]);
 for(const sh of cover.shapes.items)if(String(sh.text??'').includes('December 1, 2026'))sh.text.style={italic:true};
 return {slideCount:presentation.slides.items.length,fullSeconds:15+slides.reduce((a,d)=>a+d.full,0),shortSeconds:10+slides.reduce((a,d)=>a+d.short,0)};
}

for(const id of ['S09','S10','S11','S12','A04','A05'])slides.find(d=>d.id===id).sources.push('https://www.rabbitmq.com/docs/4.2/confirms');
for(const id of ['S20','A14'])slides.find(d=>d.id===id).sources.push('https://keda.sh/docs/2.21/scalers/rabbitmq-queue/');
for(const id of ['S27','A10','A14'])slides.find(d=>d.id===id).sources.push('https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html');
for(const id of ['S27','A11','A14'])slides.find(d=>d.id===id).sources.push('https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html');

export async function refreshSlides({presentation,input}){
 const ids=input.ids;
 for(const d of slides.filter(x=>ids.includes(x.id))){
  const index=d.id.startsWith('A')?29+Number(d.id.slice(1))-1: d.id==='S19a'?18:d.id==='S19b'?19:Number(d.id.slice(1))-(Number(d.id.slice(1))<20?1:0);
  const s=presentation.slides.getItem(index);
  if(s.charts.items.length||s.tables.items.length)throw new Error(`Refresh ${d.id} through its existing native evidence objects to preserve their data`);
  for(const a of [...s.shapes.items])a.delete();
  text(s,d.title,64,50,1152,66,32,true,C.ink,'Title');if(d.sub)text(s,d.sub,64,132,1152,64,20,false,C.muted,'Subtitle');footer(s,d);notes(s,d);renderContent(s,d);
 }
 return {refreshed:ids};
}

// Final diagram-led sequence. All mutations run against the saved Spaces presentation.
import {slides} from './final_narration.mjs';
import {render as reviewedRender} from './build_submission_slides.mjs';
import {text,rect,node,link,segment} from './build_concise_slides.mjs';
import {makeSpeakerNotesParagraphs} from 'file:///C:/Users/fabri/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations/container_tools/artifact_tool_utils.mjs';
export {slides};
const ROOT='C:/dev/projects/uca_cloud_computing_final_project';
const C={bg:'#F7F7F4',ink:'#222624',muted:'#626862',rule:'#C4C8C2',accent:'#586762',pale:'#E4E8E2',white:'#FFFFFF'};
const words=t=>t.trim().split(/\s+/).length;
const label=(s,t,x,y,w=350,h=42,pt=20)=>text(s,t,x,y,w,h,pt,false,C.muted);
const arrow=(s,x,y,w,h=0)=>segment(s,x,y,w,h,false,true);
function row(s,items,y=285,h=155){let previous;items.forEach((t,i)=>{const a=node(s,t,64+i*404,y,344,h);if(previous)link(s,previous,a);previous=a;});}
function notes(s,d){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[`Transcript: ${d.transcript}`,`Condensed narration: ${d.condensed}`,...(d.optional?['Timing flexibility: this detail slide may be skipped. Continue with the next slide; its opening supplies the transition.']:[]),...d.operator.map(t=>`Operator only: ${t}`),...d.reference.map(t=>`Reference only: ${t}`)],sources:d.sources.map(x=>x.startsWith('https:')?x:`${ROOT}/docs/${x}`)});}
function heading(s,d){
 const section=d.section==='Further considerations'?'Further considerations: proposed AWS design':d.section==='Prototype'?'Timesheet Lab: implementation and evidence':d.section==='Problem'?'The reporting scenario':d.section;
 text(s,section,64,22,1152,24,11,false,C.muted,'Section');
 text(s,d.title,64,50,1152,66,32,true,C.ink,'Title');
 text(s,d.subtitle,64,132,1152,64,20,false,C.muted,'Subtitle');
 const source=d.section==='Prototype'&&d.n>=14?'Source: Verified live-demo rehearsals, December 1, 2026':d.section==='Further considerations'?'Sources: AWS service documentation and system-design references in notes':'Source: Timesheet Lab system guide and presentation story';
 text(s,source,64,672,1060,22,10,false,C.muted,'Source');text(s,String(d.n),1154,669,62,24,11,false,C.muted,'Slide number','right');
}
function body(p,d){const s=p.slides.add({width:1280,height:720});s.background.fill=C.bg;if(d.type!=='thanks')heading(s,d);notes(s,d);render(s,d);return s;}
export async function initialize({presentation}){
 const title=presentation.slides.getItem(1).shapes.items.find(x=>x.name==='Title')?.text.toString();
 if(presentation.slides.items.length!==20||title!=='Month-end reports arrive together')throw Error('Inspect saved state before replacing the reviewed 20-slide body');
 const fs=await import('node:fs/promises');await fs.mkdir(`${ROOT}/artifacts/presentation-final`,{recursive:true});await fs.writeFile(`${ROOT}/artifacts/presentation-final/before.json`,JSON.stringify(presentation.toProto()));
 presentation.slides.keep([0]);notes(presentation.slides.getItem(0),slides[0]);return {retainedCover:true,slides:1};
}
export async function buildBatch({presentation,input}){
 const ds=slides.filter(d=>d.n>1&&input.numbers.includes(d.n));
 if(!ds.length||presentation.slides.items.length!==ds[0].n-1)throw Error('Batch would duplicate slides or break source order; inspect save state');
 ds.forEach(d=>body(presentation,d));return {added:ds.map(d=>d.n),count:presentation.slides.items.length};
}
export async function refresh({presentation,input}){
 for(const n of input.numbers){const d=slides.find(a=>a.n===n),s=presentation.slides.getItem(n-1);if(s.tables.items.length||s.charts.items.length)throw Error('Preserve native evidence objects');for(const a of [...s.shapes.items])a.delete();if(d.type!=='thanks')heading(s,d);notes(s,d);render(s,d);}
 return {repaired:input.numbers};
}
export function timing(){
 const estimate=key=>slides.map(d=>({n:d.n,seconds:Math.max(d.n===1?10:d.n===32?5:20,Math.ceil(words(d[key])/130*60)+6)}));
 const expanded=estimate('transcript'),condensed=estimate('condensed');
 // Demo narration overlaps execution. The scaling block includes final verification/scale-in.
 for(const v of [expanded,condensed]){v[13].seconds=Math.max(v[13].seconds,60);v[14].seconds=Math.max(v[14].seconds,75);}
 for(const [v,total] of [[expanded,140],[condensed,115]]){const used=v.slice(16,19).reduce((a,d)=>a+d.seconds,0);v[18].seconds+=Math.max(0,total-used);}
 return {words:slides.reduce((a,d)=>a+words(d.transcript),0),condensedWords:slides.reduce((a,d)=>a+words(d.condensed),0),expandedSeconds:expanded.reduce((a,d)=>a+d.seconds,0),condensedSeconds:condensed.reduce((a,d)=>a+d.seconds,0),expanded,condensed,optionalSlides:slides.filter(d=>d.optional).map(d=>d.n)};
}
export async function audit({presentation}){
 const fs=await import('node:fs/promises');const records=presentation.slides.items.map((s,i)=>({number:i+1,title:s.shapes.items.find(a=>a.name==='Title')?.text.toString(),subtitle:s.shapes.items.find(a=>a.name==='Subtitle')?.text.toString(),notes:s.speakerNotes.text,tables:s.tables.items.length,charts:s.charts.items.length,shapes:s.shapes.items.map(a=>({name:a.name,text:a.text?.toString(),position:a.position}))}));
 if(records.length!==slides.length||records.some((r,i)=>r.title!==slides[i].title))throw Error('Saved narrative differs from source');
 if(records.some(r=>!r.notes.includes('Transcript:')))throw Error('Missing native transcript');
 const root=`${ROOT}/artifacts/presentation-final`;await fs.mkdir(root,{recursive:true});await fs.writeFile(`${root}/readback.json`,JSON.stringify({records,definitions:slides,timing:timing()},null,2));await fs.writeFile(`${root}/saved-proto.json`,JSON.stringify(presentation.toProto()));
 const script=['PRESENTATION TRANSCRIPT','A Look into Reliability and Elasticity in Event-Driven Document Generation Systems','Fabrice Faustin / CSCI 6397 / December 1, 2026','','This is authored narration for rehearsal. Native slide notes also contain condensed narration, operational cues and source references. Bracketed actions below are stage directions.','',...slides.flatMap(d=>[`SLIDE ${d.n}: ${d.title}`,...(d.n===14?['[Demonstrate one prepared export.]']:d.n===15?['[Run Recovery once and wait for verified restoration.]']:d.n===17?['[Start Scaling once. Narrate slides 17 and 18 while it runs.]']:d.n===19?['[Check the actual run and wait for verified restoration.]']:[]),d.transcript,''])].join('\n');
 await fs.writeFile(`${ROOT}/tools/presentation/PRESENTATION_TRANSCRIPT.txt`,script,'utf8');
 return {slides:records.length,nativeNotes:records.filter(r=>r.notes.includes('Transcript:')).length,nativeTables:records.reduce((a,r)=>a+r.tables,0),nativeCharts:records.reduce((a,r)=>a+r.charts,0),timing:timing(),transcriptSaved:true};
}
function replaceText(s,from,to){const a=s.shapes.items.find(x=>x.text?.toString()===from);if(a)a.text=to;}
function render(s,d){
 if(['outbox','queue','ack','pipeline','placement','workflow','scaling','method','results','objects','compute','database','conclusion'].includes(d.type)){
  reviewedRender(s,d);
  if(d.type==='placement')replaceText(s,'Data persists on the infrastructure disk. Pod replication does not replicate that state.','Persistent data shares the infrastructure disk and node.');
  if(d.type==='compute')replaceText(s,'Both are event-driven. Hosting and push/poll delivery are separate choices.','Bound worker concurrency around database and downstream capacity.');
  if(d.type==='database')replaceText(s,'Reject new durable acceptance\n\nDo not ACK unsaved results\n\nReconnect and retry safely','Pause new acceptance\n\nRetain uncommitted deliveries\n\nReconnect and retry safely');
  if(d.type==='results'){for(const a of s.shapes.items){const t=a.text?.toString()||'';if(t.includes('not CPU')||t.includes('not production'))a.text='Two-second synthetic delay and header-only output isolate concurrency and controller behavior';}}
  return;
 }
 if(d.type==='scenario2'){
  row(s,['Record work\nSeveral jobs','Select reporting period\nOwned jobs and dates','Request timesheets\nOne or more files'],285,220);
  text(s,'Several users may need their reports at the same time',64,570,1152,70,24);
 }else if(d.type==='synchronous'){
  const b=node(s,'Browser\nRequest an export',64,285,260,170),a=node(s,'API process\nRead + generate',470,285,330,170),db=node(s,'Database\nReporting inputs',946,285,260,170,C.pale,'can');link(s,b,a);link(s,a,db);label(s,'HTTP request',327,300,143,44,17);label(s,'Read',831,320,100,36,17);
  segment(s,635,455,0,80);segment(s,194,535,441,0);segment(s,194,455,0,80,true);label(s,'Return the finished file',310,490,400);text(s,'The browser waits while the API generates the document',64,609,1152,50,23);
 }else if(d.type==='pressure'){
  ['Export request','Another export','Interactive request'].forEach((t,i)=>{node(s,t,64,252+i*118,260,80);segment(s,324,292+i*118,76,0);});segment(s,400,292,0,236);arrow(s,400,410,100);const a=node(s,'Shared API capacity\n\nGenerate documents\nServe interactive traffic',500,306,320,208);const out=node(s,'HTTP responses',970,348,240,124);link(s,a,out);
  text(s,'Longer generation and bursts increase demand on the same processes',64,607,1152,55,22);
 }else if(d.type==='initialAsync'){
  const b=node(s,'Browser\nRequest / follow status',64,235,220,110),a=node(s,'API\nAccept the request',454,235,300,110),db=node(s,'Database\nSaved request',974,235,240,110,C.pale,'can'),q=node(s,'Message queue\nTask notification',454,490,300,125),w=node(s,'Worker\nGenerate + save result',974,490,240,125);link(s,b,a);link(s,a,db);link(s,a,q,'bottom','top');link(s,q,w);link(s,w,db,'top','bottom');label(s,'1  Save',797,246,160,36,18);label(s,'2  Publish',627,388,240,36,18);label(s,'Task delivery',788,510,180,36,17);
  segment(s,604,345,0,65);segment(s,174,410,430,0);segment(s,174,345,0,65,true);label(s,'3  Return a receipt',64,435,330,36,18);
 }else if(d.type==='dualwrite'){
  text(s,'Save first',64,217,300,42,23,true,C.ink,'Panel heading');row(s,['Database commit\nRequest exists','Process stops\nBefore publication','Queue has no task\nWork waits undispatched'],273,135);
  text(s,'Publish first',64,444,300,42,23,true,C.ink,'Panel heading');row(s,['Message published\nWorker can receive it','Process stops\nBefore DB commit','Request is missing\nWorker cannot load it'],496,135);
 }else if(d.type==='relay'){
  row(s,['Read due outbox rows\nCommitted task identity','Publish + confirm\nBroker accepts delivery','Record publication\nCommit dispatch state'],280,165);
  label(s,'Crash after confirmation, before saving',740,470,460,66,19);segment(s,842,445,0,28,false,false,true);
  text(s,'The publisher retries uncertain outcomes with the same task identity',64,569,1152,65,24);
 }else if(d.type==='implementation'){
  reviewedRender(s,{type:'pipeline'});
  for(const [from,to] of [['Browser','React browser'],['API\nAccept / status / download','FastAPI\nAccept / status / download'],['Database\nAccepted state + results','PostgreSQL\nInputs / outbox / results'],['Publisher\nRead saved intents','Publisher process\nRead committed outbox'],['Broker queue\nTask notifications','RabbitMQ\nTask-ID messages'],['Workers\nRead inputs / save results','Worker processes\nGenerate + commit']])replaceText(s,from,to);
 }else if(d.type==='recoveryDiagram'){
  text(s,'Worker interruption',64,214,1100,42,23,true,C.ink,'Panel heading');row(s,['Result commits\nWorker exits before ACK','Broker redelivers\nReplacement checks task','One persisted result\nMatching checksum'],266,130);
  text(s,'Broker interruption',64,437,1100,42,23,true,C.ink,'Panel heading');row(s,['Broker is down\nAPI accepts three tasks','Outbox retains intent\nBroker is restored','Three files complete\nChecksums verified'],489,130);
 }else if(d.type==='scaleIn'){
  const ys=[481,286,481],xs=[230,640,1050];segment(s,130,565,1000,0);label(s,'Observed Ready workers',64,210,600,45,23);segment(s,xs[0],ys[0],xs[1]-xs[0],0);segment(s,xs[1],ys[1],0,ys[0]-ys[1]);segment(s,xs[1],ys[1],xs[2]-xs[1],0);segment(s,xs[2],ys[1],0,ys[2]-ys[1]);
  [1,2,1].forEach((v,i)=>{node(s,String(v),xs[i]-48,ys[i]-38,96,76,C.pale);text(s,['Before burst','During burst','After stabilization'][i],xs[i]-150,590,300,42,20,false,C.ink,'Text','center');});label(s,'40 matching artifacts and successful baseline restoration in each passing run',64,644,1152,27,17);
 }else if(d.type==='apiScale'){
  node(s,'Application\nLoad Balancer',64,341,220,138);node(s,'API replica 1',454,258,270,110);node(s,'API replica 2',454,453,270,110);node(s,'Shared database\nAccepted state',954,321,260,190,C.pale,'can');
  segment(s,284,410,88,0);segment(s,372,313,0,195);arrow(s,372,313,82);arrow(s,372,508,82);segment(s,724,313,115,0);segment(s,724,508,115,0);segment(s,839,313,0,195);arrow(s,839,416,115);label(s,'ECS/Fargate or EKS',454,215,600,36,20);text(s,'Shared authentication, admission limits and a total database connection budget',64,616,1152,48,21);
 }else if(d.type==='publisherScale'){
  node(s,'Outbox\nDue publication intents',64,321,260,190,C.pale,'can');node(s,'Publisher 1\nClaim + publish',474,258,290,110);node(s,'Publisher 2\nClaim + publish',474,453,290,110);node(s,'Broker\nConfirmed task delivery',964,321,250,190);
  segment(s,324,416,70,0);segment(s,394,313,0,195);arrow(s,394,313,80);arrow(s,394,508,80);segment(s,764,313,95,0);segment(s,764,508,95,0);segment(s,859,313,0,195);arrow(s,859,416,105);label(s,'Coordinated claims',64,243,330,45,21);text(s,'Watch pending intent age, claim contention and broker confirmation latency',64,616,1152,48,21);
 }else if(d.type==='brokerScale'){
  node(s,'Route by key',64,349,235,145);const ys=[234,389,544];ys.forEach((y,i)=>{node(s,`Queue ${i+1}`,474,y,250,90,C.pale);node(s,`Consumer group ${i+1}`,964,y,250,90);segment(s,299,421,95,0);segment(s,394,279,0,310);arrow(s,394,y+45,80);arrow(s,724,y+45,240);});text(s,'Choose ordering boundaries and preserve downstream headroom',64,637,1152,36,20);
 }else if(d.type==='deadletter'){
  const labels=['Work queue','Bounded retries','Dead-letter queue','Inspect + correct'];let prev;labels.forEach((t,i)=>{const a=node(s,t,64+i*310,302,220,150,i===2?C.pale:C.white);if(prev)link(s,prev,a);prev=a;});segment(s,1104,452,0,87);segment(s,174,539,930,0);segment(s,174,452,0,87,true);label(s,'Controlled redrive with the same task identity',325,563,800,48,22);
 }else if(d.type==='databaseScale'){
  ['API replicas','Publishers','Workers'].forEach((t,i)=>{node(s,t,64,241+i*132,260,86);segment(s,324,284+i*132,75,0);});segment(s,399,284,0,264);arrow(s,399,395,80);node(s,'Primary database\nAuthoritative transactions',479,300,300,190,C.pale,'can');node(s,'Read replica\nSuitable read traffic',954,300,260,190,C.white,'can');arrow(s,779,395,175);label(s,'Async replication',794,249,420,45,21);label(s,'Acceptance / claims / completion',454,527,440,70,20);label(s,'Lag-tolerant reads',954,527,260,65,20);text(s,'Budget connections and concurrency across all process replicas',64,623,1152,44,22);
 }else if(d.type==='clientIdempotency'){
  const c=node(s,'Client\n\nFirst request\nRetry with key K',64,270,260,220),a=node(s,'API replicas\n\nAuthorize owner\nMatch key + inputs',484,270,300,220),db=node(s,'Database\n\nAtomic key record\nOriginal export ID',954,270,260,220,C.pale,'can');link(s,c,a);link(s,a,db);label(s,'POST + key K',324,295,160,42,17);label(s,'Lookup + save',790,295,165,42,17);segment(s,634,490,0,61);segment(s,194,551,440,0);segment(s,194,490,0,61,true);text(s,'A matching retry receives the original export request',64,608,1152,54,24);
 }else if(d.type==='temporaryCleanup'){
  text(s,'Task exit',64,216,1100,42,23,true,C.ink,'Panel heading');row(s,['Worker scratch files','Success / failure cleanup','Release temporary space'],268,115);text(s,'Interrupted attempt',64,430,1100,42,23,true,C.ink,'Panel heading');row(s,['Partial uploads\nOrphan objects','Check task state + safe age','Abort / reconcile\nAbandoned output'],483,130);
 }else if(d.type==='retention'){
  text(s,'User-visible results',64,216,1100,42,23,true,C.ink,'Panel heading');row(s,['Completed document\nOwned result metadata','Download retention\nAvailability policy','Expire / archive\nUpdate API status'],268,120);text(s,'Dispatch and retry records',64,431,1100,42,23,true,C.ink,'Panel heading');row(s,['Published outbox\nIdempotency records','Retry + audit window\nRecovery evidence','Archive / purge\nBound storage growth'],483,130);
 }else if(d.type==='thanks'){
  s.background.fill=C.ink;text(s,'Thank you',64,258,1152,95,48,true,C.white,'Title');text(s,'Questions are appreciated',64,372,1152,65,26,false,'#CBD3CB','Subtitle');rect(s,64,488,240,4,C.accent,C.accent);
 }else throw Error(`Missing renderer: ${d.type}`);
}

import fs from 'node:fs/promises';
import path from 'node:path';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const skill=process.env.PRESENTATIONS_SKILL_DIR;
if(!skill) throw Error('Set PRESENTATIONS_SKILL_DIR to the presentations skill directory');
const {makeSpeakerNotesParagraphs,applyPresentationChartFont}=await import(path.join(skill,'container_tools/artifact_tool_utils.mjs'));
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(path.join(skill,'container_tools/native_layout_slots.mjs'));
const root=path.resolve(process.env.REPO_ROOT || process.cwd());
const work=path.resolve(process.env.DECK_BUILD_DIR || '/tmp/honest-alpha-evidence-story'),out=path.join(work,'build');
const P=Presentation.create({slideSize:{width:1280,height:720}});
const C={paper:'#F4F3EF',ink:'#152F42',muted:'#506675',blue:'#246784',pale:'#DCE8EC',gold:'#B28448',red:'#AB493C',white:'#FFFFFF'};
const font='Arial';
const repo='https://github.com/roshan-k-patel/AC215_honest-alpha';
const src=p=>repo+'/blob/milestone4/'+p;
const url='https://honest-alpha-api-545275608783.us-central1.run.app';
const rubric='https://harvard-iacs.github.io/2026-AC215/milestone4/';
const tf='https://notes.wisprflow.ai/shared/z7-evVRU2wUpRb9uenCq2BBg2_aEH5FHGoIbNO-lXsw';
const sheets=[];
const style=(size=20,color=C.ink,bold=false)=>({typeface:font,fontSize:size+'pt',color,bold,insets:{left:0,right:0,top:0,bottom:0},verticalAlignment:'top'});
const master=P.masters.add('Evidence story');
addSlideNumber(master,{position:{left:1190,top:676,width:35,height:20},style:style(10,C.muted)});
const layout=P.layouts.add('Argument');layout.setParentLayoutId(master.id);
const titleSlot=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:64,top:46,width:1152,height:60},style:style(32,C.ink,true)});
const subSlot=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:64,top:116,width:1152,height:62},style:style(18,C.muted)});
function rect(s,x,y,w,h,fill,line='none'){return s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{fill:line,width:line==='none'?0:1}})}
function txt(s,t,x,y,w,h,size=20,color=C.ink,bold=false,name='Text'){const a=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});a.text=t;a.text.style=style(size,color,bold);return a;}
function slide(title,sub,seconds,cues,sources=[]){const s=P.slides.add({layoutId:layout.id});s.background.fill=C.paper;fillLayoutSlot(s,titleSlot,title);if(sub)fillLayoutSlot(s,subSlot,sub);s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});sheets.push({title,seconds,cues,sources});return s;}
function foot(s,t){txt(s,t,64,665,1085,30,10,C.muted);}
function line(s,x,y,w,color=C.blue){rect(s,x,y,w,2,color);}
function point(s,n,title,body,x,y,w=340){txt(s,n,x,y,w,50,30,C.gold);txt(s,title,x,y+65,w,65,22,C.ink,true,'Panel heading');txt(s,body,x,y+142,w,195,19,C.muted);}
async function image(s,file,x,y,w,h,fit='contain'){const b=await fs.readFile(file);s.images.add({blob:b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),contentType:file.endsWith('.webp')?'image/webp':'image/png',alt:path.basename(file),fit,position:{left:x,top:y,width:w,height:h}});}
function table(s,values,widths,x=64,y=210,h=370,size=17){const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:widths.reduce((a,b)=>a+b),height:h,columnWidths:widths,values});t.borders.assign({fill:C.paper,width:2});for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){const cell=t.getCell(r,c);cell.fill=r===0?C.ink:r%2?C.white:C.pale;cell.text.style={...style(size,r===0?C.white:C.ink,r===0),insets:{left:12,right:12,top:10,bottom:8},verticalAlignment:'middle'};}return t;}
function node(s,title,body,x,y,w=230,h=100){rect(s,x,y,w,h,C.white,C.pale);txt(s,title,x+14,y+12,w-28,30,19,C.ink,true);txt(s,body,x+14,y+47,w-28,h-48,16,C.muted);}
function arrow(s,x,y,w){rect(s,x,y,w,2,C.blue);s.shapes.add({geometry:'chevron',position:{left:x+w-8,top:y-6,width:12,height:14},fill:C.blue,line:{fill:'none',width:0}});}
// Cover: product artwork is an explicitly illustrative observatory, the place where evidence is inspected.
{
const s=P.slides.add();s.background.fill=C.ink;await image(s,root+'/src/api/api/static/art/observatory.webp',590,0,690,720,'cover');
txt(s,'HONEST ALPHA',64,66,490,40,17,C.pale,true);
txt(s,'What makes a\nfinding worth\ntrusting?',64,205,515,260,44,C.white,true,'Title');
txt(s,'A research agent with a record\nyou can inspect',66,510,490,84,23,C.white);
txt(s,'AC215   Milestone 4',66,655,480,30,13,C.pale);
const cues=['0:00–0:30. Imagine a quant analyst bringing a promising predictor to the investment committee. The first question is simple: how many ideas did you try before this one looked good? Today we will show the product we built to make that answer inspectable.'];
s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources:['Original generated product artwork, illustrative observatory; src/api/api/static/art/observatory.webp']});sheets.push({title:'What makes a finding worth trusting?',seconds:30,cues,sources:[]});}
{
const s=slide('The winning result hides the search', 'A quantitative researcher needs to judge the finding in the context of every attempt',55,[
'0:30–1:25. A researcher tries profitability, changes a date window, then tries a different sort. A result finally clears the usual threshold. Without the search history, the reviewer sees only the winner.',
'This is a deliberately simple illustration: twenty independent null tests, each with a 5% false-positive probability, give about a 64% chance of at least one false positive. Real financial tests are correlated, so this is a teaching example, not our measured error rate.',
'The product value is a defensible research record: what was proposed, what was tested, what was rejected, and what happened on reserved months.'],['Illustration: 1 − 0.95^20 = 0.6415; independence assumed',src('docs/ms4/evaluation.md')]);
for(let i=0;i<20;i++)rect(s,68+(i%10)*55,235+Math.floor(i/10)*65,36,36,i===16?C.gold:C.pale);
txt(s,'20 attempts',68,411,520,70,34,C.ink,true);txt(s,'One reported winner',68,490,520,50,25,C.muted);
txt(s,'64%',765,235,400,130,80,C.blue,true);txt(s,'chance of at least one false positive\nin this simplified example',765,388,420,100,23,C.ink);
foot(s,'Illustration only: 20 independent null tests at a 5% threshold. Actual benchmark results appear later.');}
{
const s=slide('The product makes the evidence inspectable','Candidate, evidence and decision stay together',50,[
'1:25–2:15. The user uploads a monthly firm panel with candidate predictors and next-month returns. They can add definitions and hypotheses. Preparation shows a chronological research and holdout split.',
'The redesigned report puts the candidate on the left, its statistical evidence in the center, and the decision beside it. This lets a reviewer ask why this candidate survived without reading an entire model transcript.',
'The library preserves prior investigations. Loading, failure, empty and inconclusive states are explicit. The output supports further research; an association is not a causal claim or a trading recommendation.'],[src('src/api/api/static/workspace.js'),src('docs/ms4/design.md')]);
await image(s,root+'/docs/ms4/evidence-story/report.png',64,188,1152,430,'cover');foot(s,'Actual application screenshot, captured during the HTTPS acceptance run. Model replies are fixed in the public demo.');}
{
const s=slide('Watch one investigation become an audit trail','Live HTTPS walkthrough, followed by the automated test that repeats it',120,[
'2:15–4:15. Open the public HTTPS link. Enter the operator code privately before screen sharing. Start with a fresh synthetic sample. Show preparation and the date split, launch, then trace one retained candidate to its statistic, family count and stage decision.',
'Explain immediately: this deployed demonstration uses fixed model replies with real preparation, statistics, PostgreSQL and Kubernetes. It demonstrates integration, not model quality.',
'Freeze the finding and evaluate reserved months. Show the separate receipt and closed family. If the run takes over 20 seconds, open saved run r-898be5602aff. Never reopen an already consumed sample as a fresh experiment.',
'At 3:45 switch to GitHub Actions and the workflow.spec.cjs acceptance test. Point to ledger/export equality and frozen-claim preservation. The same interaction is automated. At 4:15 advance even if a browser step was skipped.'],[url+'/#new',url+'/#run/r-898be5602aff',src('tests/e2e/workflow.spec.cjs'),repo+'/actions/runs/48311286404']);
point(s,'01','Prepare and launch','Inspect the split.\nStart a counted investigation.',64,225);
point(s,'02','Inspect and freeze','Trace a candidate to its tests.\nOpen reserved months once.',466,225);
point(s,'03','Repeat in CI','Playwright checks the export,\nreceipt and family closure.',868,225);
foot(s,'Fallback: saved run r-898be5602aff. Two HTTPS workflow checks passed on December 9; CI also exercises restart behavior.');}
{
const s=slide('The model proposes and our services enforce','Our contribution is the custom research harness and its independent evidence record',65,[
'4:15–5:20. The model chooses hypotheses and test designs, reviews evidence, and chooses bounded follow-up checks. Code fixes the stage order and limits, validates schemas, computes the statistic outside the model, and decides eligibility for a final claim.',
'Why agentic? Candidate ideas and follow-up choices depend on context and previous evidence. A known fixed test list can be scripted. We use model judgment where the search is open-ended, while keeping accounting and statistical execution deterministic.',
'We use vendor models through an API. We have not fine-tuned them. OpenHands is a reference harness in earlier comparisons, not our deployed orchestrator. MCP is the protocol to our test tools, not a model.'],[src('src/harness/harness/pipeline.py'),src('docs/ms4/design.md')]);
node(s,'Propose','Hypotheses and reasons',64,225,250);arrow(s,316,275,42);node(s,'Specify','Freeze the test design',362,225,250);arrow(s,614,275,42);node(s,'Measure','MCP statistical service',660,225,250);arrow(s,912,275,42);node(s,'Challenge','Audit and robustness',958,225,258);
rect(s,64,390,1152,190,C.ink);txt(s,'Code owns the boundary',88,414,500,40,24,C.white,true);txt(s,'Counted looks and rising hurdle\nBounded conditional checks\nFinal claim from verified receipts',88,467,550,100,21,C.white);txt(s,'Model owns the choices',730,414,440,40,24,C.white,true);txt(s,'Which idea deserves a test?\nWhich follow-up is worth buying?',730,467,440,100,21,C.white);
foot(s,'Dependencies: model API, LiteLLM, MCP SDK, FastAPI, PostgreSQL. Custom contribution: constrained decisions, accounting and evidence.');}
{
const s=slide('A result must cross a durable boundary','One request, from upload to a frozen validation receipt',65,[
'5:20–6:25. Upload validation creates research and reserved data, plus metadata for the worker. The API publishes a metadata-only job and returns 202 with a run ID. The browser polls it.',
'The worker discovers the MCP tools and submits an explicit test. The test service records a new look before returning the statistic. An identical canonical test reuses the stored result. A repeated launch request returns the original run ID.',
'The worker has no raw-data mount or PostgreSQL credentials. The API owns the one-shot holdout reservation. Once reserved data is opened, the whole exact return-panel/team family closes. Failed evaluation consumes access rather than allowing repeated peeking.',
'The prepared volume holds both splits; research-month restrictions are enforced by the service. This is a trusted service boundary, not a claim of a physically isolated data vault.'],[src('docs/ms4/design.md'),src('docs/holdout.md')]);
const labels=['Browser','FastAPI','Worker','Test service','PostgreSQL'];labels.forEach((v,i)=>{txt(s,v,64+i*232,201,205,32,19,C.ink,true);rect(s,145+i*232,248,2,342,C.pale)});
const rows=[[0,1,275,'Upload and prepare'],[1,2,335,'Publish queued job'],[2,3,395,'MCP run_test'],[3,4,455,'Commit counted look'],[0,1,530,'Reserve holdout']];
for(const [a,b,y,t]of rows){arrow(s,147+a*232,y,(b-a)*232-8);txt(s,t,155+a*232,y-29,Math.max(220,(b-a)*232),26,15,C.blue)}
foot(s,'Data flow: CSV → chronological split → controlled tests → saved stages and claim → browser evidence → separate holdout receipt.');}
{
const s=slide('The shared research record runs on GCP','HTTPS access today, with Kubernetes workloads and persistent evidence',75,[
'6:25–7:40. Follow the request from left to right. Cloud Run terminates HTTPS and proxies through Direct VPC egress to an internal GKE load balancer. The API serves the UI and publishes the queue item. One worker runs the harness and calls the test service over MCP. PostgreSQL holds the ledger.',
'The prepared data, run artifacts and database have persistent volumes. Pod replacement preserves evidence. Network boundaries prevent the worker from directly reaching the database.',
'Why cloud? The team shares one service and one record that persists beyond a laptop process. Kubernetes gives us service discovery, probes, replacement and controlled rollouts.',
'Be precise: all four workloads currently run on one node. We verified one-to-two-to-one API replicas and consistent receipts, on that node. Multi-node storage and scheduling remain open. The public deployment uses fixed model replies; the external model endpoint is used only in live mode.'],[src('deploy/https-gateway/README.md'),src('deploy/kubernetes/README.md'),'GKE read-only inspection, 2026-12-09: one Ready node, four healthy workload pods']);
node(s,'Browser','Upload and inspect',64,235,210);arrow(s,276,285,40);node(s,'Cloud Run','HTTPS gateway',320,235,230);arrow(s,552,285,40);
rect(s,596,195,620,412,C.pale);txt(s,'GKE  /  one node today',616,208,560,32,21,C.ink,true);
node(s,'API + UI','Internal load balancer',616,264,255);node(s,'Worker','One queue consumer',925,264,270);arrow(s,873,312,44);
node(s,'PostgreSQL','Append-only test ledger',616,425,255);node(s,'Test service','MCP / counted statistics',925,425,270);rect(s,873,474,44,2,C.blue);s.shapes.add({geometry:'chevron',position:{left:871,top:468,width:12,height:14,rotation:180},fill:C.blue,line:{fill:'none',width:0}});
rect(s,1056,365,2,56,C.blue);rect(s,742,365,2,56,C.blue);txt(s,'Queue',874,341,60,25,11,C.blue);txt(s,'Ledger / holdout',616,385,120,28,11,C.blue);txt(s,'Prepared data, run artifacts and database persist on PVCs',618,560,575,42,16,C.ink);
txt(s,'Direct VPC egress\nPrivate GKE endpoint',320,367,250,80,19,C.muted);
foot(s,'GKE: us-central1-a. Replica consistency is verified; multi-node resilience and automatic cloud release are not yet demonstrated.');}
{
const s=slide('We test the promises users depend on','Software correctness and research quality have separate evidence',60,[
'7:40–8:40. Unit tests check schemas, statistics and failure states. PostgreSQL integration tests check durable shared counts, permissions and concurrent holdout reservations. Browser system tests drive upload through holdout under Compose and Kubernetes.',
'The latest targeted rerun passed all 44 receipt-integrity tests. They inject bad receipts after a test commits: the run must stop without a claim, without replaying the test, and without erasing the committed count.',
'GitHub Actions builds and runs fatal-error lint plus tests on push and pull request. The submitted baseline recorded 86.22% aggregate backend coverage against the course minimum of 50%; our configured gate is 70%. That is a historical exact-run measure, not a freshly recomputed total.',
'The release job is written for main and requires cloud configuration. A milestone4 push runs validation; it does not automatically redeploy the live GKE app.'],[src('.github/workflows/ms4.yml'),src('src/harness/tests/test_receipt_integrity.py'),repo+'/actions/runs/47234956821',rubric]);
table(s,[['User promise','Automated evidence'],['A retry does not create another investigation','Request-ID and canonical-repeat checks'],['A model cannot publish an invented receipt','44 receipt-integrity tests passed today'],['Reserved months cannot be reopened','Concurrent reservation and bypass checks'],['Evidence survives a process restart','Browser + API/worker restart acceptance test']],[470,682],64,211,370,18);
foot(s,'Historical submitted coverage: 86.22%. CI gate: 70% per deployed package and aggregate. MS4 minimum: 50% backend coverage.');}
{
const s=slide('A benchmark needs known answers','Tiers describe failure modes. A sweep varies harness settings',55,[
'8:40–9:35. On user uploads we do not know the truth. For evaluation, the generator creates cases with known planted effects and keeps the answer key away from discovery. That lets us measure false claims and missed real predictors separately.',
'The established suite has tiers zero through six: no signal, three signal strengths, one real signal beside a correlated copy, and two genuine correlated signals at two strengths. The final two tiers are exploratory and have a documented sanity-label collision.',
'The seven-factor sweep is different: it varies direction rule, conditional check, audit wording, hypothesis budget, reasoning effort, audit visibility and whether a reason is required. Seven stages, seven settings and seven tiers should not be conflated.'],[src('specs/suite_v3_dev.yaml'),src('specs/suite_v3_twin.yaml'),src('docs/ms3-experiment-log.md')]);
table(s,[['Existing tier','Question it asks'],['0  No planted signal','Can the procedure refrain from a false discovery?'],['1–3  Strong to weaker signal','How much detection do the controls cost?'],['4  Signal plus a correlated copy','Does the procedure confuse a copy with a contributor?'],['5–6  Two real correlated signals','Does the conditional check discard a genuine contributor?']],[450,702],64,211,360,18);
foot(s,'Tiers 5–6 remain exploratory. Scorer truth is separate from discovery; user-data holdout has no planted-truth answer key.');}
function chart(s,title,values,x,max){txt(s,title,x,211,530,65,21,C.ink,true,'Panel heading');const c=s.charts.add('bar',{position:{left:x,top:285,width:530,height:275},categories:['Check off','Check on'],series:[{name:title,values,fill:C.blue}],barOptions:{direction:'column',grouping:'clustered',gapWidth:110},hasLegend:false,dataLabels:{showValue:true,position:'outEnd',textStyle:{fontSize:'19pt'}},xAxis:{textStyle:{fontSize:'16pt'}},yAxis:{minimumScale:0,maximumScale:max,textStyle:{fontSize:'12pt'},majorGridlines:{fill:C.pale,width:1}},chartFill:C.paper,plotAreaFill:C.paper});applyPresentationChartFont(c,{fontFamily:font});}
{
const s=slide('Fewer false claims came with missed signals','Controlled ablation: same model, cases and audit wording; conditional check off versus on',65,[
'9:35–10:40. This is a newer live-model experiment using GPT-4.1-mini through OpenRouter, not the fixed-response public demo. We compare two evidence-audit arms that differ in whether the conditional check runs.',
'Across the same 24 cases, cases with a false claim fell from eight to three. Genuine planted predictors retained fell from 32 to 26 of 32. Both arms produced 24 valid claims. These are two different denominators: cases on the left, individual predictors on the right.',
'The sample has only four shared seed blocks and six scenario cells. Treat this as descriptive evidence on these cases, not independent replication or a universal performance estimate. The current shipped-audit arm separately had one schema failure among 24 attempts; it is not hidden in this cleaner ablation.'],[src('docs/ms4/evidence-story/experiment-records.json'),src('docs/ms4/evidence-story/experiment-summary.json'),'Original experiment commit e0acc462b1fc6e70a63922bdf58c60abe3eb31da, 2026-12-02 UTC']);
chart(s,'Cases with a false claim / 24',[8,3],64,24);chart(s,'Genuine predictors retained / 32',[32,26],684,32);
foot(s,'GPT-4.1-mini, 24 cases per arm, 4 shared seed blocks. Descriptive comparison. Both displayed arms: 24/24 valid.');}
{
const s=slide('The failures tell us what to test next','Fresh breakdown of the saved experiment, with no new model calls',55,[
'10:40–11:35. Looking only at the aggregate would miss the important failure modes. In the check-on arm, three of eight copy cases still produced a false claim. Those copies can also replicate marginally on later data, so a holdout pass does not establish unique attribution.',
'For genuinely overlapping predictors, the procedure retained 12 of 16. It lost four real contributors. For regime change, it retained all eight research-period predictors, but none passed the later-data check.',
'That later check was descriptive marginal replication, not the production holdout scorer. These results justify better attribution and shift tests. They do not justify claiming guaranteed error control or guaranteed investment performance.'],[src('docs/ms4/evidence-story/analyze_results.py'),src('docs/ms4/evidence-story/experiment-summary.json'),src('docs/ms4/evaluation.md')]);
point(s,'3 / 8','Copies still survive','Copy cases with a false claim\nafter conditional checking',64,220);
point(s,'12 / 16','Real overlap gets lost','Genuine overlapping predictors\nretained in research',466,220);
point(s,'0 / 8','Regimes can change','Research-period predictors passing\nthe later descriptive check',868,220);
foot(s,'Evidence-audit + conditional arm. Copy: 8 cases. Overlap: 8 cases. Regime change: 4 cases. Each measure has its own denominator.');}
{
const s=slide('The next sweep should target those failures','Proposed extension, not a completed experiment or a confirmed course requirement',60,[
'11:35–12:35. The repository already has seven tiers numbered zero through six. I interpret the suggestion about tiers seven and eight as two additional stress tests, which would make nine tiers total. If the intent was eight total, launch tier seven first.',
'Proposed tier seven takes the observed regime-change mechanism into a versioned suite. Proposed tier eight expands the search opportunity with many correlated null candidates and repeat-run pressure. The latter challenges both search discipline and the family accounting boundary.',
'Use existing correlated-pair tiers to tune attribution. Vary hypothesis budget and conditional policy first, then audit wording. Compare with a free agent given the same rules in prose. The old larger confirmation showed that a disciplined baseline can beat our frozen design on padding cases.',
'Freeze data, scoring and promotion criteria before the next run. Keep development and confirmation seeds separate, preserve invalid attempts and repeats, and report false claims, detection, validity and resource cost. Repair the existing twin-tier sanity-label collision before treating it as confirmation evidence.'],[src('specs/suite_v3_twin.yaml'),src('docs/ms3-confirmation-plan.md'),src('evidence/ms3/confirm/analysis.md'),src('docs/ms4/evidence-story/Next-Sweep.md')]);
node(s,'Tier 7: Regime change','Does a research winner persist after the relationship changes?',64,220,550,130);node(s,'Tier 8: Larger search family','Does control hold as candidate count and repeated search increase?',666,220,550,130);
line(s,64,397,1152);txt(s,'Tune on development',64,431,350,45,23,C.ink,true);txt(s,'Freeze the design',466,431,350,45,23,C.ink,true);txt(s,'Confirm on fresh seeds',868,431,350,45,23,C.ink,true);
txt(s,'Hypothesis budget\nConditional policy\nAudit wording',64,497,350,104,20,C.muted);txt(s,'Model and prompt hashes\nScoring and failure rules\nExplicit cost ceiling',466,497,350,104,20,C.muted);txt(s,'Strong instructed baseline\nFalse claims + detection\nInvalid runs + resource use',868,497,350,104,20,C.muted);
foot(s,'Existing sweep: 32 configurations × 60 development cases, 1,919/1,920 valid. Seven settings are distinct from seven current tiers.');}
{
const s=slide('MS4 turns the method into a working product','The remaining work is specific and testable',50,[
'12:35–13:25. We now have an upload-to-evidence product, a custom MCP harness, a durable ledger and one-shot validation, automated tests, and shared HTTPS access to GKE. The architecture connects every one of those choices to the user’s need to inspect a result.',
'The written MS4 criteria emphasize local integration, design documentation, CI and testing. We have also deployed on GKE. Patrick’s requested multi-node demonstration and a verified automatic cloud release remain explicit gaps, not accomplishments we should imply.',
'The next research step is a frozen enhanced sweep targeting copies, genuine overlap and changing regimes. The next infrastructure step is storage and scheduling across nodes, followed by the same acceptance checks.',
'Close: the question we started with was what makes a finding worth trusting. Our contribution is that the person judging the finding can see how it was earned. Then invite questions.'],[rubric,tf,src('docs/ms4/evidence-story/Coverage-and-QA.md')]);
point(s,'Built','Inspect the investigation','Connected UI and API\nExternally counted MCP tests\nPersistent ledger and holdout',64,219);
point(s,'Verified','Check the behavior','Automated CI and browser flow\n44 receipt-integrity tests today\nShared HTTPS access on GKE',466,219);
point(s,'Next','Resolve the open gaps','Multi-node storage and placement\nVerified automatic cloud release\nFresh confirmation of tuned controls',868,219);
foot(s,'13:25 planned speaking time, including the two-minute walkthrough. Remaining time absorbs transitions before Q&A.');}
// Appendices are for individual questions, outside the timed narrative.
{
const s=slide('Appendix: the interface evolved around the decision','Earlier wireframe and current product',0,['Use this slide for the MS4 wireframe requirement. The upload/preparation/investigation/review flow persists. The new design prioritizes candidate-level evidence, visible dispositions and separate validation instead of making the reader scan run statistics.'],[src('docs/images/wireframe-screens-1-2.png'),src('docs/ms4/ui-redesign.md')]);
await image(s,root+'/docs/images/wireframe-screens-1-2.png',64,215,530,350);await image(s,root+'/docs/ms4/evidence-story/report.png',665,215,550,350);txt(s,'MS1 / MS2 wireframe',64,590,530,35,20,C.muted);txt(s,'Implemented evidence workspace',665,590,550,35,20,C.muted);}
{
const s=slide('Appendix: API contracts and code ownership','One origin for the frontend and API, explicit boundaries behind it',0,['Point to /docs for the full OpenAPI specification. The frontend is static HTML/CSS/JS packaged in the FastAPI image. The API owns validation and queue publication; the worker owns research orchestration; the test service owns computation and counting; the scorer owns planted-truth evaluation.','Local startup: make ms4-up. Browser http://127.0.0.1:18770 and API docs /docs. Docker Compose is the runtime prerequisite; deterministic mode requires no provider credentials.'],[src('docs/ms4/design.md'),src('docs/ms4/README.md')]);
table(s,[['Contract','Success and key behavior'],['POST /datasets  multipart CSV','201 prepared dataset or 200 existing; 422 invalid input'],['POST /runs  dataset_hash + request_id','202 run ID; repeat request resolves to the same run'],['GET /runs/{id}, /tests, /stages','Saved evidence; failed and incomplete work stays explicit'],['POST /runs/{id}/holdout','Frozen receipt; 409 for ineligible or closed families'],['GET /runs/{id}/export','Research claim and separate holdout_validation']],[540,612],64,196,300,16);
txt(s,'src/api  frontend + HTTP       src/harness  orchestration\nsrc/test_interface  MCP + ledger       src/generator / scorer  evaluation',64,539,1145,76,20,C.muted);}
{
const s=slide('Appendix: the strongest baseline deserves airtime','Earlier registered confirmation, distinct from the newer 24-case experiment',0,['This prevents a selective success story. On 40 padding cases with the recorded Opus model, the frozen design made 7 false claims, the free agent 11, and the disciplined free agent 1. The preregistered primary comparison against the free agent was not confirmed: exact McNemar p=.125.','The disciplined-baseline comparison is secondary and unadjusted. Model labels are the identifiers in the archived experiment records. Do not blend this study with the newer GPT-4.1-mini six-cell experiment or treat them as one pooled estimate.','This is why the next sweep includes an instructed baseline and why our product claim emphasizes externally enforced accounting and inspectable evidence, rather than unconditional model-quality superiority.'],[src('evidence/ms3/confirm/analysis.md'),src('docs/ms3-confirmation-plan.md')]);
table(s,[['Procedure','Padding cases with false claims'],['Free agent','11 / 40'],['Free agent given the rules in prose','1 / 40'],['Frozen custom harness','7 / 40']],[660,492],64,217,310,20);txt(s,'Primary superiority claim: not confirmed (p = 0.125)',64,563,1152,50,25,C.red,true);foot(s,'Archived model identifier: anthropic/claude-opus-5-5. Paired case analysis; secondary comparisons are unadjusted.');}
{
const s=slide('Appendix: claims we can and cannot make','Boundaries that matter when Patrick asks for precision',0,['The ledger enforces accounting for service-visible tests within the exact return-panel/team family. It does not establish a theorem of validity for arbitrary adaptive searches or external data access.','Holdout is a frozen marginal replication check. A correlated copy may pass. A failed conditional check is not proof of zero effect, and the elimination procedure can retain a final survivor on its marginal association.','One GKE node is current fact. Multiple pods on that node do not establish multi-node resilience. CI validation has successful runs; deploy-on-main is configured code and needs a verified cloud release before we call it operational.','The public deployment is demo mode. Keys are private and absent from slides. Fixed model replies are integration evidence, not live-model performance.'],[src('docs/ms4/evaluation.md'),src('docs/holdout.md'),src('.github/workflows/ms4.yml')]);
table(s,[['Evidence we have','Limit to state'],['Counted tests and canonical repeats','External or overlapping-panel research may escape this family'],['Frozen one-shot holdout receipt','Marginal persistence does not prove attribution or causality'],['Healthy GKE + API replica consistency','One node, one worker, no demonstrated node failover'],['Working public HTTPS workflow','Demo model replies; operator code required for mutations'],['Automated build / lint / test pipeline','Cloud deployment from main still needs verified execution']],[550,602],64,202,365,17);}
await fs.mkdir(out,{recursive:true});
await (await PresentationFile.exportPptx(P)).save(path.join(out,'candidate.pptx'));
await fs.writeFile(path.join(work,'slides.json'),JSON.stringify(sheets,null,2));
for(let i=0;i<P.slides.items.length;i++){const b=await P.export({slide:P.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(out,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await b.arrayBuffer()));}
console.log(JSON.stringify({slides:sheets.length,seconds:sheets.reduce((a,s)=>a+s.seconds,0),output:out}));

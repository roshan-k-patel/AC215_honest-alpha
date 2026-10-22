"""Five-slide academic explanation of the user task, system, evidence and next work."""


def build_talk(slide, heading, source, image, node, arrows, tiers):
    deck = []
    deck.append(slide('The research task, problem and proposed product', '''
<h1 data-edit>Honest Alpha</h1>
<p class="explanation-subtitle" data-edit>Investigating stock data with an AI coding agent</p>
<p class="explanation-meta" data-edit>Saul Richardson, Roshan Patel, Brandon Li · Advanced Practical Data Science</p>
<dl class="project-framing"><div><dt data-edit>Research task</dt><dd data-edit>A researcher uploads stock characteristics and returns, with optional hypotheses, to investigate what predicts future returns.</dd></div><div><dt data-edit>Problem</dt><dd data-edit>A coding agent writes and runs analysis code. Trying many tests and reporting only the strongest can make chance patterns look like discoveries.</dd></div><div><dt data-edit>Proposed product</dt><dd data-edit>Our workflow records the investigation, checks findings on reserved data, and returns concise results with supporting evidence.</dd></div></dl>
<p class="framing-question" data-edit>Research question: can this process reduce false discoveries while retaining useful ones?</p>
''',
'''TIME: 0:00–2:00. Spend about two minutes here. Speak the three ideas separately: task, problem, proposed product. Leave a short pause between them.

SAY — THE TASK:
“Our user is a researcher investigating stock data. Each row describes one stock in one month, with characteristics such as earnings yield and the following month's stock return. They want to know which characteristics might predict returns. They can bring hypotheses or ask the agent to investigate.”

PAUSE for five seconds. Let the audience understand the input and the question.

SAY — THE PROBLEM:
“A coding agent is a language model that writes and executes analysis code. It can try many ideas quickly. If we only see its strongest result, and lose the unsuccessful attempts, a chance pattern can look like a discovery.”

PAUSE. Do not move straight into the architecture.

SAY — THE PRODUCT:
“We are building a workflow that keeps the research record, checks findings on reserved data, and returns findings with their evidence. The question is whether controlling the investigation can reduce false discoveries while preserving useful signals. Today we have the baseline, evaluation tools, initial interface and searchable history. The full controlled workflow is the next integration.”

BEFORE ADVANCING: The audience should know what the researcher supplies and what they expect back.
TRANSITION: “Here is the infrastructure we have implemented for this milestone.”
Q&A ONLY: The benchmark evaluates the product; it is not the researcher-facing product itself. Do not claim the harness has already improved results.''',
source('README.md','Product and current scope'),cls='purpose-slide'))

    workflow='''<table class="workflow-table"><caption data-edit>Proposed product workflow. The coordinator around the agent is the harness.</caption><thead><tr><th scope="col">Stage</th><th scope="col">What happens</th><th scope="col">Why it matters</th></tr></thead><tbody>
<tr><th scope="row">1. Prepare the data</th><td data-edit>Validate the file and reserve later months.</td><td data-edit>Keep final validation data out of the investigation.</td></tr>
<tr><th scope="row">2. Specify a test</th><td data-edit>Record the hypothesis, direction and test method.</td><td data-edit>Specify the test before seeing its result.</td></tr>
<tr><th scope="row">3. Execute and count tests</th><td data-edit>Compute and log tests, including failed attempts.</td><td data-edit>Keep the investigation visible across research runs.</td></tr>
<tr><th scope="row">4. Audit and freeze claims</th><td data-edit>Review records, run budgeted checks and freeze final claims.</td><td data-edit>Fix what will be tested before opening reserved data.</td></tr>
<tr><th scope="row">5. Validate and report</th><td data-edit>Check frozen claims on reserved data and produce an evidence memo.</td><td data-edit>Report findings with their executed tests and research record.</td></tr>
</tbody></table>'''
    workflow_notes='''Q&A ONLY: This is the proposed product workflow, beyond the current milestone implementation. Explain the relevant stage when asked.

SAY — ORIENT THE AUDIENCE:
“The harness is the coordinator around the model. It decides what the agent can access, which steps happen next, and what must be recorded. Here is how one investigation would work.”

“First, prepare the data. The agent investigates earlier months. Later months are held aside for an independent check; that reserved portion is the holdout.”
PAUSE so the training/holdout distinction lands.

“Second, specify a test. For example: test whether higher earnings yield predicts higher returns, using a declared comparison. Record that specification before revealing the result.”

“Third, execute and count. Ordinary code computes the result and records the attempt. Failed attempts stay in the history, and tests on the same dataset share a count across runs.”
PAUSE. Explain that the count is a record of research attempts, not a count of model messages.

“Fourth, audit and freeze the final claims. Check whether each claim matches its specified test and actual output, then fix the final claim packet before opening reserved data. Retrieve relevant prior attempts when needed. Each step receives the evidence it needs and the data it is allowed to see.”

“Finally, validate and report. Check surviving claims on the reserved months and return a concise finding with the supporting tests and research record.”

PAUSE for five seconds. Let the audience finish reading the workflow.

SAY — CURRENT STATUS:
“Several components work today, but the coordinator that enforces this whole process is still being integrated. The baseline agent currently runs freely; the counted-test service works separately.”

BEFORE ADVANCING: The audience should understand why the software controls access, order and history.
TRANSITION: “Now I will show the pieces that actually work at this milestone.”
Q&A ONLY: Four role prompts do not enforce isolation. The data mounts, tool access and database permissions must enforce the protocol. Counting alone does not establish validity for arbitrary adaptive research.'''

    deck.append(slide('Milestone 2 infrastructure', heading('How the implemented system runs', 'Docker Compose coordinates five application containers and Postgres, with a separate environment for each component.')+'''
<table class="infrastructure-table"><caption data-edit>Data preparation → agent investigation → independent scoring, supported by the app and research log.</caption><thead><tr><th scope="col">Container</th><th scope="col">What it does</th></tr></thead><tbody>
<tr><th scope="row">Generator</th><td data-edit>Builds benchmark data with separate training, holdout and hidden answers.</td></tr>
<tr><th scope="row">Baseline agent</th><td data-edit>Investigates training data by writing and executing Python.</td></tr>
<tr><th scope="row">Scorer</th><td data-edit>Checks claims against hidden answers and replays tests on holdout.</td></tr>
<tr><th scope="row">API</th><td data-edit>Serves the UI, prepares uploads and retrieves research records.</td></tr>
<tr><th scope="row">Test interface</th><td data-edit>Computes supported tests and records attempts in the research log.</td></tr>
<tr><th scope="row">Postgres + pgvector</th><td data-edit>Stores structured logs and transcript embeddings for retrieval.</td></tr>
</tbody></table>
<div class="infrastructure-foundations"><section><h3 data-edit>From input to verdict</h3><p data-edit><code>make run</code> checks the dataset, starts services, runs the agent and scores its claims.</p></section><section><h3 data-edit>Evidence behind each finding</h3><p data-edit>Each run records its data version (DVC), model and code version, executed analysis and scoring result.</p></section></div>
''',
'''TIME: 2:00–4:30. Spend about two and a half minutes here. Walk through the investigation and explain how the implemented components support it.

SAY — WHAT RUNS:
“The implemented research path has three stages: prepare a dataset, let the coding agent investigate it, then check the claims independently. These stages and the supporting services run in separate Docker containers.”

PAUSE so the three-stage research path lands.

“The generator builds benchmark datasets with known answers. It separates earlier training months from later holdout months. The coding agent investigates the training data and saves its code, claims and transcript. The scorer runs afterward, checks the hidden answer and tests the claim on the reserved months.”

PAUSE before describing the application services.

“The API connects the upload interface to data preparation and research history. The test interface computes supported statistics and records attempts. Postgres retains the research record; pgvector indexes transcript embeddings so we can retrieve supporting passages.”

SAY — HOW A RESULT CAN BE INSPECTED:
“The make run command carries a benchmark case through the agent and scoring pipeline. Separate environments let us run those stages consistently. The run record connects the result to its data, model, code and executed analysis. That gives us the evidence to inspect when a finding looks convincing or fails validation.”

PAUSE for five seconds.

SAY — CURRENT BOUNDARY:
“The baseline and scorer work as a pipeline. The counted-test service is separate, and connecting the upload button to the full controlled workflow remains the next integration.”

BEFORE ADVANCING: The audience should understand the containers, how they interact, how to reproduce a run and where the current integration ends.
TRANSITION: “Now I will show the working UI, a real agent investigation and a retrieval example.”
Q&A ONLY: Each application component has its own Dockerfile, pyproject.toml and uv.lock under src/. Docker defines the execution environment; uv locks its Python dependencies. Do not imply all six containers run continuously: three are application jobs, while API, test interface and Postgres are persistent services. make run checks or pulls the suite; generating a new suite is a separate job. evidence/make-run.log preserves genuine fresh-clone execution. A fresh canonical run on this laptop needs authenticated DVC access. The baseline does not call the counted-test service yet. Scorer reads holdout and hidden answers after the agent; the agent does not mount those files.''',
source('compose.yaml','Container composition')+' · '+source('Makefile','Execution commands')+' · '+source('docs/data-versions.md','Data versions')+' · '+source('evidence/make-run.log','Execution evidence'),cls='infrastructure-slide'))

    deck.append(slide('What works at Milestone 2', heading('Demonstrating the working components', 'UI/backend interaction, real agent execution and a complete retrieval example.')+'''
<div class="implementation-demo"><figure class="application-figure">'''+image('evidence/runs-page.png','Implemented page with a working dataset upload form. The sample dataset lists five candidate variables, 9900 training rows and 4350 holdout rows. The Run analysis button is disabled.')+'''</figure>
<div class="implementation-detail"><section><h3 data-edit>1. Working UI and backend</h3><p data-edit>The app validates the file, stores it, and separates training from reserved months.</p></section><section><h3 data-edit>2. Real agent execution and scoring</h3><p data-edit>Inspect the executed Python, its structured finding and a separate benchmark verdict.</p></section><section><h3 data-edit>3. Retrieval from query to context</h3><p data-edit>Transcripts are chunked, embedded and indexed in pgvector. A query retrieves passages linked to the original run.</p></section><p class="implementation-boundary" data-edit>Upload and benchmark execution work separately; the UI’s analysis button is not connected yet.</p></div></div>
''',
'''TIME: 4:30–9:30. Reserve five minutes: a brief implementation explanation, one four-minute walkthrough and time for clicks. Follow docs/demo/DEMO_SCRIPT.md. The narrated backup takes 4:08.

SAY — THE RETRIEVAL FLOW:
“For retrieval, we split saved transcripts into passages, embed them and store them in pgvector, a vector database. The query returns those original passages with run references.”

PAUSE. The infrastructure was explained on the previous slide; now show the interactions and their outputs.

SAY BEFORE OPENING THE APP:
“I will show the stock-data upload, a completed real agent investigation, a separate benchmark verdict, and a live search of the research history.”

LIVE SEQUENCE:
1. Explain the synthetic stock data and the three upload files. Submit, then read the returned result aloud: five candidates, 9,900 training rows and 4,350 holdout rows. Define holdout before moving on.
2. Open r-627c724dc1. Explain that the agent was launched from the command line, completed in 56.7 seconds and executed four commands. Show its Python and explain the stock comparisons. Then explain V3, earnings yield, and the positive finding. This upload has no independent holdout verdict.
3. Open the separate saved benchmark case at /evaluation_run.html?id=e-05bdf230aea2#cases. Say the full result: no predictor planted, V10 claimed, fails holdout.
4. At /log.html#q, read the question aloud, click Search, and explain the returned passage and its run/event reference. The checked query returns r-627c724dc1 event 14.

PAUSE at each returned result. Name what happened and what it means before changing screens. The full spoken wording is in DEMO_SCRIPT.md.

PRESENT ONE WALKTHROUGH: Use the live sequence; switch to the matching video chapter if a step stalls. If playing the recording, let its narration speak, then resume the talk. Do not repeat the walkthrough afterward.

BEFORE ADVANCING: The audience should understand which interactions were live, which executions were completed beforehand, and what each output tells us. The UI analysis button remains disabled.
TRANSITION: “That showed the working components. Now we will look at the baseline across forty benchmark datasets.”
Q&A ONLY: The local benchmark view contains one saved case, not the forty-case pilot. A fresh canonical run needs DVC access. The baseline does not yet call the counted-test interface. The baseline sees training data; the scorer reads reserved months and hidden answers after the run. Reproducibility uses five application containers and Postgres, Dockerfiles with uv locks, DVC versions and saved artifacts. The make run command launches OpenHands and invokes the scorer. Search uses transcript chunks, embeddings and pgvector; exact retrieval settings are in the notes for Q&A B.''',
source('Makefile','One-command baseline')+' · '+source('evidence/make-run.log','Execution evidence')+' · '+source('evidence/v2/ask-the-log.json','Retrieval example'),cls='implementation-slide'))

    def pct(v):
        return str(round(v * 100)) + '%'

    planted=sum(r.get('planted_signals', 0) for r in tiers.values())
    found=sum(r.get('detections', 0) for r in tiers.values())
    retained=sum(r.get('detections_after_holdout', 0) for r in tiers.values())
    false_before=sum(round(r['mean_false_claims'] * r['n_valid']) for r in tiers.values())
    false_after=sum(round(r['mean_false_claims_after_holdout'] * r['n_valid']) for r in tiers.values())
    result_rows=('<tr><th scope="row">Planted predictors recovered<br><span>Correct variable and sign</span></th><td>'+str(found)+' / '+str(planted)+'</td><td>'+str(retained)+' / '+str(planted)+'</td></tr>'
                 '<tr><th scope="row">Unplanted predictors claimed<br><span>False under the benchmark definition</span></th><td>'+str(false_before)+'</td><td>'+str(false_after)+'</td></tr>')
    deck.append(slide('Baseline pilot: independent validation', heading('Baseline pilot: independent validation', '40 real agent investigations with known answers. The agent sees training data; separate code checks its claims on reserved months.')+'''
<table class="pilot-table"><caption data-edit>40 benchmark cases: 10 without a signal, 30 with one known predictor inserted into simulated returns.</caption><thead><tr><th scope="col">Finding across all 40 cases</th><th scope="col">Agent claims</th><th scope="col">After holdout</th></tr></thead><tbody>'''+result_rows+'''</tbody></table>
<p class="table-note" data-edit>Unplanted-claim counts include extra claims in cases where the correct predictor was also found.</p>
<div class="result-interpretation"><p data-edit>Validation removes '''+str(false_before-false_after)+''' false claims and '''+str(found-retained)+''' true detections. '''+str(false_after)+''' false claims remain.</p></div>
<p class="academic-note evaluation-note" data-edit>These are baseline results. The controlled workflow’s benefit remains to be measured.</p>
''',
'''TIME: 9:30–12:15. Spend about two minutes and forty-five seconds here. Explain the task, orient the audience to two rows, then explain the tradeoff. These are baseline results.

SAY — WHY WE NEED THE BENCHMARK:
“With real uploaded data, we do not know every true predictor. Here we use test datasets with controlled answers. There are forty real coding-agent runs: ten datasets with no planted signal and thirty with one planted predictor. The returns are simulated. Each agent receives ten candidates and investigates which, if any, predict returns.”

PAUSE for five seconds before introducing the table.

SAY — HOW TO READ IT:
“The first row counts planted predictors the agent recovered with the correct sign: twenty-five out of thirty. Twenty survive the holdout check. The second row counts claims on unplanted variables across all forty datasets: six before validation, two afterward. A run can find the correct variable and also claim an extra, unplanted one.”

PAUSE for eight seconds. Let people read both rows and the before/after columns.

SAY — THE TRADEOFF:
“Validation removes four false claims, but also discards five true detections. Two false claims remain. We need to measure both errors and useful discoveries.”

PAUSE before explaining the example.

SAY — WHY THE EXAMPLE MATTERS:
“The saved no-signal example is not simply an agent accepting the first significant result. It tested ten candidates, corrected for multiple testing and ran robustness checks. Its V ten claim survived those checks, then failed on reserved data. That supports independent validation; it does not establish p-hacking.”

SAY — WHAT THIS ESTABLISHES:
“The scorer checks known variable identities and signs, then applies a standard holdout test. This measures a defined prediction task, not every aspect of research quality. The sample is small. The proposed workflow still needs its own comparison.”

BEFORE ADVANCING: The audience should understand the false-claim/recovery tradeoff and the limits of the current result.
TRANSITION: “Our next step is to test whether the controlled workflow improves that tradeoff.”
Q&A ONLY: The two rows use different denominators: 30 planted opportunities versus counts of unplanted claims across all 40 cases. All six false claims occurred in different runs in this pilot. Fifty saved runs include forty neutral cases plus ten pressured repeats; the main table excludes the repeats. On null cases alone the false-claim count is 1/10 to 0/10, which does not imply zero errors across all forty. Exact-identity scoring can reject correlated proxies. The agent's HAC method and grouping differ from canonical replay. Before-holdout detection does not require the recomputed training hurdle to pass. The repo preserves per-run summaries and one complete v2 example, not a local independent reproduction of all forty executions.''',
source('evidence/v2/scorecard.json','Measured baseline')+' · '+source('evidence/v2/outcome.json','Worked null case')+' · '+source('docs/eval-datasheet.md','Evaluation design'),cls='results-slide explanatory-results'))

    deck.append(slide('Where we go next', heading('Where we go next')+'''
<ol class="next-priorities">
<li><h3 data-edit>Connect the full experience</h3><p data-edit>Bring dataset upload, investigation and findings into one workflow.</p></li>
<li><h3 data-edit>Strengthen research reliability</h3><p data-edit>Apply consistent checks and preserve a clear record of the evidence.</p></li>
<li><h3 data-edit>Evaluate and refine</h3><p data-edit>Compare with simpler approaches and improve through representative cases.</p></li>
</ol>
''',
'''TIME: 12:15–13:00. Spend about forty-five seconds here. Close with three broad priorities, leaving a short pause between them.

SAY:
“Next, we want to connect the components into one experience, from uploading a dataset to reviewing its findings.”

PAUSE.

“We will strengthen the research process with consistent checks, protected validation and a clear record of the supporting evidence.”

PAUSE.

“Then we will compare the system with simpler approaches, measuring useful findings, false discoveries and the work required to review the results.”

PAUSE before closing.

“The next stage is to turn these working components into a reliable research workflow and measure its value.”

STOP on this slide. Allow questions; use Index only when a backup is relevant.
Q&A ONLY: Compare fixed statistical code, the existing free agent and the controlled workflow using the same cases and final holdout. Match the model, brief and analysis budgets across the two agent approaches. Measure false claims, useful recovery, cost, runtime, completion failures and review effort. The first integration can use one coding agent with code-enforced stages; additional model roles are design options to test. Mandatory routing and protected product validation remain to be integrated. Separate held-back evaluation seeds protect against tuning to the regression suite. Verify case/run/data identity, known unique candidates and supported executable specifications before treating the scorer as a regression gate. A lower false-claim rate alone would not establish value if useful signals were discarded.''',
source('README.md','Current implementation')+' · '+source('docs/project-context.md','Planned research workflow'),cls='next-slide high-level-next'))

    # Optional Q&A A: exact data and definitions.
    rows=''
    for t in ['0','1','2','3']:
        r=tiers[t]
        ci=r['fpr_after_holdout_ci95' if t=='0' else 'power_after_holdout_ci95']
        interval=str(round(ci[0]*100,1))+'–'+str(round(ci[1]*100,1))+'%'
        label={'0':'No signal','1':'Stronger','2':'Weaker','3':'Weakest'}[t]
        rows+='<tr><th scope="row">'+label+'</th><td>'+pct(r['false_positive_rate'])+'</td><td>'+pct(r['false_positive_rate_after_holdout'])+'</td><td>'+('—' if t=='0' else pct(r['power']))+'</td><td>'+('—' if t=='0' else pct(r['power_after_holdout']))+'</td><td>'+interval+'</td></tr>'
    deck.append(slide('Metrics and confidence intervals', heading('Small samples require wide intervals.', 'Neutral pilot: 10 cases per condition. Exact 95% binomial intervals.') + '<table class="data-table metrics-table"><colgroup><col style="width:18%"><col style="width:16%"><col style="width:16%"><col style="width:14%"><col style="width:14%"><col style="width:22%"></colgroup><thead><tr><th scope="col">Condition</th><th scope="col">False claims<br>before</th><th scope="col">False claims<br>after</th><th scope="col">Power<br>before</th><th scope="col">Power<br>after</th><th scope="col">95% interval<br>after</th></tr></thead><tbody>'+rows+'</tbody></table>'+'''
<div class="backup-explain"><p data-edit>False-claim rate: valid runs containing any unplanted claim, divided by valid runs.</p><p data-edit>Power: planted variables claimed with the correct sign, divided by planted signals.</p><p data-edit>After: only claims passing the canonical directional holdout test remain.</p><p data-edit>Interval: false-claim rate for the no-signal row; power for the other rows.</p></div>''',
'''Only if asked. On tier zero the final column is the false-positive interval; on planted tiers it is the power interval. False claims on planted tiers are extra unplanted claims. Identity scoring credits the known planted variable with the right sign; before holdout it does not require independent statistical validation. All saved pilot runs are schema-valid, a format check. Invalid runs would be excluded from rate denominators and counted separately. Correlated proxies may be called false under this exact-identity definition. The agent's own HAC method differs from the scorer's supported canonical statistic. Compare methods before interpreting any discrepancy. Repeat runs on one dataset are not independent cases; keep canonical pilot rates separate from UI demonstration reruns. The free agent already corrected within a session, and this pilot does not establish a pressure effect or intentional p-hacking.''',
source('evidence/v2/scorecard.json', 'Exact scorecard') + ' · ' + source('src/scorer/scorer/score.py', 'Scoring definition'),appendix=True))

    # Optional Q&A B: application-motivated separation of execution, validation and evidence.
    deck.append(slide('Why the components are separated', heading('Why separate investigation and validation?', 'The agent explores training data; independent code checks the claims and preserves the evidence.') + '''
<table class="design-decisions-table"><thead><tr><th scope="col">Component</th><th scope="col">What it receives</th><th scope="col">Why it is separate</th></tr></thead><tbody>
<tr><th scope="row">Coding agent</th><td>Training data and the research task</td><td>Investigates without using reserved months or hidden answers.</td></tr>
<tr><th scope="row">Scorer</th><td>The final claim, holdout data and benchmark answers</td><td>Checks a result using evidence outside the agent’s investigation.</td></tr>
<tr><th scope="row">Research log</th><td>Executed code, outputs, claims and run references</td><td>Retains evidence that can be inspected after the agent session ends.</td></tr>
<tr><th scope="row">Counted-test service</th><td>Supported test requests and their results</td><td>Keeps attempts visible across runs on the same research data.</td></tr>
</tbody></table>
<p class="design-boundary" data-edit>The counted-test service currently works separately from the baseline. Enforcing its use is part of the planned workflow.</p>''',
'''Only if asked. Reproduce from a declared milestone2 commit, external settings/secrets, authenticated DVC access, and built Docker images. V2 build is a6dd0b367345fa7f. The source snapshot used for the deck is 88250ff; original saved model runs record 36d0672. The fresh-clone one-command proof in evidence/make-run.log uses suite v1, case c-00c9b67fa1, and reports 82.4 seconds, six commands, and about $0.072. Do not mix that ID with the v2 worked example.

Each component has Docker/uv setup and tests; log grants are verified with make db-check. The baseline's separate Docker network does not yet enforce an outbound allowlist. The API prepares user holdout, so do not run an agent in-process with that access. The scorer is trusted and runs after the agent. Full scorecards separate model, effort, harness, brief, data, prompt, schema, and code versions; the UI summary still needs the complete key.

Retrieval uses 1,500-character chunks with 200-character overlap, text-embedding-3-small, and pgvector. The v2 ingestion records fifty runs, 878 events, and 2,310 chunks. It returns source chunks, not generated evidence of statistical truth. The repo contains running-instance screenshots, wireframe, data versioning, sample inputs/outputs, real execution logs, and a retrieval example.''',
source('docs/data-versions.md', 'Versions and mounts') + ' · ' + source('evidence/make-run.log', 'Execution evidence') + ' · ' + source('evidence/v2/ask-the-log.json', 'Retrieval evidence'),appendix=True))

    # Optional Q&A C: product workflow, distinguished from current infrastructure.
    deck.append(slide('Proposed research workflow', heading('Proposed research workflow', 'The harness coordinates investigation, evidence and protected validation.')+workflow,
workflow_notes,
source('docs/project-context.md','Workflow design')+' · '+source('src/test_interface/README.md','Implemented count service'),cls='workflow-slide',appendix=True))
    return deck

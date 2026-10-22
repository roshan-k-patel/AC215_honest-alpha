"""Five-slide academic explanation of the user task, system, evidence and next work."""


def build_talk(slide, heading, source, image, node, arrows, tiers):
    deck = []
    deck.append(slide('The research task, problem and proposed product', '''
<h1 data-edit>Honest Alpha</h1>
<p class="explanation-subtitle" data-edit>Investigating stock data with an AI coding agent</p>
<p class="explanation-meta" data-edit>Saul Richardson, Roshan Patel, Brandon Li · Advanced Practical Data Science</p>
<dl class="project-framing"><div><dt data-edit>Research task</dt><dd data-edit>A researcher uploads monthly stock characteristics and returns, with optional hypotheses. They want to know which characteristics predict future returns.</dd></div><div><dt data-edit>Problem</dt><dd data-edit>An AI model that writes and runs analysis code can try many tests quickly. Reporting only the strongest results can make chance patterns look like discoveries.</dd></div><div><dt data-edit>Proposed product</dt><dd data-edit>An agent investigates the data. A software-controlled workflow records the tests, checks the findings on reserved data, and returns a concise finding with its supporting evidence.</dd></div></dl>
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
TRANSITION: “Let me walk through one investigation, in order.”
Q&A ONLY: The benchmark evaluates the product; it is not the researcher-facing product itself. Do not claim the harness has already improved results.''',
source('README.md','Product and current scope'),cls='purpose-slide'))

    workflow='''<table class="workflow-table"><caption data-edit>Proposed product workflow. The coordinator around the agent is the harness.</caption><thead><tr><th scope="col">Stage</th><th scope="col">What happens</th><th scope="col">Why it matters</th></tr></thead><tbody>
<tr><th scope="row">1. Prepare the data</th><td data-edit>Validate the file and reserve later months.</td><td data-edit>Keep final validation data out of the investigation.</td></tr>
<tr><th scope="row">2. Specify a test</th><td data-edit>Record the hypothesis, direction and test method.</td><td data-edit>Specify the test before seeing its result.</td></tr>
<tr><th scope="row">3. Execute and count tests</th><td data-edit>Compute and log tests, including failed attempts.</td><td data-edit>Keep the investigation visible across research runs.</td></tr>
<tr><th scope="row">4. Audit and freeze claims</th><td data-edit>Review records, run budgeted checks and freeze final claims.</td><td data-edit>Fix what will be tested before opening reserved data.</td></tr>
<tr><th scope="row">5. Validate and report</th><td data-edit>Check survivors on reserved data and produce an evidence memo.</td><td data-edit>Report findings with their executed tests and research record.</td></tr>
</tbody></table>'''
    deck.append(slide('How the proposed research workflow works', heading('How the proposed research workflow works', 'The agent proposes and investigates. Ordinary code controls access, computes statistics, and records tests.')+workflow+'''
<p class="workflow-context" data-edit>Context management: each step receives permitted data, structured test records and relevant prior evidence, rather than the entire conversation.</p>
''',
'''TIME: 2:00–4:30. Spend about two and a half minutes here. Explain one row at a time; pause briefly after each. This is the proposed workflow.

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
Q&A ONLY: Four role prompts do not enforce isolation. The data mounts, tool access and database permissions must enforce the protocol. Counting alone does not establish validity for arbitrary adaptive research.''',
source('docs/project-context.md','Workflow design')+' · '+source('src/test_interface/README.md','Implemented test service'),cls='workflow-slide'))

    deck.append(slide('What works at Milestone 2', heading('What works at Milestone 2', 'Current baseline: the agent investigates training data. Separate code scores its findings.')+'''
<div class="implementation-demo"><figure class="application-figure">'''+image('evidence/runs-page.png','Implemented page with a working dataset upload form. The sample dataset lists five candidate variables, 9900 training rows and 4350 holdout rows. The Run analysis button is disabled.')+'''<figcaption data-edit>Figure 1. Upload interface.</figcaption></figure>
<div class="implementation-detail"><section><h3 data-edit>1. Upload and prepare a dataset</h3><p data-edit>The app validates the file, stores it, and separates training from reserved months.</p></section><section><h3 data-edit>2. Execute a benchmark investigation</h3><p data-edit><code>make run</code> launches OpenHands to write and run Python, saves its claim and transcript, and invokes the independent scorer.</p></section><section><h3 data-edit>3. Inspect previous analysis</h3><p data-edit>A query retrieves source passages from stored transcripts. Chunking, embeddings and pgvector make the run history searchable.</p></section><p class="implementation-isolation" data-edit>The agent sees training data. A separate scorer reads reserved months and hidden benchmark answers after the run.</p><p class="implementation-boundary" data-edit>The upload and benchmark run are separate demonstrations. The app’s analysis button is not yet connected to the harness.</p></div></div>
<p class="academic-note implementation-foundation" data-edit>Reproducibility: five application containers and Postgres, Dockerfiles with uv locks, DVC data versions, and saved input/output artifacts.</p>
''',
'''TIME: 4:30–9:00. Reserve four and a half minutes for one walkthrough, including switching tabs. Follow docs/demo/DEMO_SCRIPT.md. The narrated backup takes 4:08.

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
TRANSITION: “That was one example. Next is how we evaluate performance across known-answer datasets.”
Q&A ONLY: The local benchmark view contains one saved case, not the forty-case pilot. A fresh canonical run needs DVC access. The baseline does not yet call the counted-test interface.''',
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
<table class="pilot-table"><caption data-edit>Table 1. Neutral brief; 10 no-signal cases and 30 cases with one planted predictor. Returns are simulated.</caption><thead><tr><th scope="col">Finding across all 40 cases</th><th scope="col">Agent claims</th><th scope="col">After holdout</th></tr></thead><tbody>'''+result_rows+'''</tbody></table>
<p class="table-note" data-edit>Unplanted-claim counts include extra claims in cases where the correct predictor was also found. Per-condition rates and intervals are in Q&A.</p>
<div class="result-interpretation"><p data-edit>Validation removes '''+str(false_before-false_after)+''' false claims and '''+str(found-retained)+''' true detections. '''+str(false_after)+''' false claims remain.</p><p data-edit>Worked example: V10 survived multiple-testing correction and robustness checks, then failed on reserved months.</p></div>
<p class="academic-note evaluation-note" data-edit>These measure the baseline and a separate holdout check. The controlled workflow still needs its own comparison.</p>
''',
'''TIME: 9:00–11:45. Spend about two minutes and forty-five seconds here. Explain the task, orient the audience to two rows, then explain the tradeoff. These are baseline results.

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

    deck.append(slide('Integration and a fair comparison', heading('Next: integration and a fair comparison', 'Build one controlled investigation, then measure what the workflow adds.')+'''
<div class="academic-next"><section><h3 data-edit>First integrated workflow</h3><ol class="planned-controls"><li data-edit>Tighten case identity, supported tests and faithful statistical replay.</li><li data-edit>Connect upload, agent, recorded tests and protected validation.</li><li data-edit>Freeze claims before validation; return a concise evidence memo.</li></ol><p class="contribution-question" data-edit>Goal: useful findings with an inspectable research record.</p></section>
<section><h3 data-edit>Three-way comparison</h3><table class="experiment-table"><thead><tr><th scope="col">Approach</th><th scope="col">Investigation</th></tr></thead><tbody><tr><th scope="row">Fixed code</th><td>Predefined tests</td></tr><tr><th scope="row">Free agent</th><td>Flexible analysis</td></tr><tr><th scope="row">Controlled agent</th><td>Enforced workflow</td></tr></tbody></table><p class="experiment-condition" data-edit>Same cases and final holdout; same model for both agent approaches.</p><p class="comparison-measures" data-edit>Measure false claims, signal recovery, cost, runtime and completion failures.</p></section></div>
<div class="academic-team"><div><strong>Brandon</strong><span>Data, statistics, scoring</span></div><div><strong>Saul</strong><span>Agent runtime, prompts, tools</span></div><div><strong>Roshan</strong><span>Platform, API, database, application</span></div></div>
''',
'''TIME: 11:45–13:45. Spend about two minutes here. End with the next build and the comparison that will test it. The 15-minute limit leaves about 75 seconds of contingency.

SAY — WHAT WE BUILD NEXT:
“First we tighten the scorer: it must check the correct case, reject unsupported test settings and faithfully execute the declared analysis. Then we connect the upload interface to one controlled investigation, with enforced data access, recorded tests and protected validation. Final claims are frozen before reserved data are opened. The output is a concise finding with its executed evidence.”

PAUSE. Let the audience separate the working components from the remaining integration.

SAY — HOW WE TEST THE CONTRIBUTION:
“We will compare three approaches. Fixed statistical code shows what predefined analysis already accomplishes. The existing free agent shows what flexible investigation adds. The controlled agent shows what our workflow adds. All receive the same cases and final holdout procedure. The two agent approaches use the same model and research brief, with comparable analysis budgets.”

“Success means useful signal recovery alongside fewer false claims, assessed with cost, runtime and completion failures. We also want evidence that is easier to verify. We will use separate development and final evaluation cases, then remove individual controls to learn which ones help.”

PAUSE for five seconds before closing.

SAY — TEAM AND CLOSE:
“Brandon covers data, statistics and scoring; Saul covers the agent runtime, prompts and tools; Roshan covers the platform, API, database and application. At this milestone, we have a working foundation and evaluation path. The next deliverable is the integrated workflow and evidence of whether its controls improve research.”

STOP on this slide. Allow questions; use Index only when a backup is relevant.
Q&A ONLY: The first integration can use one coding agent with code-enforced stages. Additional model roles are design options to test. Mandatory routing and protected product validation remain to be integrated. Holdout validation is shared across approaches so its benefit is not attributed to the harness. Separate held-back evaluation seeds protect against tuning to the regression suite. Verify case/run/data identity, known unique candidates and supported executable specifications before treating the scorer as a regression gate. A lower false-claim rate alone would not establish value if the system discarded all useful signals.''',
source('README.md','Implemented status and contributions')+' · '+source('docs/project-context.md','Planned research workflow'),cls='next-slide explanatory-next'))

    # Optional Q&A A: exact data and definitions.
    rows=''
    for t in ['0','1','2','3']:
        r=tiers[t]
        ci=r['fpr_after_holdout_ci95' if t=='0' else 'power_after_holdout_ci95']
        interval=str(round(ci[0]*100,1))+'–'+str(round(ci[1]*100,1))+'%'
        rows+='<tr><td>'+t+'</td><td>'+pct(r['false_positive_rate'])+'</td><td>'+pct(r['false_positive_rate_after_holdout'])+'</td><td>'+('—' if t=='0' else pct(r['power']))+'</td><td>'+('—' if t=='0' else pct(r['power_after_holdout']))+'</td><td>'+interval+'</td></tr>'
    deck.append(slide('Metrics and confidence intervals', heading('Small samples require wide intervals.', 'Neutral v2 pilot: 10 cases per tier. Exact 95% binomial intervals.') + '<table class="data-table"><thead><tr><th>Tier</th><th>False claims<br>before</th><th>False claims<br>after</th><th>Power<br>before</th><th>Power<br>after</th><th>95% interval<br>after</th></tr></thead><tbody>'+rows+'</tbody></table>'+'''
<div class="backup-explain"><p data-edit>False-claim rate: valid runs containing any unplanted claim, divided by valid runs.</p><p data-edit>Power: planted variables claimed with the correct sign, divided by planted signals.</p><p data-edit>After: only claims passing the canonical directional holdout test remain.</p></div>''',
'''Only if asked. On tier zero the final column is the false-positive interval; on planted tiers it is the power interval. False claims on planted tiers are extra unplanted claims. Identity scoring credits the known planted variable with the right sign; before holdout it does not require independent statistical validation. All saved pilot runs are schema-valid, a format check. Invalid runs would be excluded from rate denominators and counted separately. Correlated proxies may be called false under this exact-identity definition. The agent's own HAC method differs from the scorer's supported canonical statistic. Compare methods before interpreting any discrepancy. Repeat runs on one dataset are not independent cases; keep canonical pilot rates separate from UI demonstration reruns. The free agent already corrected within a session, and this pilot does not establish a pressure effect or intentional p-hacking.''',
source('evidence/v2/scorecard.json', 'Exact scorecard') + ' · ' + source('src/scorer/scorer/score.py', 'Scoring definition'),appendix=True))

    # Optional Q&A B: the rubric's implementation and reproducibility details.
    deck.append(slide('Reproducibility and boundaries', heading('The run records its data, code, and model.') + '''
<table class="data-table mounts"><thead><tr><th>Component</th><th>Reads</th><th>Boundary</th></tr></thead><tbody><tr><td>Baseline</td><td>One training case and chosen brief</td><td>Own run folder; no holdout or answer key</td></tr><tr><td>Test interface</td><td>Training cases and prepared uploads</td><td>No holdout or answer key</td></tr><tr><td>Scorer</td><td>Training, keys, holdout, run output</td><td>Trusted evaluation after the run</td></tr><tr><td>API</td><td>Uploads, prepared data, run artifacts</td><td>No benchmark-suite mount</td></tr></tbody></table>
<div class="backup-explain"><p data-edit>DVC pins the suite. Dockerfiles and uv locks pin the environments.</p><p data-edit>make run produces the claim, transcript, outcome, and scorecard.</p><p data-edit>Transcript chunks are embedded in pgvector and returned with run/event references.</p><p data-edit>Secrets stay outside Git and enter the containers at runtime.</p></div>''',
'''Only if asked. Reproduce from a declared milestone2 commit, external settings/secrets, authenticated DVC access, and built Docker images. V2 build is a6dd0b367345fa7f. The source snapshot used for the deck is 88250ff; original saved model runs record 36d0672. The fresh-clone one-command proof in evidence/make-run.log uses suite v1, case c-00c9b67fa1, and reports 82.4 seconds, six commands, and about $0.072. Do not mix that ID with the v2 worked example.

Each component has Docker/uv setup and tests; log grants are verified with make db-check. The baseline's separate Docker network does not yet enforce an outbound allowlist. The API prepares user holdout, so do not run an agent in-process with that access. The scorer is trusted and runs after the agent. Full scorecards separate model, effort, harness, brief, data, prompt, schema, and code versions; the UI summary still needs the complete key.

Retrieval uses 1,500-character chunks with 200-character overlap, text-embedding-3-small, and pgvector. The v2 ingestion records fifty runs, 878 events, and 2,310 chunks. It returns source chunks, not generated evidence of statistical truth. The repo contains running-instance screenshots, wireframe, data versioning, sample inputs/outputs, real execution logs, and a retrieval example.''',
source('docs/data-versions.md', 'Versions and mounts') + ' · ' + source('evidence/make-run.log', 'Execution evidence') + ' · ' + source('evidence/v2/ask-the-log.json', 'Retrieval evidence'),appendix=True))

    # Optional Q&A C: deliberate workflow/context design, clearly marked as planned.
    roles='<div class="harness-box"><span class="harness-label">Design option to evaluate: one harness container, four model roles</span>'
    for no,title,inp,out in [('1','Hypothesis','Dictionary and hypotheses','Candidate ideas'),('2','Design','Ideas and allowed summaries','Frozen specification'),('3','Audit','Specification, result, history','Accept or revise'),('4','Robustness','Surviving claim and budget','Counted checks')]:
        roles+='<div class="role"><span>'+no+'</span><h3>'+title+'</h3><p>'+inp+'</p><small>'+out+'</small></div>'
    roles+='</div><div class="harness-bottom"><div><h3>Counted execution</h3><p>Code runs frozen tests through the interface.<br>The count survives the agent session.</p></div><div><h3>Protected final check</h3><p>A separate evaluator checks sealed months.<br>Code builds the final evidence memo.</p></div></div>'
    deck.append(slide('Planned harness and context', heading('Each role receives the context its task needs.', 'The orchestrator controls the sequence, access rules, and decision points.')+roles,
'''Only if asked. Hypothesis receives definitions and user ideas without returns. Design emits the frozen specification. Code executes it through the counted interface. Audit sees specification, result, and relevant history, then applies thresholds it cannot set. Robustness gets surviving claims and an explicit budget. Failed attempts remain in the log, and revision can loop within a declared cap. The final product evaluator checks holdout under an enforced access policy. The scorer's offline replay already exists; that is distinct from the product evaluator.

Exact return-panel fingerprints and team identity share one count across runs; identical specs can reuse a saved result. The demo has two runs adding tests V1/V2 and V3, total three looks with a hurdle about 2.394. The free baseline bypasses that service. Mandatory routing, access isolation, approximate overlap handling, and repeated-holdout protection remain work. Role labels and prompts alone do not enforce access. A final count and Bonferroni threshold do not alone guarantee validity under arbitrary adaptive search. Evaluate the full protocol on null cases and compare both arms with the same holdout.

For context engineering, keep structured decisions, test specs, and results. Retrieve relevant prior attempts when needed; do not pass every event to every role. The repeat detector's semantic threshold is unimplemented and needs seeded evaluation. The ablation study should remove controls one at a time and measure false claims, power, cost, latency, and completion.''',
source('docs/slides/ms2-slides.md', 'Current design outline') + ' · ' + source('src/test_interface/README.md', 'Implemented count service'),appendix=True))
    return deck

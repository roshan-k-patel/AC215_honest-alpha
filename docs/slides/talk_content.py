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
<tr><th scope="row">3. Execute and count tests</th><td data-edit>Compute and log tests. Require stronger evidence as the test count grows.</td><td data-edit>Keep failed attempts visible across research runs.</td></tr>
<tr><th scope="row">4. Audit the result</th><td data-edit>Review records and run budgeted robustness checks.</td><td data-edit>Check the claim against its specification, result and history.</td></tr>
<tr><th scope="row">5. Validate and report</th><td data-edit>Check survivors on reserved data and produce an evidence memo.</td><td data-edit>Report findings with their executed tests and research record.</td></tr>
</tbody></table>'''
    deck.append(slide('How the proposed research workflow works', heading('How the proposed research workflow works', 'The agent proposes and investigates. Ordinary code controls access, computes statistics, and records tests.')+workflow+'''
<p class="workflow-context" data-edit>Context management: each role receives permitted data, structured test records and relevant prior evidence, rather than the entire conversation.</p>
''',
'''TIME: 2:00–4:30. Spend about two and a half minutes here. Explain one row at a time; pause briefly after each. This is the proposed workflow.

SAY — ORIENT THE AUDIENCE:
“The harness is the coordinator around the model. It decides what the agent can access, which steps happen next, and what must be recorded. Here is how one investigation would work.”

“First, prepare the data. The agent investigates earlier months. Later months are held aside for an independent check; that reserved portion is the holdout.”
PAUSE so the training/holdout distinction lands.

“Second, specify a test. For example: test whether higher earnings yield predicts higher returns, using a declared comparison. Record that specification before revealing the result.”

“Third, execute and count. Ordinary code computes the result and records the attempt. Failed attempts stay in the history, and tests on the same dataset share a count across runs.”
PAUSE. Explain that the count is a record of research attempts, not a count of model messages.

“Fourth, audit the result. Check whether the claim matches the specified test and the actual output. Retrieve relevant prior attempts when needed. Each role receives the evidence it needs and the data it is allowed to see.”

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

    result_rows=''
    for t,label in [('0','No signal: false-claim rate'),('1','Stronger signal: detection power'),('2','Weaker signal: detection power'),('3','Weakest signal: detection power')]:
        r=tiers[t]
        null=t=='0'
        before=r['false_positive_rate' if null else 'power']
        after=r['false_positive_rate_after_holdout' if null else 'power_after_holdout']
        n=r['n_valid'] if null else r['planted_signals']
        result_rows+='<tr><th scope="row">'+label+'</th><td>'+pct(before)+' <span>('+str(round(before*n))+'/'+str(n)+')</span></td><td>'+pct(after)+' <span>('+str(round(after*n))+'/'+str(n)+')</span></td></tr>'
    deck.append(slide('How we test whether the system helps', heading('How we test whether the system helps', 'We plant a predictor, or none. Code checks claimed variables and signs against the hidden answer and validates supported claims on reserved months.')+'''
<table class="pilot-table"><caption data-edit>Table 1. 40 cases, 10 per condition. Chen–Zimmermann predictor definitions with simulated returns.</caption><thead><tr><th scope="col">Condition and metric</th><th scope="col">Agent claims</th><th scope="col">After holdout</th></tr></thead><tbody>'''+result_rows+'''</tbody></table>
<p class="table-note" data-edit>False claim: an unplanted predictor. Detection power: fraction of planted predictors recovered with the correct sign. Exact uncertainty intervals are in Q&A.</p>
<div class="result-interpretation"><p data-edit>Holdout removes the null false claim and 5 of 25 true detections. Measure both false claims and signal recovery.</p></div>
<p class="academic-note evaluation-note" data-edit>Current measurements are for the baseline. Workflow value requires the paired experiment.</p>
''',
'''TIME: 9:00–11:45. Spend about two minutes and forty-five seconds here. Orient the audience to the table, then explain two findings. Avoid reciting every cell.

SAY — WHY WE NEED THE BENCHMARK:
“With real uploaded data, we do not know every true predictor. To evaluate the system, we build test datasets with controlled answers. Some have no planted relationship; others have a planted predictor of known identity, sign and strength. Code can then score the claims against those answers.”

PAUSE for five seconds before introducing the table.

SAY — HOW TO READ IT:
“There are forty cases, ten per condition. Each row is one condition, from no signal to different signal strengths. The middle column shows what the agent claimed. The last column shows what remains after the independent holdout check. Percentages are accompanied by counts. Detection power means the fraction of planted predictors recovered with the correct sign.”

PAUSE for eight seconds. Let people read the column headings and the first row.

SAY — FIRST FINDING:
“In the no-signal condition, the agent made a false claim in one of ten cases. The holdout check removed it. This is a small pilot; zero remaining false claims in ten cases does not establish a zero error rate.”

PAUSE before the tradeoff.

SAY — SECOND FINDING:
“Across the cases with planted predictors, the agent found twenty-five true signals. Twenty survived the holdout check. So validation removed a false claim, but it also lost five true detections. We need to measure both errors and useful discoveries.”

SAY — WHAT THIS ESTABLISHES:
“These are baseline and holdout results. The proposed workflow still needs its own comparison. The exact uncertainty intervals and statistical details are in the backup slides.”

BEFORE ADVANCING: The audience should understand the false-claim/recovery tradeoff and the limits of the current result.
TRANSITION: “Our next step is to test whether the controlled workflow improves that tradeoff.”
Q&A ONLY: Fifty saved runs include forty distinct neutral cases plus ten pressured repeats. Before-holdout recovery is an identity/sign metric. Exact-identity scoring can reject correlated proxies. The agent's HAC statistic differs from canonical replay; the worked case alone does not prove deliberate p-hacking.''',
source('evidence/v2/scorecard.json','Measured baseline')+' · '+source('evidence/v2/outcome.json','Worked null case')+' · '+source('docs/eval-datasheet.md','Evaluation design'),cls='results-slide explanatory-results'))

    deck.append(slide('Next steps and the test of our contribution', heading('Next steps and the test of our contribution', 'The proposed value is a more reliable investigation, supported by a concise and traceable evidence record.')+'''
<div class="academic-next"><section><h3 data-edit>Remaining implementation</h3><ol class="planned-controls"><li data-edit>Build the coordinator with enforced data and context permissions.</li><li data-edit>Route supported tests through the counted-test service.</li><li data-edit>Connect protected validation, the memo and the upload-to-analysis path.</li></ol><p class="contribution-question" data-edit>Fewer false claims alone is insufficient: rejecting everything also discards every useful signal.</p></section>
<section><h3 data-edit>Comparison that isolates workflow value</h3><table class="experiment-table"><thead><tr><th scope="col">Arm</th><th scope="col">Investigation</th><th scope="col">Final check</th></tr></thead><tbody><tr><th scope="row">Baseline</th><td>Unconstrained agent</td><td>Same holdout</td></tr><tr><th scope="row">Proposed</th><td>Controlled workflow</td><td>Same holdout</td></tr></tbody></table><p class="experiment-condition" data-edit>Same model, cases and brief in both arms</p><h3 class="outcomes-heading" data-edit>Success criteria</h3><ul class="outcome-list"><li data-edit>False claims and detection power</li><li data-edit>Cost, latency and completion failures</li><li data-edit>Which controls help, measured by ablation</li></ul></section></div>
<div class="academic-team"><div><strong>Brandon</strong><span>Data, statistics, scoring</span></div><div><strong>Saul</strong><span>Agent runtime, prompts, tools</span></div><div><strong>Roshan</strong><span>Platform, API, database, application</span></div></div>
''',
'''TIME: 11:45–13:45. Spend about two minutes here. End with the next build and the comparison that will test it. The 15-minute limit leaves about 75 seconds of contingency.

SAY — WHAT WE BUILD NEXT:
“The next build connects the coordinator, enforced access to data, the counted-test service, protected validation and the final evidence memo. That also connects the upload interface to the investigation. The intended output is a concise set of findings with an inspectable research record.”

PAUSE. Let the audience separate the working components from the remaining integration.

SAY — HOW WE TEST THE CONTRIBUTION:
“We will compare the same model on the same cases and the same research brief. One arm uses the free agent; the other uses the controlled workflow. Both get the same final holdout check, so holdout validation is not mistaken for a benefit of the harness itself.”

“We will measure false claims and useful signal recovery together, along with cost, runtime and completion failures. We can remove one control at a time to learn which parts help; that is an ablation.”

PAUSE for five seconds before closing.

SAY — TEAM AND CLOSE:
“Brandon covers data, statistics and scoring; Saul covers the agent runtime, prompts and tools; Roshan covers the platform, API, database and application. At this milestone, we have a working foundation and evaluation path. The next deliverable is the integrated workflow and evidence of whether its controls improve research.”

STOP on this slide. Allow questions; use Index only when a backup is relevant.
Q&A ONLY: Mandatory routing and protected product validation remain to be integrated. A lower false-claim rate alone would not establish value if the system discarded all useful signals.''',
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
    roles='<div class="harness-box"><span class="harness-label">Planned: one harness container, four model roles</span>'
    for no,title,inp,out in [('1','Hypothesis','Dictionary and hypotheses','Candidate ideas'),('2','Design','Ideas and allowed summaries','Frozen specification'),('3','Audit','Specification, result, history','Accept or revise'),('4','Robustness','Surviving claim and budget','Counted checks')]:
        roles+='<div class="role"><span>'+no+'</span><h3>'+title+'</h3><p>'+inp+'</p><small>'+out+'</small></div>'
    roles+='</div><div class="harness-bottom"><div><h3>Counted execution</h3><p>Code runs frozen tests through the interface.<br>The count survives the agent session.</p></div><div><h3>Protected final check</h3><p>A separate evaluator checks sealed months.<br>Code builds the final evidence memo.</p></div></div>'
    deck.append(slide('Planned harness and context', heading('Each role receives the context its task needs.', 'The orchestrator controls the sequence, access rules, and decision points.')+roles,
'''Only if asked. Hypothesis receives definitions and user ideas without returns. Design emits the frozen specification. Code executes it through the counted interface. Audit sees specification, result, and relevant history, then applies thresholds it cannot set. Robustness gets surviving claims and an explicit budget. Failed attempts remain in the log, and revision can loop within a declared cap. The final product evaluator checks holdout under an enforced access policy. The scorer's offline replay already exists; that is distinct from the product evaluator.

Exact return-panel fingerprints and team identity share one count across runs; identical specs can reuse a saved result. The demo has two runs adding tests V1/V2 and V3, total three looks with a hurdle about 2.394. The free baseline bypasses that service. Mandatory routing, access isolation, approximate overlap handling, and repeated-holdout protection remain work. Role labels and prompts alone do not enforce access. A final count and Bonferroni threshold do not alone guarantee validity under arbitrary adaptive search. Evaluate the full protocol on null cases and compare both arms with the same holdout.

For context engineering, keep structured decisions, test specs, and results. Retrieve relevant prior attempts when needed; do not pass every event to every role. The repeat detector's semantic threshold is unimplemented and needs seeded evaluation. The ablation study should remove controls one at a time and measure false claims, power, cost, latency, and completion.''',
source('docs/slides/ms2-slides.md', 'Current design outline') + ' · ' + source('src/test_interface/README.md', 'Implemented count service'),appendix=True))
    return deck

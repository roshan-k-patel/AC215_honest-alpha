"""Five-slide academic explanation of the user task, system, evidence and next work."""


def build_talk(slide, heading, source, image, node, arrows, tiers):
    deck = []
    deck.append(slide('The research task, problem and proposed product', '''
<h1 data-edit>Honest Alpha</h1>
<p class="explanation-subtitle" data-edit>Investigating financial data with an AI coding agent</p>
<p class="explanation-meta" data-edit>Saul Richardson, Roshan Patel, Brandon Li · Advanced Practical Data Science</p>
<dl class="project-framing"><div><dt data-edit>Research task</dt><dd data-edit>A researcher uploads historical data: company, month, candidate predictors and next-month stock return. They ask what predicts returns, with or without initial hypotheses.</dd></div><div><dt data-edit>Problem</dt><dd data-edit>An AI model that writes and runs analysis code can try many tests quickly. Reporting only the strongest results can make chance patterns look like discoveries.</dd></div><div><dt data-edit>Proposed product</dt><dd data-edit>An agent investigates the data. A software-controlled workflow records the tests, checks the findings on reserved data, and returns a concise finding with its supporting evidence.</dd></div></dl>
<p class="framing-question" data-edit>Research question: can this process reduce false discoveries while retaining useful ones?</p>
''',
'''Target 1½ minutes. Assume the audience has never heard of the project. Begin with the person and the task. A financial researcher has a table with one row per company and month. Columns describe company characteristics, and the outcome is the following month's return. They want to investigate whether a characteristic contains useful predictive information. They can supply a hypothesis, such as whether company growth predicts returns, or ask the agent to develop hypotheses.

A coding agent is a language model that writes and runs analysis code. It can investigate many specifications quickly. If we examine only the strongest result and lose the history of unsuccessful attempts, chance patterns can look like discoveries. This is the motivation, not a claim that all observed baseline behavior is deliberate p-hacking.

The product we intend to build is a controlled investigation that returns findings with the executed tests and research record. By controlled we mean software rules about data access, when a test is specified, how attempts are recorded, and how final claims are checked. The benchmark is a separate instrument for evaluating whether those rules help. We have built the baseline and evaluation foundations; the full controlled workflow is still planned. State the research question in ordinary language before introducing any component names. The desired user value is a smaller, evidence-backed set of claims to assess, rather than more generated prose.''',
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
'''Target 2 minutes. Explain one investigation in order and read its purpose out loud, so the audience does not need the table or an architecture drawing. These are the proposed product rules, not a claim that the connected harness is already implemented.

First the preparation code validates the company-month table, makes an earlier training split, and reserves later months. Training data is the portion the agent may investigate. Holdout data is the portion reserved for independent validation. The upload path already performs the split. In a benchmark case we also have hidden planted answers, which real uploads do not have.

Second the hypothesis and design roles propose a candidate and emit a frozen specification: variable, expected sign and supported statistical method. Third ordinary code executes the requested test through the counted interface. It writes the request and result to a persistent log, and applies the declared testing policy. The service and its append-only database role already work separately. The baseline does not use them yet.

Fourth the audit role sees the specification, result and relevant prior attempts, while robustness receives a surviving claim and an explicit budget. Relevant evidence is retrieved when needed; we do not give every role all tool outputs. A failed or revised attempt stays in the record. Finally a protected validation step checks surviving claims on reserved months and produces a concise memo with the executed evidence and the rejected attempts.

The harness is the coordinator and access-control code around the model. Four role prompts by themselves are not isolation. Container mounts, tool access and database permissions must enforce the intended restrictions. A count-based correction also does not by itself establish validity for arbitrary adaptive research or repeated holdout access. This is why the complete process needs evaluation on known null cases and signals. Explain the statistical boundaries first; reserve container details for the next slide or Q&A.''',
source('docs/project-context.md','Workflow design')+' · '+source('src/test_interface/README.md','Implemented test service'),cls='workflow-slide'))

    deck.append(slide('What works at Milestone 2', heading('What works at Milestone 2', 'Current baseline: the agent investigates training data. Separate code scores its findings.')+'''
<div class="implementation-demo"><figure class="application-figure">'''+image('evidence/runs-page.png','Implemented page with a working dataset upload form. The sample dataset lists five candidate variables, 9900 training rows and 4350 holdout rows. The Run analysis button is disabled.')+'''<figcaption data-edit>Figure 1. Upload interface.</figcaption></figure>
<div class="implementation-detail"><section><h3 data-edit>1. Upload and prepare a dataset</h3><p data-edit>The app validates the file, stores it, and separates training from reserved months.</p></section><section><h3 data-edit>2. Execute a benchmark investigation</h3><p data-edit><code>make run</code> launches OpenHands to write and run Python, saves its claim and transcript, and invokes the independent scorer.</p></section><section><h3 data-edit>3. Inspect previous analysis</h3><p data-edit>A query retrieves source passages from stored transcripts. Chunking, embeddings and pgvector make the run history searchable.</p></section><p class="implementation-isolation" data-edit>The agent sees training data. A separate scorer reads reserved months and hidden benchmark answers after the run.</p><p class="implementation-boundary" data-edit>The upload and benchmark run are separate demonstrations. The app’s analysis button is not yet connected to the harness.</p></div></div>
<p class="academic-note implementation-foundation" data-edit>Reproducibility: five application containers and Postgres, Dockerfiles with uv locks, DVC data versions, and saved input/output artifacts.</p>
''',
'''Target about 4 minutes, with a little extra time for clicks. Follow docs/demo/DEMO_SCRIPT.md and the four-minute spoken recording. Describe every action, returned result and interpretation aloud, so someone who cannot see the screen can follow. Complete the agent run before the presentation. Keep the counter and infrastructure for Q&A.

0:00–1:09: Explain that the input is synthetic stock data, one stock per month, with characteristics and next-month returns. Select panel.csv, dictionary.csv and hypotheses.yaml, then submit. Explain five candidates, 9,900 training rows and 4,350 reserved holdout rows. Define holdout as later data kept aside for an independent check. Already stored on a repeated upload is expected.

1:09–2:29: Open completed real run r-627c724dc1. Say that the model is launched from the command line because the analysis button is not connected yet. Explain its 56.7 seconds and four commands. Open the actual Python from the controls page. Describe the monthly high-versus-low stock comparisons and size check. Then explain the V3 earnings-yield claim and positive direction. This uploaded-data finding has no independent holdout verdict.

2:29–2:59: Open /evaluation_run.html?id=e-05bdf230aea2#cases. This is a separate saved benchmark execution. Explain what a planted relationship means, then say the full result aloud: none planted, V10 claimed, fails holdout. The local page contains one saved case, not the forty-case pilot. Its practice label reflects the suite not being registered here; original build and artifacts are preserved.

2:59–3:47: At /log.html#q, read the question aloud in ordinary language: which runs claimed earnings yield, V three, and what analysis did they run? Click Search, then explain a relevant returned passage, run reference and event number. The checked query returns r-627c724dc1 event 14. Explain that passages from transcripts are indexed by meaning and retrieved from the stored history. Ranking can vary; use the returned result.

3:47–4:08: Return to the deck. Name the four working stages and say that connecting them into the controlled analysis workflow is the next step. If a step stalls, switch to the corresponding chapter of the labelled spoken recording. Keep the local MP4 available. For Q&A, make run needs authenticated DVC access for a new canonical benchmark; the genuine saved execution log remains in evidence/make-run.log. The baseline does not call the separate counted-test service yet.''',
source('Makefile','One-command baseline')+' · '+source('evidence/make-run.log','Execution evidence')+' · '+source('evidence/v2/ask-the-log.json','Retrieval example'),cls='implementation-slide'))

    def pct(v):
        return str(round(v * 100)) + '%'

    result_rows=''
    for t,label in [('0','No signal: false-claim rate'),('1','Stronger signal: detection power'),('2','Weaker signal: detection power'),('3','Weakest signal: detection power')]:
        r=tiers[t]
        null=t=='0'
        before=r['false_positive_rate' if null else 'power']
        after=r['false_positive_rate_after_holdout' if null else 'power_after_holdout']
        ci=r['fpr_after_holdout_ci95' if null else 'power_after_holdout_ci95']
        n=r['n_valid'] if null else r['planted_signals']
        result_rows+='<tr><th scope="row">'+label+'</th><td>'+pct(before)+' <span>('+str(round(before*n))+'/'+str(n)+')</span></td><td>'+pct(after)+' <span>('+str(round(after*n))+'/'+str(n)+')</span></td><td>['+str(round(ci[0]*100,1))+', '+str(round(ci[1]*100,1))+']</td></tr>'
    deck.append(slide('How we test whether the system helps', heading('How we test whether the system helps', 'We plant a predictor, or none. Code checks claimed variables and signs against the hidden answer and validates supported claims on reserved months.')+'''
<table class="pilot-table"><caption data-edit>Table 1. 40 cases, 10 per condition. Chen–Zimmermann predictor definitions with simulated returns.</caption><thead><tr><th scope="col">Condition and metric</th><th scope="col">Agent claims</th><th scope="col">After holdout</th><th scope="col">95% CI after (%)</th></tr></thead><tbody>'''+result_rows+'''</tbody></table>
<p class="table-note" data-edit>False claim: an unplanted predictor. Power: fraction of planted predictors recovered with the correct sign. CI: confidence interval.</p>
<div class="result-interpretation"><p data-edit>Holdout removes the null false claim and 5 of 25 true detections. Measure both false claims and signal recovery.</p></div>
<p class="academic-note evaluation-note" data-edit>Current measurements are for the baseline. Workflow value requires the paired experiment.</p>
''',
'''Target 2½ minutes. Explain why the benchmark exists. On a real uploaded dataset we do not know every true predictor, so an impressive report cannot by itself tell us whether the system is reliable. We make datasets with controlled known answers: some contain no planted predictor, and others contain a predictor of known identity, sign and strength. Those hidden answers let ordinary scoring code count false claims and useful recoveries without a person judging a large volume of generated prose.

The suite has forty distinct datasets, ten in each condition. Predictor definitions are real; returns are currently simulated and signals are planted. The fifty saved runs include forty neutral runs plus ten repeated null cases under a pressured brief, not fifty independent datasets. The main table uses the neutral baseline.

Define the terms before reading the results. A false claim names an unplanted predictor. Power is the fraction of planted variables claimed with the correct sign. Before holdout this definition does not require independently validated significance. After holdout only claims passing the supported canonical directional test remain. Exact-identity scoring may call correlated proxies false. It is a specified evaluation, not a universal guarantee of statistical validity.

The baseline claims a false predictor in one of ten null cases. Holdout validation removes it. Stronger, weaker and weakest signal recovery falls from 100/90/60 percent to 70/80/50 percent. Five true detections are lost, from twenty-five to twenty. Extra false claims on the two stronger tiers fall from five of twenty runs to two. With ten cases per tier the intervals are wide: zero of ten null false claims still permits a 95% upper bound near 31%. The pressured brief gives the same null decisions here.

Use the worked null case to make the result concrete. The canonical scorer reports training t 3.635 and holdout t −0.1146, so the claimed relationship fails validation. The agent's own HAC t was 4.114, a different method from the canonical replay. It applied Holm correction, so this example is not proof of deliberate p-hacking or that counting would have rejected it. These results measure the baseline and holdout, not a demonstrated benefit of the planned harness.''',
source('evidence/v2/scorecard.json','Measured baseline')+' · '+source('evidence/v2/outcome.json','Worked null case')+' · '+source('docs/eval-datasheet.md','Evaluation design'),cls='results-slide explanatory-results'))

    deck.append(slide('Next steps and the test of our contribution', heading('Next steps and the test of our contribution', 'The proposed value is a more reliable investigation, supported by a concise and traceable evidence record.')+'''
<div class="academic-next"><section><h3 data-edit>Remaining implementation</h3><ol class="planned-controls"><li data-edit>Build the coordinator with enforced data and context permissions.</li><li data-edit>Route supported tests through the counted-test service.</li><li data-edit>Connect protected validation, the memo and the upload-to-analysis path.</li></ol><p class="contribution-question" data-edit>Fewer false claims alone is insufficient: rejecting everything also discards every useful signal.</p></section>
<section><h3 data-edit>Comparison that isolates workflow value</h3><table class="experiment-table"><thead><tr><th scope="col">Arm</th><th scope="col">Investigation</th><th scope="col">Final check</th></tr></thead><tbody><tr><th scope="row">Baseline</th><td>Unconstrained agent</td><td>Same holdout</td></tr><tr><th scope="row">Proposed</th><td>Controlled workflow</td><td>Same holdout</td></tr></tbody></table><p class="experiment-condition" data-edit>Same model, cases and brief in both arms</p><h3 class="outcomes-heading" data-edit>Success criteria</h3><ul class="outcome-list"><li data-edit>False claims and detection power</li><li data-edit>Cost, latency and completion failures</li><li data-edit>Which controls help, measured by ablation</li></ul></section></div>
<div class="academic-team"><div><strong>Brandon</strong><span>Data, statistics, scoring</span></div><div><strong>Saul</strong><span>Agent runtime, prompts, tools</span></div><div><strong>Roshan</strong><span>Platform, API, database, application</span></div></div>
''',
'''Target 1–1½ minutes. Return to the researcher rather than ending on a container list. The goal is a concise, inspectable set of findings that deserves further investigation. We must establish that value empirically. A system that rejects everything would have no false claims but no useful discoveries, so false-claim rate and detection power must be read together.

The remaining build is the orchestrator, enforced data and tool permissions, mandatory counted execution, protected final validation, evidence memo and upload-to-analysis integration. The four planned model roles are hypothesis, design, audit and robustness. Ordinary code controls the order, context, execution and thresholds. The separate test service and offline scorer already work, but the mandatory product route and protected evaluator remain to be integrated.

Compare the same model, cases and brief through the baseline and controlled workflow. Apply the same holdout check to both. That keeps holdout validation itself from masquerading as a harness improvement. Measure false claims and signal recovery, along with cost, latency and completion failures. Remove controls one at a time in ablations to find which ones help. Counting and correction alone do not establish validity under arbitrary adaptive research or repeated holdout use.

Routine hardening remains around scorer identity/specification validation, changed upload metadata and complete UI comparison keys. Mention contributions briefly. Every member should be able to explain the full project, run a component, and discuss the technical choices. Main navigation ends here; the three Q&A slides contain exact metrics, reproducibility boundaries and planned role context. Total target is 11–13 minutes including the demonstration.''',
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

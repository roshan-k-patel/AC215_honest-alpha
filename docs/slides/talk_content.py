"""Six-slide academic talk: task, investigation, architecture, demo, results and next work."""


def build_talk(slide, heading, source, image, node, arrows, tiers):
    deck = []
    deck.append(slide('The research task, problem and proposed product', '''
<h1 data-edit>Honest Alpha</h1>
<p class="explanation-subtitle" data-edit>Investigating stock data with an AI coding agent</p>
<p class="explanation-meta" data-edit>Saul Richardson, Roshan Patel, Brandon Li · Advanced Practical Data Science</p>
<dl class="project-framing"><div><dt data-edit>Research task</dt><dd data-edit>A researcher uploads stock characteristics and returns, with optional hypotheses, to investigate what predicts future returns.</dd></div><div><dt data-edit>Problem</dt><dd data-edit>A coding agent writes and runs analysis code. Trying many tests and reporting only the strongest can make chance patterns look like discoveries.</dd></div><div><dt data-edit>Proposed product</dt><dd data-edit>Our workflow records the investigation, checks findings on reserved data, and returns concise results with supporting evidence.</dd></div></dl>
<p class="framing-question" data-edit>Research question: can this process reduce false discoveries while retaining useful ones?</p>
''',
'''TIME: 0:00–1:30. Spend about ninety seconds here. Speak the three ideas separately: task, problem, proposed product. Leave a short pause between them.

SAY — THE TASK:
“Our user is a researcher investigating stock data. Each row describes one stock in one month, with characteristics such as earnings yield and the following month's stock return. They want to know which characteristics might predict returns. They can bring hypotheses or ask the agent to investigate.”

PAUSE for five seconds. Let the audience understand the input and the question.

SAY — THE PROBLEM:
“A coding agent is a language model that writes and executes analysis code. It can try many ideas quickly. If we only see its strongest result, and lose the unsuccessful attempts, a chance pattern can look like a discovery.”

PAUSE. Do not move straight into the architecture.

SAY — THE PRODUCT:
“We are building a workflow that keeps the research record, checks findings on reserved data, and returns findings with their evidence. The question is whether controlling the investigation can reduce false discoveries while preserving useful signals. Today we have the baseline, evaluation tools, initial interface and searchable history. The full controlled workflow is the next integration.”

BEFORE ADVANCING: The audience should know what the researcher supplies and what they expect back.
TRANSITION: “First, here is how one investigation works and how we can evaluate it.”
PREPARATION DETAIL: The benchmark evaluates the product; it is not the researcher-facing product itself. Do not claim the harness has already improved results.''',
source('README.md','Product and current scope'),cls='purpose-slide'))

    deck.append(slide('How an investigation works', heading('How an investigation works', 'Investigate earlier months, record a claim, then check it on months the agent has not seen.')+'''
<ol class="investigation-flow">
<li><span class="stage-number">1</span><h3 data-edit>Prepare data</h3><p data-edit>Validate stock characteristics and returns. Reserve later months as the holdout.</p></li>
<li><span class="stage-number">2</span><h3 data-edit>Investigate</h3><p data-edit>The coding agent writes and executes Python to test candidate relationships.</p></li>
<li><span class="stage-number">3</span><h3 data-edit>Record claims</h3><p data-edit>Save the proposed predictor and direction, with the code, outputs and transcript.</p></li>
<li><span class="stage-number">4</span><h3 data-edit>Check claims</h3><p data-edit>Separate code tests whether the finding holds on the reserved months.</p></li>
</ol>
<section class="benchmark-explanation"><h3 data-edit>How we evaluate the investigation</h3><p data-edit>Generate benchmark datasets with a known predictor planted in simulated returns—or with no signal. Compare the agent’s claims with the hidden answers and holdout results.</p></section>
<p class="research-separation" data-edit>The benchmark evaluates the research process. A researcher’s uploaded data has no hidden answer key.</p>
''',
'''TIME: 1:30–3:15. Spend one minute and forty-five seconds here. Explain the sequence before introducing software components.

SAY — TRACE ONE INVESTIGATION:
“First we prepare a stock-month dataset. Earlier months are available for investigation; later months are reserved. That reserved portion is the holdout.”

PAUSE so the split is clear.

“The coding agent then writes and executes Python to investigate possible predictors. It returns a structured claim naming a predictor and its direction. We retain the actual commands, outputs and transcript. Separate code can then check that claim on the reserved months, after the investigation has finished.”

PAUSE before introducing the benchmark.

SAY — WHY SYNTHETIC DATA:
“On a researcher's real dataset, we do not know every true relationship. To evaluate the system, we generate test datasets where we control the answer. Some have no planted signal; others have a predictor inserted into simulated returns. The agent sees neither the hidden answer nor the reserved months. Ordinary code scores what it found, rather than asking us to grade pages of generated prose.”

“This benchmark sequence works today. The product we are building extends it into a connected workflow for uploaded data, with rules for tests, evidence and validation.”

BEFORE ADVANCING: The audience should understand training, holdout, structured claims, and the difference between a user dataset and the benchmark.
TRANSITION: “Here is how we have implemented those steps.”
PREPARATION DETAIL: A user upload is validated and split but does not have a planted-answer key or an integrated holdout verdict yet. The benchmark uses simulated returns with known planted identities, signs and strengths. Our full controlled protocol will specify tests before revealing results, route them through the counted-test service, retain failed attempts, freeze final claims, then validate and report. That enforcement is still integration work. Counting alone does not establish validity under arbitrary adaptive research.''',
source('docs/data-versions.md','Data and benchmark design')+' · '+source('docs/eval-datasheet.md','Evaluation definitions')+' · '+source('docs/project-context.md','Product workflow'),cls='investigation-slide'))

    deck.append(slide('Implemented architecture', heading('How the research system is organized', 'Separate exploration from validation, and preserve the evidence behind each finding.')+'''
<figure class="research-architecture" aria-describedby="architecture-description">
<svg class="architecture-wires" viewBox="0 0 1680 500" aria-hidden="true"><defs><marker id="architecture-arrow" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M1 1 L8 4.5 L1 8" fill="none" stroke="currentColor" stroke-width="1.5"/></marker></defs>
<g fill="none" stroke="currentColor" stroke-width="2" marker-end="url(#architecture-arrow)">
<path d="M360 152 H620"/><path d="M1060 152 H1320"/>
<path d="M180 80 V34 H1500 V80"/>
<path d="M840 225 V278 H225 V355"/>
<path d="M450 428 H535 V330 H1390 V355"/>
<path d="M1060 428 H1320"/><path d="M1500 225 V355"/>
</g></svg>
<div class="architecture-unit generator-unit"><h3 data-edit>Build evaluation data</h3><p data-edit>Known signals +<br>reserved validation data</p></div>
<div class="architecture-unit agent-unit"><h3 data-edit>Investigate signals</h3><p data-edit>A coding agent writes<br>and runs analysis code</p></div>
<div class="architecture-unit scorer-unit"><h3 data-edit>Validate findings</h3><p data-edit>Check hidden answers<br>and reserved months</p></div>
<div class="architecture-unit api-unit"><h3 data-edit>Work with datasets</h3><p data-edit>Upload, inspect runs<br>and search evidence</p></div>
<div class="architecture-unit tests-unit"><h3 data-edit>Track research attempts</h3><p data-edit>Calculate supported tests<br>and record each attempt</p></div>
<div class="architecture-unit database-unit"><h3 data-edit>Retain evidence</h3><p data-edit>Test history +<br>searchable analysis</p></div>
<span class="architecture-label reserved-label" data-edit>Reserved data + known answers → validation only</span>
<span class="architecture-label training-label" data-edit>Training data<br>+ research brief</span>
<span class="architecture-label claim-label" data-edit>Finding<br>+ evidence</span>
<span class="architecture-label transcript-label" data-edit>Save the analysis record</span>
<span class="architecture-label retrieval-label" data-edit>Store and retrieve relevant evidence</span>
<span class="architecture-label testlog-label" data-edit>Test records</span>
<span class="architecture-label verdict-label" data-edit>Results</span>
<figcaption id="architecture-description" class="sr-only">Evaluation data is split into training data for investigation and reserved data with known answers for independent validation. The coding agent's proposed finding and evidence go to validation after its investigation. The analysis record is saved for inspection and search through the dataset interface. Validation results and research attempts are stored in the lasting evidence record. Research-attempt tracking currently works separately from the baseline coding agent. Each responsibility is implemented in a separate container.</figcaption>
</figure>
<div class="architecture-foundations"><section><h3 data-edit>Repeat the experiment</h3><p data-edit>One command runs the benchmark using versioned data and fixed container environments.</p></section><section><h3 data-edit>Inspect the evidence</h3><p data-edit>Each finding links to its analysis and validation, with data, model and code versions.</p></section></div>
<p class="architecture-boundary" data-edit>Test tracking works separately today. Requiring the agent to record every test is the next integration.</p>
''',
'''TIME: 3:15–5:30. Spend two minutes and fifteen seconds here. Read the meaningful connections aloud rather than reciting box names.

SAY — THE BENCHMARK PATH:
“We separate three responsibilities: build evaluation data, investigate possible signals, then independently check the findings. The coding agent receives training data and a research question. Reserved months and known answers go directly to validation, outside the agent's workspace. This lets us check a finding using evidence the agent did not use to discover it.”

PAUSE. Let the audience follow both data paths.

SAY — THE APP AND EVIDENCE:
“The investigation also needs a lasting research record. We can upload and prepare a dataset, inspect the agent's work, and search the saved analysis. The search returns original passages with links to the run that produced them. Test history and validation results are retained alongside that evidence.”

“We have also built test tracking: it calculates supported tests and records attempts. That works separately today. Requiring the agent to use it for every test is part of the controlled workflow we will build next.”

PAUSE before the reproduction details.

SAY — HOW WE RUN AND TRACE IT:
“These responsibilities run in separate containers with fixed Python environments. A single command runs a benchmark investigation and its validation. We retain the data version, model, code and outputs, so the experiment can be repeated and a finding traced back to the work that supports it.”

BEFORE ADVANCING: The audience should know which data the agent can see, what the scorer checks, where evidence is kept, and how the implemented pipeline runs.
TRANSITION: “Now I will show the upload, a real investigation, a benchmark verdict and a search of that evidence.”
PREPARATION DETAIL: The diagram's responsibilities map to generator (evaluation data), baseline (investigation), scorer (validation), API (dataset interface), test_interface (attempt tracking), and Postgres/pgvector (evidence persistence/search). Docker Compose coordinates five application containers plus the database. Generator, baseline and scorer are jobs; API, test interface and Postgres are persistent services. The API serves the UI from the same container. Connections show data and artifact flow, not direct network access from the baseline to API or Postgres. Transcript ingestion is a separate API call after a run. The baseline has a separate network and mounts only its case, brief and run directory; a model-only outbound allowlist is not yet enforced. The API prepares user holdout, so the future agent must not execute in that same process. Each application has Dockerfile, pyproject.toml and uv.lock under src/. DVC pins the benchmark data. make run checks/pulls the suite and starts services before baseline/scoring; generating a new suite is a separate job. A fresh canonical run on this laptop needs authenticated DVC access. evidence/make-run.log preserves a genuine fresh-clone execution using v1 case c-00c9b67fa1; it is distinct from the saved v2 example. See docs/demo/TEAM_GUIDE.md for exact version IDs, retrieval settings, statistical definitions and known limits.''',
source('compose.yaml','Container composition')+' · '+source('Makefile','Execution commands')+' · '+source('docs/data-versions.md','Versions and mounts')+' · '+source('src/api/api/retrieval.py','Transcript retrieval')+' · '+source('evidence/make-run.log','Execution evidence'),cls='architecture-slide'))

    deck.append(slide('What works at Milestone 2', heading('Following one investigation', 'Prepare a dataset, inspect the analysis, check a benchmark claim and recover its research record.')+'''
<div class="implementation-demo"><figure class="application-figure">'''+image('evidence/runs-page.png','Implemented page with a working dataset upload form. The sample dataset lists five candidate variables, 9900 training rows and 4350 holdout rows. The Run analysis button is disabled.')+'''</figure>
<div class="implementation-detail"><section><h3 data-edit>1. Prepare the dataset</h3><p data-edit>The app validates the file, stores it, and separates training from reserved months.</p></section><section><h3 data-edit>2. Inspect a finding and its check</h3><p data-edit>Read the agent’s executed analysis and claim, then inspect an independent verdict on a separate benchmark case.</p></section><section><h3 data-edit>3. Recover the supporting evidence</h3><p data-edit>Saved transcripts are split into passages and indexed by meaning. A question returns relevant passages with their original run references.</p></section><p class="implementation-boundary" data-edit>Upload and benchmark execution work separately; the UI’s analysis button is not connected yet.</p></div></div>
''',
'''TIME: 5:30–10:30. Reserve five minutes: a brief implementation explanation, one four-minute walkthrough and time for clicks. Follow docs/demo/DEMO_SCRIPT.md. The narrated backup takes 4:08.

SAY — THE RETRIEVAL FLOW:
“We preserve the research history so we can recover what was actually done. Saved transcripts are split into passages and indexed by meaning. A question retrieves relevant source passages, linked to the original investigation.”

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
TRANSITION: “That showed one investigation. Now let’s see whether discoveries from forty investigations held up on new data.”
PREPARATION DETAIL: The local benchmark view contains one saved case, not the forty-case pilot. A fresh canonical run needs DVC access. The baseline does not yet call the counted-test interface. The baseline sees training data; the scorer reads reserved months and hidden answers after the run. Reproducibility uses five application containers and Postgres, Dockerfiles with uv locks, DVC versions and saved artifacts. The make run command launches OpenHands and invokes the scorer. Search uses 1,500-character transcript chunks, 200-character overlap, text-embedding-3-small and pgvector. The original v2 ingestion recorded fifty runs, 878 events and 2,310 chunks. These passages are source evidence, not statistical verdicts.''',
source('Makefile','One-command baseline')+' · '+source('evidence/make-run.log','Execution evidence')+' · '+source('evidence/v2/ask-the-log.json','Retrieval example'),cls='implementation-slide'))

    planted=sum(r.get('planted_signals', 0) for r in tiers.values())
    found=sum(r.get('detections', 0) for r in tiers.values())
    retained=sum(r.get('detections_after_holdout', 0) for r in tiers.values())
    false_before=sum(round(r['mean_false_claims'] * r['n_valid']) for r in tiers.values())
    false_after=sum(round(r['mean_false_claims_after_holdout'] * r['n_valid']) for r in tiers.values())
    result_rows=('<tr><th scope="row">True discoveries<br><span>The known predictor, found with the right direction</span></th><td>'+str(found)+' / '+str(planted)+'</td><td>'+str(retained)+' / '+str(planted)+'</td></tr>'
                 '<tr><th scope="row">False claims across all 40 datasets<br><span>Claimed a relationship we did not put into the data</span></th><td>'+str(false_before)+'</td><td>'+str(false_after)+'</td></tr>')
    deck.append(slide('Do the discoveries hold up?', heading('Do the agent’s discoveries hold up?', 'We first tested the current coding agent, before adding our proposed research controls.')+'''
<ol class="evaluation-sequence">
<li><h3 data-edit>1. Know the answer</h3><p data-edit>We create 40 datasets: 30 with one known predictive relationship in simulated returns, 10 with none.</p></li>
<li><h3 data-edit>2. Let the agent investigate</h3><p data-edit>It searches earlier months and reports the predictors it believes it found.</p></li>
<li><h3 data-edit>3. Check unseen months</h3><p data-edit>Separate code tests those same claims on later months the agent could not inspect.</p></li>
</ol>
<table class="discovery-results"><caption class="sr-only">The agent's reported discoveries compared with those passing an independent test on later months.</caption><colgroup><col style="width:49%"><col style="width:23%"><col style="width:28%"></colgroup><thead><tr><th scope="col">What we counted</th><th scope="col">Agent reported</th><th scope="col">Passed the check<br>on unseen months</th></tr></thead><tbody>'''+result_rows+'''</tbody></table>
<section class="evaluation-meaning"><h3 data-edit>What this means for our design</h3><p data-edit>The check removed '''+str(false_before-false_after)+''' false claims, but also rejected '''+str(found-retained)+''' true findings. '''+str(false_after)+''' false claims still survived.</p></section>
<p class="evaluation-next" data-edit>Next: test whether our controlled workflow reduces false claims while retaining useful discoveries.</p>
''',
'''TIME: 10:30–12:15. Spend about one minute and forty-five seconds here. Walk through the question, experiment, result and design implication in that order. These are results for the existing coding agent, before our proposed controls.

SAY — WHY THE AUDIENCE SHOULD CARE:
“The researcher wants a discovery they can rely on. A convincing result on the data an agent explored is only the first step. We asked whether its discoveries would hold up on months it had never seen.”

PAUSE. Establish the question before giving the numbers.

SAY — WALK THROUGH THE EXPERIMENT:
“We made forty test datasets with simulated returns. In thirty, we deliberately added one predictive relationship, so we know the answer. Ten contain none. The agent investigates earlier months and reports its findings. Separate code then checks the same claims on later, unseen months.”

PAUSE for five seconds. The audience should understand how we know what is true.

SAY — READ THE RESULTS IN PLAIN LANGUAGE:
“The agent identified the right predictor and direction for twenty-five of the thirty known relationships. Twenty passed the check on unseen months. It also claimed six relationships we had not added. Two of those still passed the independent check.”

PAUSE for five seconds. Read both rows aloud; do not point to unexplained numbers.

SAY — THE DESIGN IMPLICATION:
“The check removed four false claims, but also rejected five true findings. Our workflow needs to reduce false discoveries while keeping useful ones. These results give us a starting point for that comparison.”

BEFORE ADVANCING: The audience should know why we used controlled answers, why the agent could not see the reserved months, what each count means and why both types of error matter.
TRANSITION: “That gives us three priorities for the next stage.”
PREPARATION DETAIL: Each investigation had ten candidate variables. These forty runs use the existing free coding agent, not the proposed controlled workflow. The two rows have different denominators: 30 added predictor opportunities versus counts of claims on unplanted variables across all 40 cases. False claims include extra claims in runs that also recovered the correct predictor. All six occurred in different runs in this pilot. Exact-identity scoring defines truth by the added variable and sign; it can label correlated proxies false, so this measures a defined task rather than every aspect of research quality. Initial true discoveries do not require the canonical training statistic to pass. Fifty saved runs include these forty neutral cases plus ten pressured repeats; the slide excludes repeats. On no-signal cases alone the false-claim count is 1/10 to 0/10; two false claims still survive across all forty. The saved no-signal V10 example used multiple-testing correction and robustness checks before failing on unseen months; this does not establish p-hacking. The agent's HAC method and grouping differ from canonical replay. The repo preserves per-run summaries and one complete v2 example, not a local independent reproduction of all forty executions. The controlled workflow's comparative benefit remains unmeasured.''',
source('evidence/v2/scorecard.json','Measured baseline')+' · '+source('evidence/v2/outcome.json','Worked null case')+' · '+source('docs/eval-datasheet.md','Evaluation design'),cls='results-slide guided-results'))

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

STOP on this slide. All six slides are part of the talk. Use the repository and team guide for technical questions.
PREPARATION DETAIL: Compare fixed statistical code, the existing free agent and the controlled workflow using the same cases and final holdout. Match the model, brief and analysis budgets across the two agent approaches. Measure false claims, useful recovery, cost, runtime, completion failures and review effort. The first integration can use one coding agent with code-enforced stages; additional model roles are design options to test. Mandatory routing and protected product validation remain to be integrated. Separate held-back evaluation seeds protect against tuning to the regression suite. Verify case/run/data identity, known unique candidates and supported executable specifications before treating the scorer as a regression gate. A lower false-claim rate alone would not establish value if useful signals were discarded.''',
source('README.md','Current implementation')+' · '+source('docs/project-context.md','Planned research workflow'),cls='next-slide high-level-next'))

    return deck

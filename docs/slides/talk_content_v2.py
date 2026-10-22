"""Speaker-led revision: the research problem, evidence, design and demonstration.

Build with: python docs/slides/build_deck.py --version v2
The original presentation and sources remain available alongside this version.
"""


def build_talk(slide, heading, source, image, node, arrows, tiers):
    deck = []
    deck.append(slide('Why this research needs a traceable process', '''
<h1 data-edit>Honest Alpha</h1>
<p class="opening-subtitle" data-edit>Finding signals is only the beginning.</p>
<p class="opening-meta" data-edit>Saul Richardson, Roshan Patel, Brandon Li · Advanced Practical Data Science</p>
<dl class="motivation">
<div><dt data-edit>The research task</dt><dd data-edit>Given stock characteristics and returns, find relationships worth investigating further.</dd></div>
<div><dt data-edit>The difficulty</dt><dd data-edit>An AI agent can try many ideas quickly. Chance patterns can look convincing, and its final report may hide failed attempts or weak validation.</dd></div>
<div><dt data-edit>What we are building</dt><dd data-edit>A research workflow that preserves the investigation, accounts for repeated testing and checks findings on unseen data.</dd></div>
</dl>
<p class="opening-goal" data-edit>Useful discoveries, with evidence a researcher can efficiently review.</p>
''',
'''TIME: 0:00–1:45. Start with the researcher's decision, then explain why the process matters.

SAY:
“Suppose a researcher has stock characteristics and returns. They want to know whether something such as earnings yield predicts next month's return. A coding agent can write and run the analysis, and explore many possible relationships.”

PAUSE. Define the agent as a model that writes and executes code.

“The difficult part is deciding which findings deserve more research. Trying many ideas creates more opportunities for a chance pattern. The final report may look persuasive while telling us very little about the failed attempts, previous investigations or independent support.”

PAUSE before introducing the contribution.

“We are building a workflow that preserves that research history, keeps track of repeated testing, and checks a finding on data the agent did not use to discover it. The aim is to recover useful signals with fewer false claims and less work reconstructing the evidence.”

BEFORE ADVANCING: The audience should know who uses the system, what they supply, and why a final written answer alone is insufficient.
TRANSITION: “Here is the experience we are building toward.”

PREPARATION: This is the intended product. The current milestone contains working components and a baseline evaluation, rather than a fully enforced research workflow. We have not measured a reduction in review effort yet. The product investigates the researcher's data; synthetic cases evaluate the design of that product.''',
source('docs/project-context.md', 'Research task and product direction'), cls='v2-opening'))

    deck.append(slide('From data to a research decision',
heading('From data to a research decision', 'The research workflow we are building')+'''
<ol class="user-journey">
<li><span class="step-number">1</span><h3 data-edit>Supply the data</h3><p data-edit>Stock characteristics and returns, with an optional hypothesis from the researcher.</p></li>
<li><span class="step-number">2</span><h3 data-edit>Investigate</h3><p data-edit>The agent proposes ideas, writes code and runs analyses on earlier months.</p></li>
<li><span class="step-number">3</span><h3 data-edit>Check the claim</h3><p data-edit>Account for repeated tests, then check the final claim on later months the agent has not seen.</p></li>
<li><span class="step-number">4</span><h3 data-edit>Decide what to pursue</h3><p data-edit>Review promising signals and rejected ideas, with the evidence needed to choose what to investigate next.</p></li>
</ol>
<section class="user-value"><h3 data-edit>What the researcher gains</h3><p class="value-statement" data-edit>A research process you can delegate, inspect and build on.</p><p data-edit>Less manual analysis, clearer evidence for what to pursue or reject, and a record that makes the next investigation easier.</p></section>
''',
'''TIME: 1:45–3:30. Follow one question through the workflow. This is the target experience, not a claim that the entire UI path is connected today.

SAY:
“The researcher supplies stock characteristics and returns, with a hypothesis or an open question.”

“The agent explores earlier months. Later months are kept separate for validation. We call those reserved months the holdout.”

PAUSE. Establish what holdout means before using the term later.

“It proposes ideas, writes code and executes analyses. The workflow records attempts, accounts for repeated tests, and checks a frozen final claim on that reserved data.”

“The researcher can then decide what to pursue, with the evidence behind both promising signals and rejected ideas.”

PAUSE. Explain the payoff in three parts.

“There are three benefits: less routine analysis, clearer grounds for follow-up, and research that can be reused. When a similar question comes up, we can recover what has already been tried, including failures. Finding no convincing signal can also be a useful result.”

“That is the product goal: an investigation the researcher can delegate, inspect and build on.”

BEFORE ADVANCING: The audience should understand the input, investigation, separate check and intended output.
TRANSITION: “Three design choices support that experience.”

PREPARATION: The user benefits are the connected product's goals, not measured improvements from the current milestone. Confidence means an inspectable process and stronger grounds for follow-up; it does not guarantee a genuine tradable signal. Review effort and avoided duplicate work still need a measurement protocol. Current uploads are validated and split but have no planted-answer key or integrated independent verdict. Free baseline runs save a structured claim and actual commands/outputs. An immutable specification, mandatory counted execution, one final look at protected product holdout and automatic use of prior history are still integration work. The final claim's variable, direction and executable test specification need a validated contract. The statistical service currently supports equal-weight decile long-short tests with no nonempty control set.''',
source('docs/project-context.md', 'Intended workflow')+' · '+source('schemas/claim.schema.json', 'Structured claims'), cls='v2-workflow'))

    deck.append(slide('How the research system is organized',
heading('How the research system is organized')+'''
<figure class="system-architecture" aria-describedby="v2-architecture-description">
<svg class="system-wires" viewBox="0 0 1680 700" aria-hidden="true"><defs><marker id="v2-arrow" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M1 1 L8 4.5 L1 8" fill="none" stroke="currentColor" stroke-width="1.5"/></marker></defs><g fill="none" stroke="currentColor" stroke-width="2" marker-end="url(#v2-arrow)"><path d="M500 170 H590"/><path d="M1090 170 H1180"/></g></svg>
<div class="system-node evaluation-data"><h3 data-edit>Build evaluation data</h3><p data-edit>Training data + research brief<br>Reserved months + known answers</p></div>
<div class="system-node signal-investigation"><h3 data-edit>Investigate signals</h3><p data-edit>A coding agent writes and runs<br>analysis on training data</p></div>
<div class="system-node independent-validation"><h3 data-edit>Validate findings</h3><p data-edit>Check the agent’s claims against<br>reserved data and known answers</p></div>
<p class="system-boundary" data-edit>Separate containers keep reserved data and known answers outside the agent’s workspace.</p>
<div class="system-node test-history"><h3 data-edit>Track research attempts</h3><p data-edit>Count tests across runs;<br>raise the evidence hurdle.</p></div>
<div class="system-node research-history"><h3 data-edit>Reuse prior research</h3><p data-edit>Recover related tests, outputs<br>and supporting evidence.</p></div>
<figcaption id="v2-architecture-description" class="sr-only">The main sequence runs from evaluation data to a coding agent's investigation to independent validation. Only two handoffs are shown as arrows. The agent receives training data and a brief; separate containers keep reserved months and known answers outside its workspace. Two supporting components below track tests across runs and recover prior research. These services work separately today; mandatory test routing and automatic retrieval context are integration work. The diagram is a component and artifact-flow view, not a network map.</figcaption>
</figure>
''',
'''TIME: 3:30–5:30. Spend two minutes here. Each choice should have a purpose that a newcomer can explain.

SAY — DATA ACCESS:
“Follow the top row from left to right. We prepare evaluation data with a research brief, training data, reserved months and known answers. The agent receives the training data and brief, writes and executes its analysis, and records its claims. Independent code then checks those claims against the reserved data and answers.”

PAUSE. Describe the diagram aloud from left to right, without relying on pointing. The first arrow gives the agent training data and the brief, not reserved data or answers. The second carries its claims into independent validation. Separate containers enforce that data boundary in the benchmark.

SAY — PRIOR RESEARCH:
“The two components underneath support the investigation. Research history survives a session: related tests, failures and supporting evidence can be recovered with links to the original run. Automatically supplying that context to the next agent is the next connection.”

SAY — MULTIPLE TESTING:
“Third, repeated exploration should remain visible. The test service counts attempts across user runs on the same return data and raises the evidence hurdle as the count grows. Starting another run does not reset it. An identical repeat of a supported request within the same prepared case reuses its saved result.”

PAUSE before explaining execution.

SAY — MILESTONE IMPLEMENTATION:
“The components run in separate containers with fixed Python dependencies. One command runs a benchmark investigation through independent scoring. The data version, model, code and outputs are retained so we can repeat the experiment and trace a result. Counting and retrieval work separately; requiring every agent investigation to use them is still to build.”

BEFORE ADVANCING: The audience should know why validation is separate, what saved history enables, why counts persist, and how the experiment is reproducible.
TRANSITION: “Here is what we can demonstrate today.”

PREPARATION — CONTAINERS AND REPRODUCIBILITY:
Five application components are generator, baseline, scorer, test_interface and API; Postgres/pgvector is infrastructure. Generator, baseline and scorer are jobs; API, test interface and database are persistent services. The API serves the UI. Each application has a Dockerfile, pyproject.toml and uv.lock. Docker Compose coordinates their execution. DVC versions the benchmark suite. make run checks/pulls the selected suite, starts services, launches the agent and scores its claims; generating a new suite is a separate job. evidence/make-run.log is genuine fresh-clone execution evidence. A fresh canonical run on this laptop needs authenticated DVC access. Credentials remain outside Git and are supplied at runtime.

PREPARATION — ACTUAL BOUNDARIES:
The diagram represents the research handoffs, not a network map. The free baseline mounts only the training case, brief and its own run folder. The scorer sees holdout and hidden answer keys after the run. A model-only outbound allowlist is not yet enforced. Transcript ingestion is a separate API call. The current baseline does not call the counted-test service; its Python can compute arbitrary statistics. The future harness must make counted execution mandatory. The API prepares user holdout, so future agent execution must have separate access. A planned frozen specification and one final product holdout look are not yet fully connected.

PREPARATION — COUNTING RULES:
Verified in src/test_interface/test_interface/service.py and log.py. User family = exact return-panel ID plus team, spanning runs and re-uploads, even when an added predictor column changes the upload fingerprint. Evaluation family = run plus case. One supported request counts one look per candidate. Canonical specification hashing removes run ID and includes case ID; identical supported requests in one prepared case/family reuse a stored result and add zero looks. A changed prepared case may count again. Unsupported controls, value weighting and insufficient months are rejected. The family transaction serializes counts and stores the result before returning it. The current two-sided 5% Bonferroni normal hurdle is approximately 1.96 for one test, 2.39 for three and 2.81 for ten. This is an accounting mechanism, not proof of validity under arbitrary adaptive testing or optional stopping.

PREPARATION — HISTORY RULES:
Semantic retrieval finds relevant source passages. It does not compute the exact test count, group approximately overlapping datasets, verify a claim, or automatically feed the next agent. The test ledger and retrieval have different jobs. If earlier tests inform a new investigation, its counting scope must cover them. Evaluation must freeze permitted history and exclude hidden answers, holdout outputs and future outcomes. These controls' comparative benefit has not yet been measured.''',
source('compose.yaml', 'Execution environments')+' · '+source('Makefile', 'Pipeline entry point')+' · '+source('docs/data-versions.md', 'Data and mounts')+' · '+source('src/test_interface/test_interface/service.py', 'Persistent testing rules')+' · '+source('src/api/api/retrieval.py', 'Source retrieval'), cls='v2-architecture'))

    deck.append(slide('What we can demonstrate today',
heading('What we can demonstrate today', 'Prepare stock data, inspect real analysis, check a claim and recover its evidence.')+'''
<div class="demo-layout"><figure class="application-figure">'''+image('docs/slides/assets/application-2026-10-22.png', 'Actual application page captured October 22. Upload and preparation of synthetic stock data work. The prepared dataset has five candidate predictors, 9900 training rows and 4350 holdout rows. Three counted tests across twelve runs give a hurdle of 2.39. The analysis button is disabled.')+'''</figure>
<ol class="demo-actions">
<li><h3 data-edit>Prepare the data</h3><p data-edit>Upload stock data and inspect the training and reserved portions returned by the app.</p></li>
<li><h3 data-edit>Inspect an investigation</h3><p data-edit>Read the agent’s executed code and finding. Open a separate benchmark case to see its independent verdict.</p></li>
<li><h3 data-edit>Recover the research record</h3><p data-edit>Ask a question and retrieve original transcript passages with links to the run.</p></li>
</ol></div>
<p class="retrieval-path" data-edit>Saved transcripts → passages → embeddings in a vector database → retrieved source evidence</p>
<p class="status-note" data-edit>These are separate working paths today; the UI’s upload-to-analysis connection is still to build.</p>
''',
'''TIME: 5:30–10:30. Reserve five minutes for one four-minute walkthrough, explanation and clicks. Use docs/demo/DEMO_SCRIPT.md. The narrated fallback takes 4:08. Present one walkthrough only.

SAY BEFORE OPENING THE APP:
“I will show an actual stock-data upload, a completed real agent investigation, an independent verdict on a separate benchmark case, and a live search of the evidence. These are working components; the UI's analysis button is not connected yet.”

LIVE WALKTHROUGH:
1. Describe the three upload files and the stock-month data. All demo data are synthetic stock data, not a company operating dataset. Submit the files and read the response aloud: five candidate predictors, 9,900 training rows and 4,350 reserved rows. There are 150 stocks and 96 months: 66 training, 29 holdout and one embargo month.
2. Open r-627c724dc1. This is a real OpenHands model run launched from the command line, completed in 56.7 seconds with four executed commands and fourteen events. Show the Python and describe the actual comparison. Explain the positive V3 earnings-yield finding. This user upload does not have an independent validation verdict.
3. Open /evaluation_run.html?id=e-05bdf230aea2#cases, a separate saved benchmark case. State the whole result aloud: no predictor was planted, the agent claimed V10, and it failed the check on reserved months. Do not imply this is validation of the upload's V3 finding.
4. Open /log.html#q. Read the query aloud, click Search, then read the returned source passage and its run/event reference. The checked demo query returns r-627c724dc1 event 14. Explain that source evidence shows what occurred; it is not itself a statistical verdict.

PAUSE at each output. Name what happened and why it matters before switching screens. Use the matching narrated video chapter if a live step stalls. Let the recording's narration speak; do not add captions or repeat the entire walkthrough afterward.

SAY WHEN EXPLAINING RETRIEVAL:
“The system collects commands, outputs and messages from each run. Long events become overlapping passages, embedded in a vector database. The query retrieves related passages with a link to their original source. That lets us recover evidence from an earlier investigation even after its agent session has ended.”

BEFORE ADVANCING: The audience should distinguish live interactions, saved actual execution, the separate benchmark result and future integration.
TRANSITION: “One example cannot tell us whether the design is good. We need cases where we know the answer.”

PREPARATION: The slide screenshot is the actual running upload page, captured October 22 in Chrome Work. Its three counted tests came from separate service calls, not the free baseline's Python; twelve registered runs do not mean twelve new tests. Exact repeated supported requests reused results. The original v2 ingestion recorded fifty runs, 878 events and 2,310 chunks. Current retrieval uses 1,500-character windows with 200-character overlap, text-embedding-3-small with 1,536 dimensions, and pgvector cosine distance. Search returns original passages with run ID, event number and kind. The local benchmark view contains one saved case; the next slide aggregates forty distinct neutral cases. A fresh canonical make run needs authenticated DVC data access. See TEAM_GUIDE.md for setup, secrets handling, test coverage and troubleshooting.''',
source('evidence/make-run.log', 'Pipeline execution')+' · '+source('evidence/v2/ask-the-log.json', 'Query and retrieved context')+' · '+source('src/api/api/retrieval.py', 'Retrieval implementation'), cls='v2-demo'))

    planted = sum(r.get('planted_signals', 0) for r in tiers.values())
    found = sum(r.get('detections', 0) for r in tiers.values())
    retained = sum(r.get('detections_after_holdout', 0) for r in tiers.values())
    false_before = sum(round(r['mean_false_claims'] * r['n_valid']) for r in tiers.values())
    false_after = sum(round(r['mean_false_claims_after_holdout'] * r['n_valid']) for r in tiers.values())
    result_rows = (
        '<tr><th scope="row">True discoveries<span>The known predictor, with the correct direction</span></th><td>'+str(found)+' / '+str(planted)+'</td><td>'+str(retained)+' / '+str(planted)+'</td></tr>'
        '<tr><th scope="row">False claims<span>Unplanted relationships claimed across all 40 cases</span></th><td>'+str(false_before)+'</td><td>'+str(false_after)+'</td></tr>')
    deck.append(slide('How we know a design change helps',
heading('How we know a design change helps', 'Test cases with known answers let us score findings in code.')+'''
<p class="evaluation-setup" data-edit>40 test datasets with simulated returns: 30 with one known predictor, 10 with none.</p>
<table class="baseline-results"><caption data-edit>Current agent, before the proposed controls</caption><colgroup><col style="width:48%"><col style="width:23%"><col style="width:29%"></colgroup><thead><tr><th scope="col">Finding</th><th scope="col">Agent reported</th><th scope="col">Passed the check<br>on unseen months</th></tr></thead><tbody>'''+result_rows+'''</tbody></table>
<p class="result-meaning" data-edit>The check removed '''+str(false_before-false_after)+''' false claims and '''+str(found-retained)+''' true findings. '''+str(false_after)+''' false claims remained.</p>
<section class="evaluation-purpose"><h3 data-edit>The benchmark is an evaluation for design decisions</h3><p data-edit>Change a prompt, tool or context policy. Rerun matched cases and compare useful discoveries, false claims, cost and review effort.</p></section>
''',
'''TIME: 10:30–12:15. Explain how we know the answer before reading the counts. Then connect the result to design decisions.

SAY — WHY THESE CASES:
“With a researcher's real dataset, we do not know every true relationship. We generate cases with simulated returns and a known answer. Thirty have one deliberately added predictor; ten have none. The agent investigates earlier months, without seeing the answer. Independent code checks the claim on later months.”

PAUSE for five seconds.

SAY — READ THE RESULTS:
“In the current coding-agent baseline, the agent identified the right predictor and direction in twenty-five of the thirty opportunities. Twenty passed the check on unseen months. It also made six claims about relationships we had not added; two of those passed the check.”

PAUSE. Read both rows aloud and state the denominators.

“The check removed four false claims, and also rejected five true discoveries. Two false claims survived. That tradeoff is why we measure useful discoveries alongside false claims.”

SAY — DESIGN EVALUATION:
“This is our reference. When we change the prompt, a tool, the context supplied to the agent, or the evidence passed between stages, we rerun matched cases. The answer is scored in code, so we do not need to judge pages of generated prose to count these discoveries. We also need to measure cost and review effort. The benefit of our proposed controls is still to be tested.”

BEFORE ADVANCING: The audience should understand why synthetic cases are useful, what each count means and how the benchmark will guide design.
TRANSITION: “That leads to our next three priorities.”

PREPARATION — DEFINITIONS AND LIMITS:
All counts come directly from evidence/v2/scorecard.json's neutral condition: forty distinct cases, ten per tier; thirty have one planted predictor, ten are null. Each investigation has ten candidates. True recovery means exact predictor identity and correct sign; the initial recovery count does not require the canonical training statistic to pass. False claims count unplanted variables, including extra claims in runs that found the correct predictor. These are claim counts across forty cases, not a six-out-of-ten null false-positive rate. All six were in different runs here. On null cases alone the counts are 1/10 before holdout and 0/10 afterward; two false claims still survive across the whole pilot. Exact-identity scoring can call a correlated proxy false. This defined task is not a complete measure of research quality.

The full saved set has fifty runs: these forty neutral cases and ten pressured repeats of the null cases. Repeats are excluded here. The source has per-run summaries and one complete worked transcript; we have not independently reproduced every one of the forty executions locally. The results are from the free baseline; neither mandatory test counting nor automatic retrieval context was active. Do not attribute the change from 25 to 20 or 6 to 2 to those features.

The worked V10 claim survived the agent's own multiple-testing correction and robustness checks before failing on reserved months. That does not prove p-hacking. Its HAC statistic and analysis grouping differ from canonical replay. Case/run/data identity, unique known candidates and executable supported claim specifications need validated scorer contracts before this suite becomes a regression gate. A score increase is meaningful only under a comparable protocol.''',
source('evidence/v2/scorecard.json', 'Baseline measurements')+' · '+source('docs/eval-datasheet.md', 'Evaluation definitions')+' · '+source('evidence/v2/outcome.json', 'Worked claim'), cls='v2-evaluation'))

    deck.append(slide('What we build and test next', heading('What we build and test next')+'''
<ol class="next-priorities">
<li><h3 data-edit>Connect the full investigation</h3><p data-edit>Bring upload, agent analysis, counted tests, prior research and independent validation into one usable workflow.</p></li>
<li><h3 data-edit>Test the design choices</h3><p data-edit>Compare prompts, tool access and prior-research context against the current agent on the same cases.</p></li>
<li><h3 data-edit>Keep changes that help researchers</h3><p data-edit>Recover useful signals, reduce false claims and make the supporting evidence quicker to review, at a practical cost.</p></li>
</ol>
<p class="confirmation-plan" data-edit>Use development cases to improve the design; confirm the chosen design on fresh cases.</p>
''',
'''TIME: 12:15–13:30. Spend one minute and fifteen seconds here. Close on a concrete build and evaluation plan. Stop on this sixth slide.

SAY:
“First we connect the components into the usable investigation: data upload, agent analysis, counted execution, relevant prior research and independent validation.”

PAUSE.

“Then we use the benchmark to compare the design choices. For example, does giving an agent relevant earlier attempts reduce repeated exploration? Does a clearer evidence format improve its final claims? Which tool restrictions help without preventing useful discoveries?”

“We compare matched cases while holding the model, data and analysis budget fixed apart from the intended change. We record the versions. We use development cases to choose promising designs, and fresh cases to confirm the chosen design.”

PAUSE before the final sentence.

“The aim is a research process that produces useful findings, makes fewer false claims and gives the researcher evidence they can review efficiently.”

PREPARATION: Compare fixed statistical code, the existing free coding agent and the controlled workflow on the same cases and final holdout procedure. Match the agent model, brief and comparable analysis budgets. Track correct recovery, false claims, cost, runtime, completion failures and review effort. Define an explicit review-effort protocol before claiming that outcome improved. The first controlled workflow can use one coding agent with stages enforced by ordinary code; additional roles are design choices to evaluate.

Record the suite build, prompt/context, schema, model, brief, harness and code versions. Freeze allowed prior history and exclude hidden keys, holdout outputs and future results. If same-data history informs a run, the count must cover that history; unrestricted prior-case memory cannot be paired with a fresh independent evaluation-run count. Reserve fresh seeds/cases for final confirmation to avoid repeatedly tuning to the evaluation suite.

MILESTONE Q&A: The official Advanced Practical Data Science rubric calls for a reproducible containerized pipeline, versions and execution evidence, initial retrieval from query to context, a working UI/backend skeleton and shared understanding. Full product integration is subsequent work. Every member should explain the whole repository, the data access boundaries, a component's setup, technical choices, tests and debugging. Use ../demo/TEAM_GUIDE.md and ../demo/RUBRIC_CHECKLIST.md for details. There are no additional backup slides.''',
source('docs/project-context.md', 'Next workflow')+' · '+source('schemas/comparability_key.schema.json', 'Comparable runs')+' · '+'[Official Milestone 2 rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/)', cls='v2-next'))

    return deck

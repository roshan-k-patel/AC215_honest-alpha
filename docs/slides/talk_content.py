"""Milestone presentation: the research problem, evidence, design and demonstration.

Build with: python3 docs/slides/build_deck.py
"""


def build_talk(slide, heading, source, image, node, arrows, tiers):
    deck = []
    deck.append(slide('A result can hide the search that produced it', '''
<h1 data-edit>Honest Alpha</h1>
<p class="opening-subtitle" data-edit>Keep the search behind the signal.</p>
<p class="opening-meta" data-edit>Saul Richardson, Roshan Patel, Brandon Li · Advanced Practical Data Science</p>
<section class="motivation-case">
  <p class="research-question" data-edit>AI can accelerate research. It can also accelerate the search for a convincing coincidence.</p>
  <div class="motivation-narrative">
    <article><h3 data-edit>The researcher’s problem</h3><p data-edit>A coding agent can explore many predictors, time windows and analysis choices, then report the strongest finding. The final answer may hide how much searching produced it—and which attempts failed.</p></article>
    <article><h3 data-edit>Why another good-looking result is not enough</h3><p data-edit>More tests create more opportunities for chance findings. A new run can repeat earlier mistakes or treat a familiar dataset as untouched. Reviewing long transcripts manually does not reliably recover that history.</p></article>
  </div>
</section>
<p class="opening-goal" data-edit>Honest Alpha aims to turn an agent’s answer into an accountable investigation: preserve what was tried, adjust the evidence required for the search, and check the final claim on unseen data.</p>
<p class="motivation-footnote" data-edit>For a researcher or research lead, the value is a better basis for deciding which findings to pursue, which to reject and which earlier work to reuse.</p>
''',
'''PACE: About 60 seconds. Establish the user problem before describing the software.

SAY:
“A researcher gives an agent a dataset and asks it to find predictive relationships. The agent can write code, try many ideas and produce a persuasive answer. The difficulty is knowing what that answer represents: one planned test, or the best result after a long search?”

“More searches mean more chances to find a coincidence. If the failed attempts disappear, or the next run starts as if nothing was tried, the apparent evidence can be misleading. Reading every transcript manually is not a practical control.”

“Our intended contribution is an accountable investigation. Preserve the analysis and attempts; carry the testing count across runs on the same data; and check a recorded claim on later data the agent did not use to discover it. A researcher can then decide what deserves follow-up and recover useful prior work.”

PAUSE. These are intended benefits; the benchmark must measure whether the controlled workflow improves on the free coding agent.

BEFORE ADVANCING: The audience should know who uses the system, what they supply, and why a final written answer alone is insufficient.
TRANSITION: “Here is the experience we are building toward.”

PREPARATION: The earnings-yield question and t=2.5 are illustrative, not an observed project result. Under the simple two-sided Bonferroni rule, the normal cutoffs are 1.96, 2.39, 2.81 and 3.02 for 1, 3, 10 and 20 tests. The approximate 64% chance is 1 - 0.95^20 and assumes independent null tests; correlations and adaptive search change the exact probability. Bonferroni is a guardrail for a defined family with valid tests, not a general solution to arbitrary adaptive search or optional stopping. The connected product and its comparative value remain to be built and measured.''',
source('docs/project-context.md', 'Research task and product direction')+' · '+source('src/generator/generator/stats.py', 'Threshold calculation'), cls='opening-slide'))

    deck.append(slide('From upload to a claim that can be checked',
heading('From upload to a claim that can be checked', 'Target product · a researcher brings a dataset and a question; the system returns findings with inspectable evidence.')+'''
<div class="data-split-ribbon"><strong>Earlier data: explore and develop hypotheses</strong><span>Separation gap</span><strong>Later data: independent check</strong></div>
<ol class="user-journey">
<li><span class="step-number">01 · INPUT</span><h3 data-edit>Question + stock panel</h3><p data-edit>Upload stock characteristics and future returns, with optional hypotheses. Validate the data and set aside later months before investigation begins.</p></li>
<li><span class="step-number">02 · DISCOVER</span><h3 data-edit>Agent tests candidates</h3><p data-edit>The agent proposes and tests candidates on earlier data. The intended workflow records specifications, results and failed attempts—not just the eventual winner.</p></li>
<li><span class="step-number">03 · RECORD</span><h3 data-edit>State the final claim</h3><p data-edit>Commit the predictor, expected direction and test specification before opening later data. The chosen claim remains linked to its analysis and search history.</p></li>
<li><span class="step-number">04 · CHECK</span><h3 data-edit>Replay independently</h3><p data-edit>Separate code replays the recorded test on unseen months. Report whether the evidence survives, including the accumulated testing hurdle and remaining limitations.</p></li>
</ol>
<p class="workflow-value" data-edit><strong>The deliverable:</strong> a research memo linking each finding to its test, code, result, prior attempts and independent check. A reviewer can inspect the evidence, reproduce the analysis and continue the investigation without starting from a blank conversation.</p>
''',
'''PACE: About 75 seconds. Walk left to right. This is the intended end-to-end product, not a claim that every handoff is connected today.

SAY:
“The researcher uploads a stock-month panel—stock characteristics and each stock's following-month return—with a hypothesis or an open question. In the demo fixture, 150 stocks are observed for 96 months.”

“We use the earlier 66 months to explore, leave a one-month gap, and keep the last 29 months aside. Those later months are the holdout: the agent does not see them while discovering a signal.”

PAUSE. Explain the boundary before advancing.

“The agent writes and executes its analysis on earlier months. We want each candidate claim tied to its test, code and output. Before the holdout is opened, the workflow records one final claim: which predictor, what direction, and what test. Separate code then checks it on the later months.”

“On a real researcher upload, that later-data check can show whether the relationship persists; it cannot tell us the unknowable ground truth. For evaluation, our synthetic cases also include planted answers—or no signal—so code can score whether the agent found the right predictor and direction.”

PAUSE. State the product value.

“The researcher gets an inspectable claim and the evidence behind it, including attempts that did not work. That should make it easier to decide what to follow up, reject or reuse. The benefit in time and research quality still needs to be measured.”

BEFORE ADVANCING: The audience should understand the input, investigation, separate check and intended output.
TRANSITION: “Three mechanisms make the investigation traceable and evaluable.”

PREPARATION: The split is chronological: 66 discovery months, one embargo month and 29 holdout months. The demo upload validates and prepares this split, but it has neither a planted-answer key nor an integrated verdict. The real uploaded-data finding and the saved benchmark evaluation are separate artifacts. This distinction matters: later data can test persistence, while only synthetic known-answer cases let us score truth. The user-facing benefits—less duplicate work, quicker review and better follow-up decisions—are hypotheses to measure, not results established by this milestone. A final-claim contract, mandatory counted execution, separate access to the user holdout, and automatic source-linked history context are still integration work.''',
source('docs/demo/DEMO_SCRIPT.md', 'Demo data and workflow')+' · '+source('docs/project-context.md', 'Intended product'), cls='workflow-slide'))

    deck.append(slide('What each mechanism contributes',
heading('What each mechanism contributes', 'Separate exploration, statistical accounting and verification; the agent does not certify its own conclusions.')+'''
<figure class="system-architecture" aria-describedby="architecture-description">
<svg class="system-wires" viewBox="0 0 1680 700" aria-hidden="true"><defs><marker id="architecture-arrow" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M1 1 L8 4.5 L1 8" fill="none" stroke="currentColor" stroke-width="1.5"/></marker></defs><g fill="none" stroke="currentColor" stroke-width="2" marker-end="url(#architecture-arrow)"><path d="M500 125 H590"/><path d="M1090 125 H1180"/></g></svg>
<div class="system-node evaluation-data"><h3 data-edit>Prepare the case</h3><p data-edit>Give the agent discovery data only.<br>Benchmark answers and later data<br>stay outside its workspace.</p></div>
<div class="system-node signal-investigation"><h3 data-edit>Run the investigation</h3><p data-edit>Execute analysis and preserve its trail.<br>Record the claim and specification<br>before independent checking.</p></div>
<div class="system-node independent-validation"><h3 data-edit>Check separately</h3><p data-edit>Replay claims on unseen months.<br>On synthetic cases, also compare<br>with the hidden planted answer.</p></div>
<p class="system-boundary" data-edit>Separate containers control data access; fixed dependencies and versioned inputs make the benchmark repeatable.</p>
<section class="system-node test-history"><h3 data-edit>Persistent test ledger</h3><p data-edit>The test service executes supported tests and saves the specification, result and updated count before returning them.<br><br>For user data, the same return panel and team share a count across runs. Exact supported repeats reuse results; new tests raise the evidence hurdle. Restarting does not erase prior searching.</p></section>
<section class="system-node research-history"><h3 data-edit>Reusable research history</h3><p data-edit>Save the analysis, outputs and claims; retrieve relevant passages with links to the original run and event.<br><br>A later investigation can recover methods, failed attempts and earlier evidence. Similarity helps find useful context; exact data identity determines the shared test count.</p></section>
<p class="architecture-status" data-edit><strong>Working components, integration still required:</strong> the free agent can bypass the test service and does not receive history automatically. The controlled workflow must enforce these handoffs; logging alone cannot make research reliable.</p>
<figcaption id="architecture-description" class="sr-only">An evaluation case gives the agent a brief and discovery months while later months and the planted answer stay sealed. The agent tests predictors and records its claim, test, code and output. Independent code replays the claim on later months; only synthetic benchmark cases have a hidden answer key for scoring the exact predictor and direction. The test ledger groups user tests by exact return panel and team, carries counts across runs and reuses exact same-case, same-spec results. The separate run memory records commands, outputs, messages and claims, splits long events into overlapping passages, and retrieves source-linked excerpts by meaning. Retrieval, counting and scoring answer different questions. They are not yet forced into one agent workflow.</figcaption>
</figure>
''',
'''PACE: About 90 seconds. Read the top row from left to right, then explain why the two lower records must stay distinct.

SAY — DATA FLOW:
“The evaluation case contains a research brief, discovery data, later months and—only in synthetic benchmark cases—a planted answer. The agent receives the brief and discovery months. Its claim and the analysis behind it are recorded. After the claim is set, independent code checks later months; on synthetic cases it also compares the answer with the planted predictor and direction.”

PAUSE. Explain the distinction.

“On a real upload, the later-month check asks whether a relationship persists; it cannot tell us a hidden truth we do not know. The known answer exists only in synthetic evaluation cases.”

SAY — THE TEST LEDGER:
“The test ledger answers, ‘How many supported candidate tests have been tried on this return panel by this team?’ That count carries across runs and re-uploads. One new candidate adds one look. An exact repeat in the same prepared case, with the same test specification, returns the saved statistic and adds zero.”

“The test service computes the result, updates the count and saves both before returning them. The cutoff rises as the count grows, so a result that appeared sufficient early in a search may no longer clear the final hurdle. In the intended workflow, final claims must be reconsidered using that accumulated count.”

“This makes prior searching visible. It does not by itself solve every adaptive search or optional-stopping problem, so we still need independent later data and controlled evaluation.”

PAUSE. Contrast the second record.

SAY — RUN MEMORY:
“Run memory answers a different question: ‘What was tried, what happened, and where is the evidence?’ It saves messages, commands, outputs and claims. Long events are split into overlapping passages so a search can return the relevant excerpt, with a link to the original run and event. That can help a later researcher recover a useful attempt or a failure. Similarity search does not decide whether two datasets are statistically comparable, and it is not a validation verdict.”

“The distinction is simple: retrieval finds evidence; the ledger counts tests; independent code checks the claim.”

PAUSE. State what is connected today.

“These pieces work as separate services. The free coding-agent baseline can calculate statistics on its own and bypass the ledger; retrieved passages are not automatically supplied to the next run. Making both mechanisms part of every investigation is the integration we still need.”

“For reproducibility, the benchmark stages run in isolated containers with fixed Python dependencies. One command runs the benchmark investigation through scoring, and the benchmark version, code, model and outputs are recorded. That lets us compare a change without losing track of what produced a result.”

BEFORE ADVANCING: The audience should distinguish an evidence search from a persistent test count and from an independent check.
TRANSITION: “Here is what we can demonstrate today.”

PREPARATION — CONTAINERS AND REPRODUCIBILITY:
Five application containers—data generation, agent baseline, scoring, test service and API—run alongside Postgres/pgvector. Each application pins its Python dependencies; DVC versions the benchmark suite. The repeatable command runs the selected suite through agent execution and scoring, with saved inputs and outputs. A fresh canonical run on this laptop needs authenticated DVC access. Credentials remain outside Git and are supplied at runtime.

PREPARATION — DATA BOUNDARIES:
The top row is the benchmark handoff, not a network map. The baseline gets the brief and discovery case; the scorer sees later months and hidden answer keys after the run. The free baseline can calculate arbitrary statistics and does not call the counted-test service. The upload API prepares user holdout, so future agent execution must be isolated from that access. One final, frozen product claim and a protected user-data verdict are not connected yet.

PREPARATION — COUNTING:
A user test family is exact return-panel ID plus team across runs and re-uploads, even if extra predictors change the file fingerprint. An evaluation family is run plus case. One supported request counts one look per candidate. The normalized spec hash excludes run ID and includes case ID; an exact same-case/spec request reuses the stored statistic and adds zero. A changed prepared case can count again. Unsupported controls, value weighting and insufficient months are rejected. The family lock serializes the count and result write. The threshold is two-sided Bonferroni at 5%: 1.96, 2.39, 2.81 and 3.02 for 1, 3, 10 and 20 tests. This accounting mechanism is not a general guarantee for arbitrary adaptive testing.

PREPARATION — HISTORY:
Run events are split into overlapping passages, embedded and searched by meaning; each result carries its original run ID, event number and event type. Retrieval does not determine the exact test count, deduplicate near-overlapping datasets, verify a claim, or automatically feed the next agent. If prior same-data attempts inform a new investigation, the count must include them. Evaluation must freeze allowed prior history and exclude hidden answers, holdout outputs and future outcomes. The comparative benefit of either control has not yet been measured.''',
source('compose.yaml', 'Execution environments')+' · '+source('Makefile', 'Pipeline entry point')+' · '+source('docs/data-versions.md', 'Data and mounts')+' · '+source('src/test_interface/test_interface/service.py', 'Persistent testing rules')+' · '+source('src/api/api/retrieval.py', 'Source retrieval'), cls='architecture-slide'))

    deck.append(slide('What carries forward when research continues',
heading('What carries forward when research continues', 'The intended workflow keeps two things: useful evidence from prior work and an honest count of the search.')+'''
<div class="scenario-rows">
<article><h3 data-edit>A first investigation</h3><p data-edit>The agent proposes a predictor and test specification. The test service executes it, records the result and counts the attempt before returning evidence. Unsuccessful tests remain in the record; a more extensive search requires stronger evidence.</p><p class="scenario-result" data-edit><strong>What the researcher sees:</strong> the candidate finding together with the attempts that produced it—not just the strongest result.</p></article>
<article><h3 data-edit>Another run on the same data</h3><p data-edit>The same return panel and team retain their accumulated count. An exact supported repeat within the same prepared case returns the saved result without counting again. A new supported test adds to the count; restarting the agent does not restart the evidence standard.</p><p class="scenario-result" data-edit><strong>What carries forward:</strong> previous searching, including failed attempts. The target workflow also retrieves relevant source evidence for the next investigation.</p></article>
<article><h3 data-edit>A related question on different data</h3><p data-edit>Retrieve earlier methods, assumptions and failures with links to the original analysis. They can help the agent choose what to investigate, but the new data still need their own tests and independent check. Similarity alone does not establish the same statistical test family.</p><p class="scenario-result" data-edit><strong>What gets reused:</strong> research context and executable ideas—not an old verdict presented as new evidence.</p></article>
</div>
<p class="scenario-footer" data-edit>Today: persistent counting and source retrieval work separately. Next: require counted execution, select prior context automatically and recheck final claims against the accumulated count.</p>
''',
'''PACE: About 90 seconds. Walk through the three situations in order.
The count and the retrieved history serve different purposes. The count accounts for how much searching occurred; source-linked history lets someone recover what was tried and why. The service records supported attempts before returning results. An exact same-case/spec repeat reuses its statistic and is judged against the current hurdle. New tests can make an earlier result insufficient; the intended final decision uses the accumulated count.
For user data, the exact return panel and team define the family across runs. A changed prepared case can count again even for a similar specification. For benchmark evaluations, the current family is run plus case. Changed or overlapping return panels are not automatically reconciled. This implementation is not a general solution to adaptive search, optional stopping or overlapping-data accounting.
Automatic retrieval into an agent investigation and mandatory execution through the service are future integration. Preserve that status distinction while describing the intended experience.
TRANSITION: We can demonstrate the working pieces today; here is the evidence path.''',
source('src/test_interface/test_interface/service.py', 'Counting and repeat handling')+' · '+source('src/api/api/retrieval.py', 'Source-linked history'), cls='scenario-slide'))

    deck.append(slide('What we can demonstrate today',
heading('What we can demonstrate today', 'The demonstration follows the evidence from a prepared dataset to saved analysis and a retrievable source.')+'''
<div class="demo-layout"><figure class="application-figure">'''+image('docs/slides/assets/application-2026-10-22.png', 'Actual application page captured October 22. It prepares a synthetic stock dataset with five candidate predictors and a chronological split. Three distinct tests across twelve run records produce a 2.39 threshold. The upload page does not yet start the agent.')+'''</figure>
<ol class="demo-actions">
<li><h3 data-edit>Prepare the data</h3><p data-edit>Upload a stock dataset, validate its structure and inspect the chronological split. The interface shows what the agent would explore and what is reserved for checking.</p></li>
<li><h3 data-edit>Inspect separate runs</h3><p data-edit>Open a completed real agent investigation and inspect its code, output and claim. Then show a separate benchmark verdict to explain how independent checking can reject a persuasive discovery.</p></li>
<li><h3 data-edit>Recover prior evidence</h3><p data-edit>Search recorded investigations and open the original passage. This demonstrates how someone can recover what was tried and inspect the source, rather than rely on a new summary of an old conversation.</p></li>
</ol></div>
<p class="retrieval-path" data-edit>Long run records are split into overlapping passages; retrieval returns relevant excerpts with their original source.</p>
<p class="status-note" data-edit>These are working components demonstrated separately. Upload-to-agent is not yet connected; finding a source passage is not a statistical verdict.</p>
''',
'''PACE: About five minutes for the live demonstration. Reserve five minutes for one four-minute walkthrough, explanation and clicks. Use docs/demo/DEMO_SCRIPT.md. The narrated fallback takes 4:08. Present one walkthrough only.

SAY BEFORE OPENING THE APP:
“I will show an actual stock-data upload, a completed real agent investigation, an independent verdict on a separate benchmark case, and a live search of the evidence. These are working components; the UI's analysis button is not connected yet.”

LIVE WALKTHROUGH:
1. Describe the three upload files and the stock-month data. All demo data are synthetic stock data, not a company operating dataset. Submit the files and read the response aloud: five candidate predictors, 9,900 training rows and 4,350 reserved rows. There are 150 stocks and 96 months: 66 training, 29 holdout and one embargo month.
2. Open r-627c724dc1. This is a real OpenHands model run launched from the command line, completed in 56.7 seconds with four executed commands and fourteen events. Show the Python and describe the actual comparison. Explain the positive V3 earnings-yield finding. This user upload does not have an independent validation verdict.
3. Open /evaluation_run.html?id=e-05bdf230aea2#cases, a separate saved benchmark case. State the whole result aloud: no predictor was planted, the agent claimed V10, and it failed the check on reserved months. Do not imply this is validation of the upload's V3 finding.
4. Open /log.html#q. Read the query aloud, click Search, then read the returned source passage and its run/event reference. The checked demo query returns r-627c724dc1 event 14. Explain that source evidence shows what occurred; it is not itself a statistical verdict.

PAUSE at each output. Name what happened and why it matters before switching screens. Use the matching narrated video chapter if a live step stalls. Let the recording's narration speak; do not add captions or repeat the entire walkthrough afterward.

SAY WHEN EXPLAINING RETRIEVAL:
“The run record preserves commands, outputs and messages. Longer events are split into overlapping passages so a search can find a relevant part without returning the full transcript. The result links back to its source run and event. This helps a researcher recover what happened; it does not judge whether the claim is statistically sound.”

BEFORE ADVANCING: The audience should distinguish live interactions, saved actual execution, the separate benchmark result and future integration.
TRANSITION: “One example cannot tell us whether the design is good. We need cases where we know the answer.”

PREPARATION: The screenshot is the actual running upload page, captured October 22. It shows synthetic stock data, five candidate predictors, 9,900 discovery rows and 4,350 holdout rows. The count is three distinct counted tests across twelve run records; exact supported repeats returned their saved statistic and added zero. The real agent run shown in the demo and the separate null benchmark case are not the same investigation. The upload has no independent verdict. The retrieval demo search returns transcript passages with run ID, event number and event kind. Current passage windows are 1,500 characters with 200-character overlap; they are embedded and searched by cosine similarity. See TEAM_GUIDE.md for setup, credentials, test coverage and troubleshooting.''',
source('evidence/make-run.log', 'Pipeline execution')+' · '+source('evidence/v2/ask-the-log.json', 'Query and retrieved context')+' · '+source('src/api/api/retrieval.py', 'Retrieval implementation'), cls='demo-slide'))

    planted = sum(r.get('planted_signals', 0) for r in tiers.values())
    found = sum(r.get('detections', 0) for r in tiers.values())
    retained = sum(r.get('detections_after_holdout', 0) for r in tiers.values())
    false_before = sum(round(r['mean_false_claims'] * r['n_valid']) for r in tiers.values())
    false_after = sum(round(r['mean_false_claims_after_holdout'] * r['n_valid']) for r in tiers.values())
    result_rows = (
        '<tr><th scope="row">True discoveries<span>The known predictor, with the correct direction</span></th><td>'+str(found)+' / '+str(planted)+'</td><td>'+str(retained)+' / '+str(planted)+'</td></tr>'
        '<tr><th scope="row">False claims<span>Unplanted relationships claimed across all 40 cases</span></th><td>'+str(false_before)+'</td><td>'+str(false_after)+'</td></tr>')
    deck.append(slide('Three ways an investigation can end',
heading('Three ways an investigation can end', 'Illustrative end-to-end scenarios · intended controlled workflow, not three measured runs')+'''
<div class="scenario-rows investigation-examples">
<article><h3 data-edit>A useful relationship survives</h3><p data-edit>The agent explores earlier data and identifies a candidate. The workflow retains the tests, counts the search and records the chosen claim. Separate code tests that claim on unseen months, where it also meets the required evidence standard.</p><p class="scenario-result" data-edit><strong>Researcher receives:</strong> a supported candidate with the analysis and checks behind it. In a synthetic case, the hidden answer also tells us whether the right predictor and direction were recovered.</p></article>
<article><h3 data-edit>A convincing discovery does not hold up</h3><p data-edit>The agent finds a strong-looking pattern after trying several possibilities. The accumulated testing hurdle may already rule it out. If it reaches the independent check but fails on later months, it is not reported as a validated finding.</p><p class="scenario-result" data-edit><strong>Researcher receives:</strong> the failed claim and its evidence, retained for future investigations. In a no-signal benchmark case, withholding the claim is the desired outcome.</p></article>
<article><h3 data-edit>A real but weak relationship is missed</h3><p data-edit>A relationship exists, but the agent fails to identify it or its evidence does not clear the required checks. On a real dataset we may never know what was missed; in a planted-signal case, the hidden answer makes that loss measurable.</p><p class="scenario-result" data-edit><strong>Design lesson:</strong> rejecting more claims is not enough. A useful workflow must reduce false discoveries while retaining real ones.</p></article>
</div>
<p class="scenario-footer" data-edit>The benchmark also counts extra false claims alongside a correct discovery. Independent checking can make mistakes; it is evidence, not a guarantee of truth.</p>
''',
'''PACE: About 90 seconds. These are illustrative outcome paths, not three observed or guaranteed executions.

SAY:
“Follow the same process in three situations. First, the agent finds something useful. We retain the tests and accumulated count, record the claim, and check it independently on later data. If it meets the evidence requirements, the researcher gets a supported candidate with the evidence behind it—not a guarantee about future returns.”

“Second, the discovery looks convincing but does not hold up. It may fail the stricter hurdle after accounting for the search, or fail on later months. We keep that failed investigation so someone can inspect it and avoid treating the same idea as untouched next time.”

“Third, something real is there, but we miss it or reject it. Real data would not tell us that. Planted-signal cases do. This is why a system that rejects everything is not successful: we need to measure false claims and useful discoveries together.”

PAUSE between situations. Point out that hidden truth is only available in the benchmark; later-data checking can still accept a false claim or reject a true one.
TRANSITION: “We use these different outcomes to decide which changes to the workflow actually help.”

PREPARATION — PILOT COUNTS:
The free-agent baseline recovered the planted predictor and direction in 25 of 30 signal cases; 20 survived later-data replay. It made six unplanted claims across all 40 cases; two survived. Thus the check removed four false claims and five true findings. This is not evidence of benefit from mandatory counting or retrieved history, which were not active in these runs. Keep these measured counts separate from the illustrative scenarios on the slide.

PREPARATION — DEFINITIONS AND LIMITS:
All counts come directly from evidence/v2/scorecard.json's neutral condition: forty distinct cases, ten per tier; thirty have one planted predictor, ten are null. Each investigation has ten candidates. True recovery means exact predictor identity and correct sign; the initial recovery count does not require the canonical training statistic to pass. False claims count unplanted variables, including extra claims in runs that found the correct predictor. These are claim counts across forty cases, not a six-out-of-ten null false-positive rate. All six were in different runs here. On null cases alone the counts are 1/10 before holdout and 0/10 afterward; two false claims still survive across the whole pilot. Exact-identity scoring can call a correlated proxy false. This defined task is not a complete measure of research quality.

The full saved set has fifty runs: these forty neutral cases and ten pressured repeats of the null cases. Repeats are excluded here. The source has per-run summaries and one complete worked transcript; we have not independently reproduced every one of the forty executions locally. The results are from the free baseline; neither mandatory test counting nor automatic retrieval context was active. Do not attribute the change from 25 to 20 or 6 to 2 to those features.

The worked V10 claim survived the agent's own multiple-testing correction and robustness checks before failing on reserved months. That does not prove p-hacking. Its HAC statistic and analysis grouping differ from canonical replay. Case/run/data identity, unique known candidates and executable supported claim specifications need validated scorer contracts before this suite becomes a regression gate. A score increase is meaningful only under a comparable protocol.''',
source('evidence/v2/scorecard.json', 'Baseline measurements')+' · '+source('docs/eval-datasheet.md', 'Evaluation definitions')+' · '+source('evidence/v2/outcome.json', 'Worked claim'), cls='scenario-slide'))

    deck.append(slide('Use those outcomes to choose the workflow',
heading('Use those outcomes to choose the workflow', 'Known-answer cases let us evaluate the system’s decisions without reading and grading every research narrative.')+'''
<ol class="design-eval-steps">
<li><h3 data-edit>1 · Give both designs the same research tasks</h3><p data-edit>Our pilot contains 40 simulated cases: 10 with no signal and 30 with a planted predictor at three strengths. The agent receives discovery data and a research brief; hidden answers and later data remain outside its workspace.</p></li>
<li><h3 data-edit>2 · Change one mechanism and observe what moves</h3><p data-edit>Require counted execution: do false claims fall without losing too many real discoveries? Add relevant run history: does the agent avoid repeated work and find useful evidence more efficiently? Change a prompt or interface: does it improve completed, valid investigations?</p></li>
<li><h3 data-edit>3 · Compare outcomes, costs and failures</h3><p data-edit>Code checks predictor identity and direction, counts extra false claims, and records which claims survive unseen data. Keep the cases, model and budget comparable, record the versions, and inspect regressions—not just the average score.</p></li>
</ol>
<p class="design-eval-conclusion" data-edit><strong>Why retain every run?</strong> Inputs, tests, claims and scored outcomes become a reusable evaluation dataset. Choose designs on development cases, then confirm on fresh cases. The current pilot is a free-agent baseline; controlled-workflow improvement remains to be measured.</p>
''',
'''PACE: About 75 seconds. Tie the evaluation protocol to the preceding scenarios.
First establish a reference on known-answer tasks. Then change one mechanism, not several at once. Count recovery of the exact planted predictor and sign, false claims including extras alongside a true discovery, completion failures, runtime and model cost. Reviewer time is a separate future human evaluation: it cannot be inferred from automated benchmark scores.
Mandatory counting, selective history, prompt changes and schema changes are candidate interventions. Match all non-intervention factors, including data build, model, brief, budget, scorer and allowed history. Record prompt, context, schema and harness versions. Prevent hidden answers, holdout outputs or future outcomes from entering retrieved context. Same-data history must have coherent count accounting; the current benchmark family is run plus case, unlike user panel plus team.
The pilot has 40 neutral cases, not 50 independent cases. Ten additional pressured runs repeat the null cases. Exact recovery is a deliberately limited metric and may classify correlated proxies as false. A small suite does not establish real-market usefulness. Retain per-case differences and confirm promising decisions on fresh cases to avoid tuning to the benchmark.
TRANSITION: These are the concrete integration and measurement priorities.''',
source('evidence/v2/scorecard.json', 'Baseline evidence')+' · '+source('schemas/comparability_key.schema.json', 'Run comparability'), cls='design-eval-slide'))

    deck.append(slide('Connect the mechanisms; measure whether they help', heading('Connect the mechanisms; measure whether they help', 'The final product should make every claim traceable to the search and evidence behind it.')+'''
<ol class="next-priorities">
<li><h3 data-edit>1 · Connect an accountable investigation</h3><p data-edit>Connect upload to analysis. Require a test specification before execution, count supported tests and robustness checks, retain failed attempts, and judge final claims against the accumulated count before an isolated later-data check.</p></li>
<li><h3 data-edit>2 · Carry forward only useful history</h3><p data-edit>Select relevant methods and outcomes from earlier investigations, with source links and dataset context. Keep hidden evaluation answers out of the agent’s memory; reuse evidence without treating a similar setup as proof of the same result.</p></li>
<li><h3 data-edit>3 · Test whether the controls earn their cost</h3><p data-edit>Compare the free agent with the controlled workflow under matched conditions. Saved runs become a reusable, labeled evaluation dataset: which changes reduce false claims while retaining discoveries, and what do they cost in time and effort?</p></li>
</ol>
<p class="confirmation-plan" data-edit>The objective is a research process that can be inspected, reproduced and continued—and evidence that its controls improve decisions, rather than simply adding more steps.</p>
''',
'''PACE: About 60 seconds. Close on the integration and evaluation priorities. Stop on this eighth slide.

SAY:
“First we connect an upload to an agent that can see discovery data only. Each supported candidate test must go through the ledger. The workflow records a final claim before independent code checks later months.”

PAUSE.

“Then we give the agent only relevant, source-linked earlier evidence. The exact data identity determines which tests share a count; semantic similarity helps find evidence but does not define a statistical family.”

“To find out whether these controls help, we compare the free agent with the controlled workflow on matched known-answer cases. We hold model, data and analysis budget fixed, then change one choice at a time—first counted execution, then relevant history. We compare correct discoveries, false claims, failures, cost and researcher time spent checking the evidence.”

“We choose a design using development cases and confirm it on fresh cases. We record the model, prompt, suite and code versions so a change in score has an interpretable cause.”

PAUSE before the final sentence.

“The goal is not just a plausible answer. It is an investigation the researcher can inspect, reproduce and continue without losing what was already tried.”

PREPARATION: Compare the free coding agent with the controlled workflow on the same cases. Match model, prompt, brief, analysis budget and scorer except for one planned change. Ablations can separately require counted test execution and provide retrieved prior-run evidence. Use structured known-answer scoring for exact predictor identity and direction, false claims, completion failures, runtime and cost. Measure reviewer effort under a defined protocol instead of reading generated narratives and making unsupported quality judgments. Tune only on development cases and reserve fresh seeds/cases for final confirmation.

Record the suite build, prompt/context, schema, model, brief, harness and code versions. Freeze allowed prior history and exclude hidden keys, holdout outputs and future results. If same-data history informs a run, the count must cover that history; unrestricted prior-case memory cannot be paired with a fresh independent evaluation-run count. Reserve fresh seeds/cases for final confirmation to avoid repeatedly tuning to the evaluation suite.

MILESTONE Q&A: The official Advanced Practical Data Science rubric calls for a reproducible containerized pipeline, versions and execution evidence, initial retrieval from query to context, a working UI/backend skeleton and shared understanding. Full product integration is subsequent work. Every member should explain the data boundary, one component's setup, technical choices, tests and debugging. Use ../demo/TEAM_GUIDE.md and ../demo/RUBRIC_CHECKLIST.md for details. There are no additional backup slides.''',
source('docs/project-context.md', 'Next workflow')+' · '+source('schemas/comparability_key.schema.json', 'Comparable runs')+' · '+'[Official Milestone 2 rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/)', cls='next-slide'))

    return deck

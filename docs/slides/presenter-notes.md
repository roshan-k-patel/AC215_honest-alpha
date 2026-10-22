# Honest Alpha — presenter notes

Six slides, targeting 13:30 including one four-minute walkthrough and time for explanation and clicks. Every slide is part of the talk. Detailed methods and exact confidence intervals are in ../demo/TEAM_GUIDE.md.

## 1. The research task, problem and proposed product

TIME: 0:00–1:45. Spend one minute and forty-five seconds here. Make the researcher's problem concrete before describing the software.

SAY — THE TASK:
“Suppose a researcher uploads stock characteristics and returns and asks whether something such as earnings yield predicts next month's return. A coding agent can write and execute many analyses quickly. The researcher then needs to decide which findings deserve further investigation.”

PAUSE for five seconds. Let the audience understand the input and the question.

SAY — THE PROBLEM:
“Trying more ideas creates more opportunities for chance patterns to look convincing. A polished final report alone does not tell us everything that was tried, how many attempts failed, or whether the result holds on new data. Starting another run also should not erase the research history.”

PAUSE. Do not move straight into the architecture.

SAY — THE PRODUCT:
“We are building a workflow that makes that history usable: recover related prior work, count repeated tests, require stronger evidence as testing accumulates, and check findings on unseen data. A researcher should be able to inspect the evidence behind a claim without reconstructing the entire investigation. We will judge the design by whether it preserves useful discoveries, reduces false claims and makes review easier. The components exist; connecting and enforcing this process is the next stage.”

BEFORE ADVANCING: The audience should know what the researcher supplies and what they expect back.
TRANSITION: “First, here is how one investigation works and how we can evaluate it.”
PREPARATION DETAIL: The benchmark evaluates the product; it is not the researcher-facing product itself. Do not claim the harness has already improved results.

REFERENCE SOURCES (for preparation):
[Product and current scope](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/README.md)

## 2. How an investigation works

TIME: 1:45–3:30. Spend one minute and forty-five seconds here. Explain the sequence, then show how the benchmark turns design choices into measurable comparisons.

SAY — TRACE ONE INVESTIGATION:
“First we prepare a stock-month dataset. Earlier months are available for investigation; later months are reserved. That reserved portion is the holdout.”

PAUSE so the split is clear.

“The coding agent then writes and executes Python to investigate possible predictors. It returns a structured claim naming a predictor and its direction. We retain the actual commands, outputs and transcript. Separate code can then check that claim on the reserved months, after the investigation has finished.”

PAUSE before introducing the benchmark.

SAY — WHY SYNTHETIC DATA:
“On a researcher's real dataset, we do not know every true relationship. We generate test datasets where we control the answer: a known relationship in simulated returns, or none. The agent sees neither the answer nor the reserved months. Code scores its findings.”

“These cases become our evaluation for design decisions. If we change the prompt, the context an agent receives, a tool, or the evidence passed to the next step, we rerun matched cases. We compare useful discoveries and false claims, alongside cost and review effort. That tells us which changes help the research process. We have the benchmark and initial results; this design comparison is the next use.”

BEFORE ADVANCING: The audience should understand training, holdout, structured claims, and the difference between a user dataset and the benchmark.
TRANSITION: “Here is how we have implemented those steps.”
PREPARATION DETAIL: A user upload is validated and split but does not have a planted-answer key or an integrated holdout verdict yet. The benchmark uses simulated returns with known planted identities, signs and strengths. Our full controlled protocol will specify tests before revealing results, route them through the counted-test service, retain failed attempts, freeze final claims, then validate and report. That enforcement is still integration work. Counting alone does not establish validity under arbitrary adaptive research.

REFERENCE SOURCES (for preparation):
[Data and benchmark design](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/data-versions.md) · [Evaluation definitions](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/eval-datasheet.md) · [Product workflow](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/project-context.md)

## 3. Implemented architecture

TIME: 3:30–5:30. Spend two minutes here. Connect the research record and testing hurdle to the researcher's problem, then explain the data boundaries.

SAY — THE BENCHMARK PATH:
“The coding agent receives training data and a research question. Reserved months and known answers go directly to validation, outside its workspace. That lets us check a finding using evidence the agent did not use to discover it.”

PAUSE. Follow the top sequence once, then explain the reserved-data sentence and the supporting responsibilities below it.

SAY — THE APP AND EVIDENCE:
“The research record is useful beyond the current session. For a similar setup, we can retrieve related runs, inspect the tests and outputs, and see what succeeded or failed. The goal is to supply relevant prior evidence to a new investigation, instead of asking it to reconstruct the history. Search returns source passages and run references; automatic delivery of that context is still to be connected.”

“The test service also keeps a count across user runs on the same return data. More tests require stronger evidence: the current statistical hurdle rises from about one point nine six for one test to two point eight one for ten. An identical repeat of a supported request within the same prepared case reuses its saved result. Starting another run on the same return data keeps the accumulated count. The service works; requiring every agent test to use it is next.”

PAUSE before the reproduction details.

SAY — HOW WE RUN AND TRACE IT:
“These responsibilities run in separate containers with fixed Python environments. A single command runs a benchmark investigation and its validation. We retain the data version, model, code and outputs, so the experiment can be repeated and a finding traced back to the work that supports it.”

BEFORE ADVANCING: The audience should know which data the agent can see, what the scorer checks, where evidence is kept, and how the implemented pipeline runs.
TRANSITION: “Now I will show the upload, a real investigation, a benchmark verdict and a search of that evidence.”
PREPARATION DETAIL: Source checked on the pulled feat/ms2-demo branch: src/test_interface/test_interface/service.py (canonical_spec, family_for, TestService.run), log.py (family transaction and stored repeats), src/generator/generator/stats.py (bonferroni_hurdle), src/api/api/retrieval.py (ingest_run and ask). User families are exact return-panel ID plus team, spanning runs/re-uploads, even when added predictor columns create a different upload. Evaluation families are run plus case. Repeat hashing includes case_id; identical requests within one prepared case are deduplicated, while a changed prepared case can add another counted attempt. The hurdle uses a two-sided 5% Bonferroni normal quantile: about 1.96 at one, 2.39 at three, 2.81 at ten tests. This is a mechanism to account for testing, not a guarantee for arbitrary adaptive research. Retrieval finds relevant source passages; it neither computes the exact count nor automatically groups approximately overlapping datasets. Automatically supplying retrieved prior work and mandatory routing of every agent test remain integration work. The forty-run results are the free baseline and do not measure a benefit from this hurdle or retrieval.

The diagram's responsibilities map to generator (evaluation data), baseline (investigation), scorer (validation), API (dataset interface), test_interface (attempt tracking), and Postgres/pgvector (evidence persistence/search). Docker Compose coordinates five application containers plus the database. Generator, baseline and scorer are jobs; API, test interface and Postgres are persistent services. The API serves the UI from the same container. Connections show data and artifact flow, not direct network access from the baseline to API or Postgres. Transcript ingestion is a separate API call after a run. The baseline has a separate network and mounts only its case, brief and run directory; a model-only outbound allowlist is not yet enforced. The API prepares user holdout, so the future agent must not execute in that same process. Each application has Dockerfile, pyproject.toml and uv.lock under src/. DVC pins the benchmark data. make run checks/pulls the suite and starts services before baseline/scoring; generating a new suite is a separate job. A fresh canonical run on this laptop needs authenticated DVC access. evidence/make-run.log preserves a genuine fresh-clone execution using v1 case c-00c9b67fa1; it is distinct from the saved v2 example. See docs/demo/TEAM_GUIDE.md for exact version IDs, retrieval settings, statistical definitions and known limits.

REFERENCE SOURCES (for preparation):
[Container composition](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/compose.yaml) · [Execution commands](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/Makefile) · [Versions and mounts](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/data-versions.md) · [Transcript retrieval](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/src/api/api/retrieval.py) · [Execution evidence](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/make-run.log)

## 4. What works at Milestone 2

TIME: 5:30–10:30. Reserve five minutes: a brief implementation explanation, one four-minute walkthrough and time for clicks. Follow docs/demo/DEMO_SCRIPT.md. The narrated backup takes 4:08.

SAY — THE RETRIEVAL FLOW:
“We preserve the research history so we can recover what was actually done. Saved transcripts are split into passages and indexed by meaning. A question retrieves relevant source passages, linked to the original investigation.”

PAUSE. The infrastructure was explained on the previous slide; now show the interactions and their outputs.

SAY BEFORE OPENING THE APP:
“I will show the stock-data upload, a completed real agent investigation, a separate benchmark verdict, and a live search of the research history.”

SCREENSHOT / LIVE UPLOAD NOTE: The slide uses a fresh October 22 capture of the running upload page, not a mock-up. Its prepared dataset shows three counted tests across twelve research runs, with a hurdle of 2.39. Those counted tests came from separate service calls; the free baseline's Python did not use that service. If explaining the counter, say: “The history persists across runs. These are three counted tests, not twelve new tests; exact repeated requests reused their stored result.” The model is run beforehand; the disabled analysis button remains the integration boundary.

LIVE SEQUENCE:
1. Explain the synthetic stock data and the three upload files. Submit, then read the returned result aloud: five candidates, 9,900 training rows and 4,350 holdout rows. Define holdout before moving on.
2. Open r-627c724dc1. Explain that the agent was launched from the command line, completed in 56.7 seconds and executed four commands. Show its Python and explain the stock comparisons. Then explain V3, earnings yield, and the positive finding. This upload has no independent holdout verdict.
3. Open the separate saved benchmark case at /evaluation_run.html?id=e-05bdf230aea2#cases. Say the full result: no predictor planted, V10 claimed, fails holdout.
4. At /log.html#q, read the question aloud, click Search, and explain the returned passage and its run/event reference. The checked query returns r-627c724dc1 event 14.

PAUSE at each returned result. Name what happened and what it means before changing screens. The full spoken wording is in DEMO_SCRIPT.md.

PRESENT ONE WALKTHROUGH: Use the live sequence; switch to the matching video chapter if a step stalls. If playing the recording, let its narration speak, then resume the talk. Do not repeat the walkthrough afterward.

BEFORE ADVANCING: The audience should understand which interactions were live, which executions were completed beforehand, and what each output tells us. The UI analysis button remains disabled.
TRANSITION: “That showed one investigation. Now let’s see whether discoveries from forty investigations held up on new data.”
PREPARATION DETAIL: The local benchmark view contains one saved case, not the forty-case pilot. A fresh canonical run needs DVC access. The baseline does not yet call the counted-test interface. The baseline sees training data; the scorer reads reserved months and hidden answers after the run. Reproducibility uses five application containers and Postgres, Dockerfiles with uv locks, DVC versions and saved artifacts. The make run command launches OpenHands and invokes the scorer. Search uses 1,500-character transcript chunks, 200-character overlap, text-embedding-3-small and pgvector. The original v2 ingestion recorded fifty runs, 878 events and 2,310 chunks. These passages are source evidence, not statistical verdicts.

REFERENCE SOURCES (for preparation):
[One-command baseline](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/Makefile) · [Execution evidence](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/make-run.log) · [Retrieval example](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/ask-the-log.json)

## 5. Do the discoveries hold up?

TIME: 10:30–12:15. Spend about one minute and forty-five seconds here. Walk through the question, experiment, result and design implication in that order. These are results for the existing coding agent, before our proposed controls.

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
“The check removed four false claims, but also rejected five true findings. These results are our reference. We will evaluate design changes on matched test cases, asking whether they reduce false discoveries while keeping useful ones.”

BEFORE ADVANCING: The audience should know why we used controlled answers, why the agent could not see the reserved months, what each count means and why both types of error matter.
TRANSITION: “That gives us three priorities for the next stage.”
PREPARATION DETAIL: Each investigation had ten candidate variables. These forty runs use the existing free coding agent, not the proposed controlled workflow. The two rows have different denominators: 30 added predictor opportunities versus counts of claims on unplanted variables across all 40 cases. False claims include extra claims in runs that also recovered the correct predictor. All six occurred in different runs in this pilot. Exact-identity scoring defines truth by the added variable and sign; it can label correlated proxies false, so this measures a defined task rather than every aspect of research quality. Initial true discoveries do not require the canonical training statistic to pass. Fifty saved runs include these forty neutral cases plus ten pressured repeats; the slide excludes repeats. On no-signal cases alone the false-claim count is 1/10 to 0/10; two false claims still survive across all forty. The saved no-signal V10 example used multiple-testing correction and robustness checks before failing on unseen months; this does not establish p-hacking. The agent's HAC method and grouping differ from canonical replay. The repo preserves per-run summaries and one complete v2 example, not a local independent reproduction of all forty executions. The controlled workflow's comparative benefit remains unmeasured.

REFERENCE SOURCES (for preparation):
[Measured baseline](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/scorecard.json) · [Worked null case](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/outcome.json) · [Evaluation design](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/eval-datasheet.md)

## 6. Where we go next

TIME: 12:15–13:30. Spend one minute and fifteen seconds here. Explain how evaluation will guide the build; the comparison is planned, not a result already achieved.

SAY:
“Next we connect the whole research workflow: upload, investigation, relevant prior work, counted tests and independent validation.”

PAUSE.

“Then the test cases become our evaluation for design choices. For example, does giving the agent relevant prior attempts reduce repeated exploration? Does a clearer evidence format improve which claims survive review? Does a different tool or prompt improve discovery?”

PAUSE.

“We rerun matched cases, holding the model, data and analysis budget fixed apart from the choice being tested. We compare true discoveries, false claims, runtime, cost and review effort. We record the versions so the comparison can be traced.”

PAUSE before closing.

“We use development cases to choose promising changes, then confirm their performance on separate cases. The benchmark lets us decide which design choices earn their place in the product.”

STOP on this slide. All six slides are part of the talk. Use the repository and team guide for technical questions.
PREPARATION DETAIL: Compare fixed statistical code, the existing free agent and the controlled workflow using the same cases and final holdout. Match the model, brief and analysis budgets across the two agent approaches. Measure false claims, useful recovery, cost, runtime, completion failures and review effort. The first integration can use one coding agent with code-enforced stages; additional model roles are design options to test. Mandatory routing and protected product validation remain to be integrated. Separate held-back evaluation seeds protect against tuning to the regression suite. Verify case/run/data identity, known unique candidates and supported executable specifications before treating the scorer as a regression gate. A lower false-claim rate alone would not establish value if useful signals were discarded. For a retrieval/context comparison, freeze the allowed research history and exclude hidden answers, holdout outputs and future evaluation outcomes. If prior tests on the same data inform a new run, the counting scope must cover those tests; a fresh evaluation-run count cannot be combined with unrestricted prior-case memory. Record suite build, prompt/context, schema, model, brief and code versions, changing only the intended design choice. Development cases guide iteration; fresh held-back cases assess the chosen design. Review effort still needs an explicit measurement protocol.

REFERENCE SOURCES (for preparation):
[Current implementation](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/README.md) · [Planned research workflow](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/project-context.md) · [Matched evaluation versions](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/schemas/comparability_key.schema.json)

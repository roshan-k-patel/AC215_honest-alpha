# Honest Alpha — presenter notes

Six slides, targeting 13:30 including one four-minute walkthrough and time for explanation and clicks. Every slide is part of the talk. Detailed methods and exact confidence intervals are in ../demo/TEAM_GUIDE.md.

## 1. Why this research needs a traceable process

TIME: 0:00–1:45. Start with the researcher's decision, then explain why the process matters.

SAY:
“Suppose a researcher has stock characteristics and returns. They want to know whether something such as earnings yield predicts next month's return. A coding agent can write and run the analysis, and explore many possible relationships.”

PAUSE. Define the agent as a model that writes and executes code.

“The difficult part is deciding which findings deserve more research. If an agent tests twenty predictors on the same returns, the best-looking one may be a lucky winner. A report that shows only the winner hides the search that produced it.”

PAUSE before introducing the contribution.

“We are building a workflow that keeps each attempt, carries the search count across runs, raises the evidence hurdle as the search grows, and checks a frozen claim on later months the agent did not use to discover it.”

“For scale, the current two-sided five-percent hurdle is about 1.96 for one test and 3.02 for twenty. That makes the amount of searching visible; it is a guardrail, not a guarantee against every adaptive search strategy.”

BEFORE ADVANCING: The audience should know who uses the system, what they supply, and why a final written answer alone is insufficient.
TRANSITION: “Here is the experience we are building toward.”

PREPARATION: This is the intended product. The current milestone contains working components and a baseline evaluation, rather than a fully enforced research workflow. We have not measured a reduction in review effort yet. The product investigates the researcher's data; synthetic cases evaluate the design of that product.

REFERENCE SOURCES (for preparation):
[Research task and product direction](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/project-context.md)

## 2. From data to a research decision

TIME: 1:45–3:30. Follow one question through the workflow. This is the target experience, not a claim that the entire UI path is connected today.

SAY:
“The researcher supplies stock characteristics and returns, with a hypothesis or an open question.”

“The agent explores earlier months. Later months are kept separate for validation. We call those reserved months the holdout.”

PAUSE. Establish what holdout means before using the term later.

“The agent writes and executes analyses on earlier months. Each proposed claim stays connected to the code and output that produced it. The workflow carries the test count forward, applies a higher hurdle as the search grows, and checks a frozen final claim on reserved later months.”

“The researcher can then decide what to pursue, with the evidence behind both promising signals and rejected ideas.”

PAUSE. Explain the payoff in three parts.

“There are three benefits: less routine analysis, clearer grounds for follow-up, and research that can be reused. When a similar question comes up, we can recover what has already been tried, including failures. Finding no convincing signal can also be a useful result.”

“That is the product goal: an investigation the researcher can delegate, inspect and build on.”

BEFORE ADVANCING: The audience should understand the input, investigation, separate check and intended output.
TRANSITION: “Three design choices support that experience.”

PREPARATION: The user benefits are the connected product's goals, not measured improvements from the current milestone. Confidence means an inspectable process and stronger grounds for follow-up; it does not guarantee a genuine tradable signal. Review effort and avoided duplicate work still need a measurement protocol. Current uploads are validated and split but have no planted-answer key or integrated independent verdict. Free baseline runs save a structured claim and actual commands/outputs. An immutable specification, mandatory counted execution, one final look at protected product holdout and automatic use of prior history are still integration work. The final claim's variable, direction and executable test specification need a validated contract. The statistical service currently supports equal-weight decile long-short tests with no nonempty control set.

REFERENCE SOURCES (for preparation):
[Intended workflow](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/project-context.md) · [Structured claims](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/schemas/claim.schema.json)

## 3. How the research system is organized

TIME: 3:30–5:30. Spend two minutes here. Each choice should have a purpose that a newcomer can explain.

SAY — DATA ACCESS:
“Follow the top row from left to right. We prepare evaluation data with a research brief, training data, reserved months and known answers. The agent receives the training data and brief, writes and executes its analysis, and records its claims. Independent code then checks those claims against the reserved data and answers.”

PAUSE. Describe the diagram aloud from left to right, without relying on pointing. The first arrow gives the agent training data and the brief, not reserved data or answers. The second carries its claims into independent validation. Separate containers enforce that data boundary in the benchmark.

SAY — PRIOR RESEARCH:
“The two components underneath do different jobs. Research memory turns recorded commands, outputs and messages into searchable passages. A search returns an excerpt with its original run and event, so someone can inspect what happened. This can help a later investigation avoid repeating work, though automatic delivery of that context to the agent is still a connection to build.”

SAY — MULTIPLE TESTING:
“The testing ledger has a different job. For the same return panel and team, it carries the number of tests across runs. One new candidate test adds one look; an exact repeat in the same case reuses the saved result and adds none. At a two-sided five-percent level, the hurdle rises from about 1.96 for one test, to 2.39 for three, to 2.81 for ten.”

“That rule makes prior searching visible. It does not by itself guarantee valid inference for every adaptive strategy, so we must test the complete workflow on known-answer cases.”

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
Semantic retrieval finds relevant source passages. It does not compute the exact test count, group approximately overlapping datasets, verify a claim, or automatically feed the next agent. The test ledger and retrieval have different jobs. If earlier tests inform a new investigation, its counting scope must cover them. Evaluation must freeze permitted history and exclude hidden answers, holdout outputs and future outcomes. These controls' comparative benefit has not yet been measured.

REFERENCE SOURCES (for preparation):
[Execution environments](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/compose.yaml) · [Pipeline entry point](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/Makefile) · [Data and mounts](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/data-versions.md) · [Persistent testing rules](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/src/test_interface/test_interface/service.py) · [Source retrieval](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/src/api/api/retrieval.py)

## 4. What we can demonstrate today

TIME: 5:30–10:30. Reserve five minutes for one four-minute walkthrough, explanation and clicks. Use docs/demo/DEMO_SCRIPT.md. The narrated fallback takes 4:08. Present one walkthrough only.

SAY BEFORE OPENING THE APP:
“I will show an actual stock-data upload, a completed real agent investigation, an independent verdict on a separate benchmark case, and a live search of the evidence. These are working components; the UI's analysis button is not connected yet.”

LIVE WALKTHROUGH:
1. Describe the three upload files and the stock-month data. All demo data are synthetic stock data, not a company operating dataset. Submit the files and read the response aloud: five candidate predictors, 9,900 training rows and 4,350 reserved rows. There are 150 stocks and 96 months: 66 training, 29 holdout and one embargo month.
2. Open r-627c724dc1. This is a real OpenHands model run launched from the command line, completed in 56.7 seconds with four executed commands and fourteen events. Show the Python and describe the actual comparison. Explain the positive V3 earnings-yield finding. This user upload does not have an independent validation verdict.
3. Open /evaluation_run.html?id=e-05bdf230aea2#cases, a separate saved benchmark case. State the whole result aloud: no predictor was planted, the agent claimed V10, and it failed the check on reserved months. Do not imply this is validation of the upload's V3 finding.
4. Open /log.html#q. Read the query aloud, click Search, then read the returned source passage and its run/event reference. The checked demo query returns r-627c724dc1 event 14. Explain that source evidence shows what occurred; it is not itself a statistical verdict.

PAUSE at each output. Name what happened and why it matters before switching screens. Use the matching narrated video chapter if a live step stalls. Let the recording's narration speak; do not add captions or repeat the entire walkthrough afterward.

SAY WHEN EXPLAINING RETRIEVAL:
“The run record preserves commands, outputs and messages. Longer records are split into overlapping passages so a search can find a relevant part without returning an entire transcript. The result links back to its source run and event. This helps a researcher recover what happened; it does not judge whether the claim is statistically sound.”

BEFORE ADVANCING: The audience should distinguish live interactions, saved actual execution, the separate benchmark result and future integration.
TRANSITION: “One example cannot tell us whether the design is good. We need cases where we know the answer.”

PREPARATION: The slide screenshot is the actual running upload page, captured October 22 in Chrome Work. Its three counted tests came from separate service calls, not the free baseline's Python; twelve registered runs do not mean twelve new tests. Exact repeated supported requests reused results. The original v2 ingestion recorded fifty runs, 878 events and 2,310 chunks. Current retrieval uses 1,500-character windows with 200-character overlap, text-embedding-3-small with 1,536 dimensions, and pgvector cosine distance. Search returns original passages with run ID, event number and kind. The local benchmark view contains one saved case; the next slide aggregates forty distinct neutral cases. A fresh canonical make run needs authenticated DVC data access. See TEAM_GUIDE.md for setup, secrets handling, test coverage and troubleshooting.

REFERENCE SOURCES (for preparation):
[Pipeline execution](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/make-run.log) · [Query and retrieved context](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/ask-the-log.json) · [Retrieval implementation](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/src/api/api/retrieval.py)

## 5. How we know a design change helps

TIME: 10:30–12:15. Explain how we know the answer before reading the counts. Then connect the result to design decisions.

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

The worked V10 claim survived the agent's own multiple-testing correction and robustness checks before failing on reserved months. That does not prove p-hacking. Its HAC statistic and analysis grouping differ from canonical replay. Case/run/data identity, unique known candidates and executable supported claim specifications need validated scorer contracts before this suite becomes a regression gate. A score increase is meaningful only under a comparable protocol.

REFERENCE SOURCES (for preparation):
[Baseline measurements](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/scorecard.json) · [Evaluation definitions](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/eval-datasheet.md) · [Worked claim](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/outcome.json)

## 6. What we build and test next

TIME: 12:15–13:30. Spend one minute and fifteen seconds here. Close on a concrete build and evaluation plan. Stop on this sixth slide.

SAY:
“First we connect the components into the usable investigation: data upload, agent analysis, counted execution, relevant prior research and independent validation.”

PAUSE.

“Then we use the benchmark to compare the design choices. For example, does giving an agent relevant earlier attempts reduce repeated exploration? Does a clearer evidence format improve its final claims? Which tool restrictions help without preventing useful discoveries?”

“We compare matched cases while holding the model, data and analysis budget fixed apart from the intended change. We record the versions. We use development cases to choose promising designs, and fresh cases to confirm the chosen design.”

PAUSE before the final sentence.

“The aim is a research process that produces useful findings, makes fewer false claims and gives the researcher evidence they can review efficiently.”

PREPARATION: Compare fixed statistical code, the existing free coding agent and the controlled workflow on the same cases and final holdout procedure. Match the agent model, brief and comparable analysis budgets. Track correct recovery, false claims, cost, runtime, completion failures and review effort. Define an explicit review-effort protocol before claiming that outcome improved. The first controlled workflow can use one coding agent with stages enforced by ordinary code; additional roles are design choices to evaluate.

Record the suite build, prompt/context, schema, model, brief, harness and code versions. Freeze allowed prior history and exclude hidden keys, holdout outputs and future results. If same-data history informs a run, the count must cover that history; unrestricted prior-case memory cannot be paired with a fresh independent evaluation-run count. Reserve fresh seeds/cases for final confirmation to avoid repeatedly tuning to the evaluation suite.

MILESTONE Q&A: The official Advanced Practical Data Science rubric calls for a reproducible containerized pipeline, versions and execution evidence, initial retrieval from query to context, a working UI/backend skeleton and shared understanding. Full product integration is subsequent work. Every member should explain the whole repository, the data access boundaries, a component's setup, technical choices, tests and debugging. Use ../demo/TEAM_GUIDE.md and ../demo/RUBRIC_CHECKLIST.md for details. There are no additional backup slides.

REFERENCE SOURCES (for preparation):
[Next workflow](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/project-context.md) · [Comparable runs](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/schemas/comparability_key.schema.json) · [Official Milestone 2 rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/)

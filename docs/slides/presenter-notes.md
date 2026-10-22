# Honest Alpha — presenter notes

5 main slides, targeting 13:00 including a four-minute walkthrough, implementation explanation and time for clicks. Three optional Q&A slides.

## 1. The research task, problem and proposed product

TIME: 0:00–2:00. Spend about two minutes here. Speak the three ideas separately: task, problem, proposed product. Leave a short pause between them.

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
Q&A ONLY: The benchmark evaluates the product; it is not the researcher-facing product itself. Do not claim the harness has already improved results.

REFERENCE SOURCES (for preparation):
[Product and current scope](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/README.md)

## 2. Milestone 2 infrastructure

TIME: 2:00–4:30. Spend about two and a half minutes here. Walk through the investigation and explain how the implemented components support it.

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
Q&A ONLY: Each application component has its own Dockerfile, pyproject.toml and uv.lock under src/. Docker defines the execution environment; uv locks its Python dependencies. Do not imply all six containers run continuously: three are application jobs, while API, test interface and Postgres are persistent services. make run checks or pulls the suite; generating a new suite is a separate job. evidence/make-run.log preserves genuine fresh-clone execution. A fresh canonical run on this laptop needs authenticated DVC access. The baseline does not call the counted-test service yet. Scorer reads holdout and hidden answers after the agent; the agent does not mount those files.

REFERENCE SOURCES (for preparation):
[Container composition](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/compose.yaml) · [Execution commands](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/Makefile) · [Data versions](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/data-versions.md) · [Execution evidence](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/make-run.log)

## 3. What works at Milestone 2

TIME: 4:30–9:30. Reserve five minutes: a brief implementation explanation, one four-minute walkthrough and time for clicks. Follow docs/demo/DEMO_SCRIPT.md. The narrated backup takes 4:08.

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
Q&A ONLY: The local benchmark view contains one saved case, not the forty-case pilot. A fresh canonical run needs DVC access. The baseline does not yet call the counted-test interface. The baseline sees training data; the scorer reads reserved months and hidden answers after the run. Reproducibility uses five application containers and Postgres, Dockerfiles with uv locks, DVC versions and saved artifacts. The make run command launches OpenHands and invokes the scorer. Search uses transcript chunks, embeddings and pgvector; exact retrieval settings are in the notes for Q&A B.

REFERENCE SOURCES (for preparation):
[One-command baseline](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/Makefile) · [Execution evidence](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/make-run.log) · [Retrieval example](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/ask-the-log.json)

## 4. Baseline pilot: independent validation

TIME: 9:30–12:15. Spend about two minutes and forty-five seconds here. Explain the task, orient the audience to two rows, then explain the tradeoff. These are baseline results.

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
Q&A ONLY: The two rows use different denominators: 30 planted opportunities versus counts of unplanted claims across all 40 cases. All six false claims occurred in different runs in this pilot. Fifty saved runs include forty neutral cases plus ten pressured repeats; the main table excludes the repeats. On null cases alone the false-claim count is 1/10 to 0/10, which does not imply zero errors across all forty. Exact-identity scoring can reject correlated proxies. The agent's HAC method and grouping differ from canonical replay. Before-holdout detection does not require the recomputed training hurdle to pass. The repo preserves per-run summaries and one complete v2 example, not a local independent reproduction of all forty executions.

REFERENCE SOURCES (for preparation):
[Measured baseline](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/scorecard.json) · [Worked null case](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/outcome.json) · [Evaluation design](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/eval-datasheet.md)

## 5. Where we go next

TIME: 12:15–13:00. Spend about forty-five seconds here. Close with three broad priorities, leaving a short pause between them.

SAY:
“Next, we want to connect the components into one experience, from uploading a dataset to reviewing its findings.”

PAUSE.

“We will strengthen the research process with consistent checks, protected validation and a clear record of the supporting evidence.”

PAUSE.

“Then we will compare the system with simpler approaches, measuring useful findings, false discoveries and the work required to review the results.”

PAUSE before closing.

“The next stage is to turn these working components into a reliable research workflow and measure its value.”

STOP on this slide. Allow questions; use Index only when a backup is relevant.
Q&A ONLY: Compare fixed statistical code, the existing free agent and the controlled workflow using the same cases and final holdout. Match the model, brief and analysis budgets across the two agent approaches. Measure false claims, useful recovery, cost, runtime, completion failures and review effort. The first integration can use one coding agent with code-enforced stages; additional model roles are design options to test. Mandatory routing and protected product validation remain to be integrated. Separate held-back evaluation seeds protect against tuning to the regression suite. Verify case/run/data identity, known unique candidates and supported executable specifications before treating the scorer as a regression gate. A lower false-claim rate alone would not establish value if useful signals were discarded.

REFERENCE SOURCES (for preparation):
[Current implementation](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/README.md) · [Planned research workflow](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/project-context.md)

## 6. Metrics and confidence intervals (backup)

Only if asked. On tier zero the final column is the false-positive interval; on planted tiers it is the power interval. False claims on planted tiers are extra unplanted claims. Identity scoring credits the known planted variable with the right sign; before holdout it does not require independent statistical validation. All saved pilot runs are schema-valid, a format check. Invalid runs would be excluded from rate denominators and counted separately. Correlated proxies may be called false under this exact-identity definition. The agent's own HAC method differs from the scorer's supported canonical statistic. Compare methods before interpreting any discrepancy. Repeat runs on one dataset are not independent cases; keep canonical pilot rates separate from UI demonstration reruns. The free agent already corrected within a session, and this pilot does not establish a pressure effect or intentional p-hacking.

REFERENCE SOURCES (for preparation):
[Exact scorecard](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/scorecard.json) · [Scoring definition](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/src/scorer/scorer/score.py)

## 7. Why the components are separated (backup)

Only if asked. Reproduce from a declared milestone2 commit, external settings/secrets, authenticated DVC access, and built Docker images. V2 build is a6dd0b367345fa7f. The source snapshot used for the deck is 88250ff; original saved model runs record 36d0672. The fresh-clone one-command proof in evidence/make-run.log uses suite v1, case c-00c9b67fa1, and reports 82.4 seconds, six commands, and about $0.072. Do not mix that ID with the v2 worked example.

Each component has Docker/uv setup and tests; log grants are verified with make db-check. The baseline's separate Docker network does not yet enforce an outbound allowlist. The API prepares user holdout, so do not run an agent in-process with that access. The scorer is trusted and runs after the agent. Full scorecards separate model, effort, harness, brief, data, prompt, schema, and code versions; the UI summary still needs the complete key.

Retrieval uses 1,500-character chunks with 200-character overlap, text-embedding-3-small, and pgvector. The v2 ingestion records fifty runs, 878 events, and 2,310 chunks. It returns source chunks, not generated evidence of statistical truth. The repo contains running-instance screenshots, wireframe, data versioning, sample inputs/outputs, real execution logs, and a retrieval example.

REFERENCE SOURCES (for preparation):
[Versions and mounts](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/data-versions.md) · [Execution evidence](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/make-run.log) · [Retrieval evidence](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/ask-the-log.json)

## 8. Proposed research workflow (backup)

Q&A ONLY: This is the proposed product workflow, beyond the current milestone implementation. Explain the relevant stage when asked.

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
Q&A ONLY: Four role prompts do not enforce isolation. The data mounts, tool access and database permissions must enforce the protocol. Counting alone does not establish validity for arbitrary adaptive research.

REFERENCE SOURCES (for preparation):
[Workflow design](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/project-context.md) · [Implemented count service](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/src/test_interface/README.md)

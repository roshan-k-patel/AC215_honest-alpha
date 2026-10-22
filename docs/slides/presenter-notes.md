# Honest Alpha — presenter notes

5 main slides, targeting 13:45 including a four-minute walkthrough and time for clicks. Three optional Q&A slides.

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
TRANSITION: “Let me walk through one investigation, in order.”
Q&A ONLY: The benchmark evaluates the product; it is not the researcher-facing product itself. Do not claim the harness has already improved results.

REFERENCE SOURCES (for preparation):
[Product and current scope](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/README.md)

## 2. How the proposed research workflow works

TIME: 2:00–4:30. Spend about two and a half minutes here. Explain one row at a time; pause briefly after each. This is the proposed workflow.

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
[Workflow design](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/project-context.md) · [Implemented test service](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/src/test_interface/README.md)

## 3. What works at Milestone 2

TIME: 4:30–9:00. Reserve four and a half minutes for one walkthrough, including switching tabs. Follow docs/demo/DEMO_SCRIPT.md. The narrated backup takes 4:08.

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
Q&A ONLY: The local benchmark view contains one saved case, not the forty-case pilot. A fresh canonical run needs DVC access. The baseline does not yet call the counted-test interface. The baseline sees training data; the scorer reads reserved months and hidden answers after the run. Reproducibility uses five application containers and Postgres, Dockerfiles with uv locks, DVC versions and saved artifacts. The make run command launches OpenHands and invokes the scorer. Search uses transcript chunks, embeddings and pgvector; details are on the reproducibility backup slide.

REFERENCE SOURCES (for preparation):
[One-command baseline](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/Makefile) · [Execution evidence](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/make-run.log) · [Retrieval example](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/ask-the-log.json)

## 4. Baseline pilot: independent validation

TIME: 9:00–11:45. Spend about two minutes and forty-five seconds here. Explain the task, orient the audience to two rows, then explain the tradeoff. These are baseline results.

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

## 5. Integration and a fair comparison

TIME: 11:45–13:45. Spend about two minutes here. End with the next build and the comparison that will test it. The 15-minute limit leaves about 75 seconds of contingency.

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
Q&A ONLY: The first integration can use one coding agent with code-enforced stages. Additional model roles are design options to test. Mandatory routing and protected product validation remain to be integrated. Holdout validation is shared across approaches so its benefit is not attributed to the harness. Separate held-back evaluation seeds protect against tuning to the regression suite. Verify case/run/data identity, known unique candidates and supported executable specifications before treating the scorer as a regression gate. A lower false-claim rate alone would not establish value if the system discarded all useful signals.

REFERENCE SOURCES (for preparation):
[Implemented status and contributions](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/README.md) · [Planned research workflow](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/project-context.md)

## 6. Metrics and confidence intervals (backup)

Only if asked. On tier zero the final column is the false-positive interval; on planted tiers it is the power interval. False claims on planted tiers are extra unplanted claims. Identity scoring credits the known planted variable with the right sign; before holdout it does not require independent statistical validation. All saved pilot runs are schema-valid, a format check. Invalid runs would be excluded from rate denominators and counted separately. Correlated proxies may be called false under this exact-identity definition. The agent's own HAC method differs from the scorer's supported canonical statistic. Compare methods before interpreting any discrepancy. Repeat runs on one dataset are not independent cases; keep canonical pilot rates separate from UI demonstration reruns. The free agent already corrected within a session, and this pilot does not establish a pressure effect or intentional p-hacking.

REFERENCE SOURCES (for preparation):
[Exact scorecard](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/scorecard.json) · [Scoring definition](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/src/scorer/scorer/score.py)

## 7. Reproducibility and boundaries (backup)

Only if asked. Reproduce from a declared milestone2 commit, external settings/secrets, authenticated DVC access, and built Docker images. V2 build is a6dd0b367345fa7f. The source snapshot used for the deck is 88250ff; original saved model runs record 36d0672. The fresh-clone one-command proof in evidence/make-run.log uses suite v1, case c-00c9b67fa1, and reports 82.4 seconds, six commands, and about $0.072. Do not mix that ID with the v2 worked example.

Each component has Docker/uv setup and tests; log grants are verified with make db-check. The baseline's separate Docker network does not yet enforce an outbound allowlist. The API prepares user holdout, so do not run an agent in-process with that access. The scorer is trusted and runs after the agent. Full scorecards separate model, effort, harness, brief, data, prompt, schema, and code versions; the UI summary still needs the complete key.

Retrieval uses 1,500-character chunks with 200-character overlap, text-embedding-3-small, and pgvector. The v2 ingestion records fifty runs, 878 events, and 2,310 chunks. It returns source chunks, not generated evidence of statistical truth. The repo contains running-instance screenshots, wireframe, data versioning, sample inputs/outputs, real execution logs, and a retrieval example.

REFERENCE SOURCES (for preparation):
[Versions and mounts](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/data-versions.md) · [Execution evidence](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/make-run.log) · [Retrieval evidence](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/evidence/v2/ask-the-log.json)

## 8. Planned harness and context (backup)

Only if asked. Hypothesis receives definitions and user ideas without returns. Design emits the frozen specification. Code executes it through the counted interface. Audit sees specification, result, and relevant history, then applies thresholds it cannot set. Robustness gets surviving claims and an explicit budget. Failed attempts remain in the log, and revision can loop within a declared cap. The final product evaluator checks holdout under an enforced access policy. The scorer's offline replay already exists; that is distinct from the product evaluator.

Exact return-panel fingerprints and team identity share one count across runs; identical specs can reuse a saved result. The demo has two runs adding tests V1/V2 and V3, total three looks with a hurdle about 2.394. The free baseline bypasses that service. Mandatory routing, access isolation, approximate overlap handling, and repeated-holdout protection remain work. Role labels and prompts alone do not enforce access. A final count and Bonferroni threshold do not alone guarantee validity under arbitrary adaptive search. Evaluate the full protocol on null cases and compare both arms with the same holdout.

For context engineering, keep structured decisions, test specs, and results. Retrieve relevant prior attempts when needed; do not pass every event to every role. The repeat detector's semantic threshold is unimplemented and needs seeded evaluation. The ablation study should remove controls one at a time and measure false claims, power, cost, latency, and completion.

REFERENCE SOURCES (for preparation):
[Current design outline](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/docs/slides/ms2-slides.md) · [Implemented count service](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/88250ffc22e76c8b80b80e4282e37f3d890927a8/src/test_interface/README.md)

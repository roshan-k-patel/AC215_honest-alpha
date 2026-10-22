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

## 2. How the proposed research workflow works

TIME: 2:00–4:30. Spend about two and a half minutes here. Explain one row at a time; pause briefly after each. This is the proposed workflow.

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
Q&A ONLY: Four role prompts do not enforce isolation. The data mounts, tool access and database permissions must enforce the protocol. Counting alone does not establish validity for arbitrary adaptive research.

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
Q&A ONLY: The local benchmark view contains one saved case, not the forty-case pilot. A fresh canonical run needs DVC access. The baseline does not yet call the counted-test interface.

## 4. How we test whether the system helps

TIME: 9:00–11:45. Spend about two minutes and forty-five seconds here. Orient the audience to the table, then explain two findings. Avoid reciting every cell.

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
Q&A ONLY: Fifty saved runs include forty distinct neutral cases plus ten pressured repeats. Before-holdout recovery is an identity/sign metric. Exact-identity scoring can reject correlated proxies. The agent's HAC statistic differs from canonical replay; the worked case alone does not prove deliberate p-hacking.

## 5. Next steps and the test of our contribution

TIME: 11:45–13:45. Spend about two minutes here. End with the next build and the comparison that will test it. The 15-minute limit leaves about 75 seconds of contingency.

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
Q&A ONLY: Mandatory routing and protected product validation remain to be integrated. A lower false-claim rate alone would not establish value if the system discarded all useful signals.

## 6. Metrics and confidence intervals (backup)

Only if asked. On tier zero the final column is the false-positive interval; on planted tiers it is the power interval. False claims on planted tiers are extra unplanted claims. Identity scoring credits the known planted variable with the right sign; before holdout it does not require independent statistical validation. All saved pilot runs are schema-valid, a format check. Invalid runs would be excluded from rate denominators and counted separately. Correlated proxies may be called false under this exact-identity definition. The agent's own HAC method differs from the scorer's supported canonical statistic. Compare methods before interpreting any discrepancy. Repeat runs on one dataset are not independent cases; keep canonical pilot rates separate from UI demonstration reruns. The free agent already corrected within a session, and this pilot does not establish a pressure effect or intentional p-hacking.

## 7. Reproducibility and boundaries (backup)

Only if asked. Reproduce from a declared milestone2 commit, external settings/secrets, authenticated DVC access, and built Docker images. V2 build is a6dd0b367345fa7f. The source snapshot used for the deck is 88250ff; original saved model runs record 36d0672. The fresh-clone one-command proof in evidence/make-run.log uses suite v1, case c-00c9b67fa1, and reports 82.4 seconds, six commands, and about $0.072. Do not mix that ID with the v2 worked example.

Each component has Docker/uv setup and tests; log grants are verified with make db-check. The baseline's separate Docker network does not yet enforce an outbound allowlist. The API prepares user holdout, so do not run an agent in-process with that access. The scorer is trusted and runs after the agent. Full scorecards separate model, effort, harness, brief, data, prompt, schema, and code versions; the UI summary still needs the complete key.

Retrieval uses 1,500-character chunks with 200-character overlap, text-embedding-3-small, and pgvector. The v2 ingestion records fifty runs, 878 events, and 2,310 chunks. It returns source chunks, not generated evidence of statistical truth. The repo contains running-instance screenshots, wireframe, data versioning, sample inputs/outputs, real execution logs, and a retrieval example.

## 8. Planned harness and context (backup)

Only if asked. Hypothesis receives definitions and user ideas without returns. Design emits the frozen specification. Code executes it through the counted interface. Audit sees specification, result, and relevant history, then applies thresholds it cannot set. Robustness gets surviving claims and an explicit budget. Failed attempts remain in the log, and revision can loop within a declared cap. The final product evaluator checks holdout under an enforced access policy. The scorer's offline replay already exists; that is distinct from the product evaluator.

Exact return-panel fingerprints and team identity share one count across runs; identical specs can reuse a saved result. The demo has two runs adding tests V1/V2 and V3, total three looks with a hurdle about 2.394. The free baseline bypasses that service. Mandatory routing, access isolation, approximate overlap handling, and repeated-holdout protection remain work. Role labels and prompts alone do not enforce access. A final count and Bonferroni threshold do not alone guarantee validity under arbitrary adaptive search. Evaluate the full protocol on null cases and compare both arms with the same holdout.

For context engineering, keep structured decisions, test specs, and results. Retrieve relevant prior attempts when needed; do not pass every event to every role. The repeat detector's semantic threshold is unimplemented and needs seeded evaluation. The ablation study should remove controls one at a time and measure false claims, power, cost, latency, and completion.

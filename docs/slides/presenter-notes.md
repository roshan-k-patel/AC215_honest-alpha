# Honest Alpha — presenter notes

5 main slides, targeting 11–13 minutes including a four-minute walkthrough. Three optional Q&A slides.

## 1. The research task, problem and proposed product

Target 1½ minutes. Assume the audience has never heard of the project. Begin with the person and the task. A financial researcher has a table with one row per company and month. Columns describe company characteristics, and the outcome is the following month's return. They want to investigate whether a characteristic contains useful predictive information. They can supply a hypothesis, such as whether company growth predicts returns, or ask the agent to develop hypotheses.

A coding agent is a language model that writes and runs analysis code. It can investigate many specifications quickly. If we examine only the strongest result and lose the history of unsuccessful attempts, chance patterns can look like discoveries. This is the motivation, not a claim that all observed baseline behavior is deliberate p-hacking.

The product we intend to build is a controlled investigation that returns findings with the executed tests and research record. By controlled we mean software rules about data access, when a test is specified, how attempts are recorded, and how final claims are checked. The benchmark is a separate instrument for evaluating whether those rules help. We have built the baseline and evaluation foundations; the full controlled workflow is still planned. State the research question in ordinary language before introducing any component names. The desired user value is a smaller, evidence-backed set of claims to assess, rather than more generated prose.

## 2. How the proposed research workflow works

Target 2 minutes. Explain one investigation in order and read its purpose out loud, so the audience does not need the table or an architecture drawing. These are the proposed product rules, not a claim that the connected harness is already implemented.

First the preparation code validates the company-month table, makes an earlier training split, and reserves later months. Training data is the portion the agent may investigate. Holdout data is the portion reserved for independent validation. The upload path already performs the split. In a benchmark case we also have hidden planted answers, which real uploads do not have.

Second the hypothesis and design roles propose a candidate and emit a frozen specification: variable, expected sign and supported statistical method. Third ordinary code executes the requested test through the counted interface. It writes the request and result to a persistent log, and applies the declared testing policy. The service and its append-only database role already work separately. The baseline does not use them yet.

Fourth the audit role sees the specification, result and relevant prior attempts, while robustness receives a surviving claim and an explicit budget. Relevant evidence is retrieved when needed; we do not give every role all tool outputs. A failed or revised attempt stays in the record. Finally a protected validation step checks surviving claims on reserved months and produces a concise memo with the executed evidence and the rejected attempts.

The harness is the coordinator and access-control code around the model. Four role prompts by themselves are not isolation. Container mounts, tool access and database permissions must enforce the intended restrictions. A count-based correction also does not by itself establish validity for arbitrary adaptive research or repeated holdout access. This is why the complete process needs evaluation on known null cases and signals. Explain the statistical boundaries first; reserve container details for the next slide or Q&A.

## 3. What works at Milestone 2

Target about 4 minutes, with a little extra time for clicks. Follow docs/demo/DEMO_SCRIPT.md and the four-minute spoken recording. Describe every action, returned result and interpretation aloud, so someone who cannot see the screen can follow. Complete the agent run before the presentation. Keep the counter and infrastructure for Q&A.

0:00–1:09: Explain that the input is synthetic stock data, one stock per month, with characteristics and next-month returns. Select panel.csv, dictionary.csv and hypotheses.yaml, then submit. Explain five candidates, 9,900 training rows and 4,350 reserved holdout rows. Define holdout as later data kept aside for an independent check. Already stored on a repeated upload is expected.

1:09–2:29: Open completed real run r-627c724dc1. Say that the model is launched from the command line because the analysis button is not connected yet. Explain its 56.7 seconds and four commands. Open the actual Python from the controls page. Describe the monthly high-versus-low stock comparisons and size check. Then explain the V3 earnings-yield claim and positive direction. This uploaded-data finding has no independent holdout verdict.

2:29–2:59: Open /evaluation_run.html?id=e-05bdf230aea2#cases. This is a separate saved benchmark execution. Explain what a planted relationship means, then say the full result aloud: none planted, V10 claimed, fails holdout. The local page contains one saved case, not the forty-case pilot. Its practice label reflects the suite not being registered here; original build and artifacts are preserved.

2:59–3:47: At /log.html#q, read the question aloud in ordinary language: which runs claimed earnings yield, V three, and what analysis did they run? Click Search, then explain a relevant returned passage, run reference and event number. The checked query returns r-627c724dc1 event 14. Explain that passages from transcripts are indexed by meaning and retrieved from the stored history. Ranking can vary; use the returned result.

3:47–4:08: Return to the deck. Name the four working stages and say that connecting them into the controlled analysis workflow is the next step. If a step stalls, switch to the corresponding chapter of the labelled spoken recording. Keep the local MP4 available. For Q&A, make run needs authenticated DVC access for a new canonical benchmark; the genuine saved execution log remains in evidence/make-run.log. The baseline does not call the separate counted-test service yet.

## 4. How we test whether the system helps

Target 2½ minutes. Explain why the benchmark exists. On a real uploaded dataset we do not know every true predictor, so an impressive report cannot by itself tell us whether the system is reliable. We make datasets with controlled known answers: some contain no planted predictor, and others contain a predictor of known identity, sign and strength. Those hidden answers let ordinary scoring code count false claims and useful recoveries without a person judging a large volume of generated prose.

The suite has forty distinct datasets, ten in each condition. Predictor definitions are real; returns are currently simulated and signals are planted. The fifty saved runs include forty neutral runs plus ten repeated null cases under a pressured brief, not fifty independent datasets. The main table uses the neutral baseline.

Define the terms before reading the results. A false claim names an unplanted predictor. Power is the fraction of planted variables claimed with the correct sign. Before holdout this definition does not require independently validated significance. After holdout only claims passing the supported canonical directional test remain. Exact-identity scoring may call correlated proxies false. It is a specified evaluation, not a universal guarantee of statistical validity.

The baseline claims a false predictor in one of ten null cases. Holdout validation removes it. Stronger, weaker and weakest signal recovery falls from 100/90/60 percent to 70/80/50 percent. Five true detections are lost, from twenty-five to twenty. Extra false claims on the two stronger tiers fall from five of twenty runs to two. With ten cases per tier the intervals are wide: zero of ten null false claims still permits a 95% upper bound near 31%. The pressured brief gives the same null decisions here.

Use the worked null case to make the result concrete. The canonical scorer reports training t 3.635 and holdout t −0.1146, so the claimed relationship fails validation. The agent's own HAC t was 4.114, a different method from the canonical replay. It applied Holm correction, so this example is not proof of deliberate p-hacking or that counting would have rejected it. These results measure the baseline and holdout, not a demonstrated benefit of the planned harness.

## 5. Next steps and the test of our contribution

Target 1–1½ minutes. Return to the researcher rather than ending on a container list. The goal is a concise, inspectable set of findings that deserves further investigation. We must establish that value empirically. A system that rejects everything would have no false claims but no useful discoveries, so false-claim rate and detection power must be read together.

The remaining build is the orchestrator, enforced data and tool permissions, mandatory counted execution, protected final validation, evidence memo and upload-to-analysis integration. The four planned model roles are hypothesis, design, audit and robustness. Ordinary code controls the order, context, execution and thresholds. The separate test service and offline scorer already work, but the mandatory product route and protected evaluator remain to be integrated.

Compare the same model, cases and brief through the baseline and controlled workflow. Apply the same holdout check to both. That keeps holdout validation itself from masquerading as a harness improvement. Measure false claims and signal recovery, along with cost, latency and completion failures. Remove controls one at a time in ablations to find which ones help. Counting and correction alone do not establish validity under arbitrary adaptive research or repeated holdout use.

Routine hardening remains around scorer identity/specification validation, changed upload metadata and complete UI comparison keys. Mention contributions briefly. Every member should be able to explain the full project, run a component, and discuss the technical choices. Main navigation ends here; the three Q&A slides contain exact metrics, reproducibility boundaries and planned role context. Total target is 11–13 minutes including the demonstration.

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

# MS4 presentation and rehearsal script

Open [slides.html](slides.html); arrow keys/space navigate, N shows notes. Total planned time: **15 minutes**. One coherent presentation, no implementation work split among teammates. Keep the live application configured before the meeting. The deterministic default is a clearly labeled fallback.

## 1. Research findings with a test history — 0:45

“A researcher can find apparent return predictors by trying enough tests. Honest Alpha makes that search visible and applies explicit statistical rules. Our output is a finding with a history of the evidence behind it.”

## 2. User, input and output — 0:45

“The user supplies a monthly firm panel and candidate definitions. We prepare research and reserved samples, run a controlled investigation, then show findings and provenance. A reserved holdout is not the same as a validated finding.”

## 3. Real product demonstration — 2:30

Use the live overlay and a private provider key configured before presenting. Open localhost:18770, choose the synthetic sample, prepare it, show research/embargo/holdout months and prior looks, then launch. Open Pipeline, Research record, and Run details. Show candidate dispositions and the test ledger. Point out the model name and recorded cost. The verified real browser run is `r-d65474a02eda`: 17 seconds, one finding, four real model calls, $0.0031852, eleven repeated statistical calls that correctly added zero new looks to the pre-existing family. No holdout evaluation occurred.

If the provider is unavailable, use the saved [live receipt](evidence/live-browser-run.json) and the explicitly labeled deterministic mode; do not present a saved run or fixed response as a new live model result.

## 4. Architecture — 1:15

“The frontend ships with FastAPI. The API validates uploads and publishes an atomic job. The worker receives metadata and writes artifacts, but has no data mount or database credentials. It requests statistics over MCP. The test service owns computation and durable PostgreSQL counting.” Explain the two Docker networks and named-volume persistence. The service mounts prepared research and holdout files but restricts requests to allowed months; do not claim a physically separate holdout vault.

## 5. Seven-stage method and MCP — 1:15

“Hypothesis, design, execution, audit, robustness, conditional elimination, claim. Models propose structured research decisions; code applies caps and thresholds. The standard MCP client discovers tools, reads policy, requests counted tests, and verifies the final family count. The statistical method and backward-elimination rule are unchanged.” Explain repeated versus new looks, and return-panel-plus-team counting across uploaded-data runs.

## 6. Failure handling — 1:15

“A repeated launch request returns its original run. A queued live job pins its model. An interrupted worker preserves evidence and marks the result invalid; it does not replay possibly counted work. A missing final count or failed ledger write stops the claim. Records created only by the statistical ledger are not mislabeled active investigations.” Show the failure tests if asked. Distinguish unit/in-process fault injection from full container chaos testing.

## 7. Our contribution — 1:00

“The model, LiteLLM, MCP SDK, FastAPI, PostgreSQL and Docker are dependencies. Our contribution is the constrained research sequence, externally counted tests and family hurdle, linked evidence, failure behavior, and evaluation of what those controls buy and cost. We did not train a new model.” Keep OpenHands baselines separate from custom-harness results.

## 8. Software verification — 1:15

“349 backend tests pass with real PostgreSQL integration. Every package exceeds its own 50% coverage gate; observed coverage is 82.60–95.51%. Three browser/system tests cover upload, launch, visible evidence views, error recovery and restart persistence. CI builds and tests on every push and pull request. Paid calls are separate, preserved evidence.” Open the final successful Actions run. Coverage is evidence of executed statements, not proof of scientific validity.

## 9. Frozen real-model study — 1:15

“We ran GPT-4.1-mini through OpenRouter and the production MCP test service. Confirmation used 24 fresh cases across null, copied-signal, overlapping-signal and regime-change conditions: three arms, 72 primary runs, plus 18 repeats. There are four independent seed blocks, not 24 independent random draws. Two pilot batches are separate. The first pilot abstained because anonymous definitions could not support an economic hypothesis; we fixed the definitions before confirmation and retained those records.” Total study: 126 attempts, 412 calls, $0.277741 recorded usage. The browser run is additional.

## 10. Results and tradeoffs — 1:45

“With the conditional stage, false-claim cases were 3/24 in both audit arms, versus 8/24 with it disabled. Genuine variables retained were 24/32 for current, 26/32 for the wording variant, and 32/32 without conditional testing. The two-variable difference between audit arms is entirely one current-arm hypothesis-schema failure, before audit. All 23 completed paired claim sets matched. We do not claim the wording improved detection.”

“At correlation .99, neither conditional arm kept both genuine predictors in any of four overlap cases. It also sometimes selected the copy instead of the planted source. Later marginal replication did not solve that attribution ambiguity. Later checks did expose the regime break.” State the small sample and broad uncertainty; report the failed run in denominators rather than retrying it away.

## 11. Interpretation and decision — 1:15

“Keep the current audit prompt. The useful changes are externally verified execution, stronger failure handling, candidate-level attrition, and explicit high-overlap attribution warnings. Conditional rejection is not proof of zero effect; a retained association is not a separately identified cause. The 18 repeated pairs had identical claim sets in this small sample, which does not make the model deterministic.” The registered MS3 comparison remains separate and inconclusive; do not replace it with this targeted study.

## 12. Delivery and boundary — 0:45

“The local product, live model path, MCP integration, design documentation, CI, tests and evaluation records are ready to inspect. Canvas submission and the presentation are separate actions. A governed user-facing holdout action, real-market confirmation, and MS5 cloud operations remain future work.”

## Review aids and appendix

Use the [three saved demo cases](demo-cases.md) within the existing demo/failure discussion time, not as three extra minutes. The [primary figure](figures/primary-tradeoff.png) supports slide 10; the [correlation breakdown](figures/correlation-breakdown.png) is available for questions. The [full Q&A appendix](qa.md) covers interfaces, accounting, statistical limitations and contribution. [Findings and decisions](findings.md) is the reviewer entry point.

## Questions to prepare for

**Did the harness improve accuracy?** Conditional testing reduced copied-variable claims in this targeted sample but lost genuine signals. This is not universal superiority. The new audit wording is not promoted.

**What happened to the failed run?** The model returned a schema-shaped object instead of the required hypotheses object twice. Validation stopped the run before statistics; it remains a failure in the study. No silent parser coercion or extra retries were used to improve the score.

**Does holdout replication identify the correct source?** No. A copied signal can replicate because it remains correlated with the source. Our later check is descriptive marginal replication, not the production scorer or proof of causal identity.

**Why keep a high-overlap finding?** The existing method can retain a representative predictive association. We now explicitly state that its independent effect is unresolved rather than overstating the result. The decision threshold has not been relaxed.

**Is the model in control of counting?** No. Test computation, durable logging, repeats, caps and the final hurdle are enforced by the service and code. The model cannot generate a statistic directly into the final claim.

**Is this a major redesign?** No. The seven stages, statistics, model roles, schemas and research-family approach remain. MCP connects the already-existing services; the extra settings tool and evidence diagnostics are incremental.

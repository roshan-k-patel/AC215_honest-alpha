# MS4 presentation and rehearsal script

Open [slides.html](slides.html) in a browser. Arrow keys/space navigate; `N` toggles speaker notes. Total planned speaking time: 15 minutes, including a two-minute demo. One coherent narrative; no implementation task split between teammates.

## 1. Honest Alpha — 0:45

“A quantitative researcher can find many apparent return predictors by trying enough tests. Our product records that search and makes the statistical rules explicit. The question is which findings deserve further investigation, not which trades to execute.”

## 2. Researcher workflow — 1:00

“Input is a firm-by-month panel, next-month returns and candidate variables, with optional definitions and hypotheses. Preparation checks and splits the data. The output is a finding with the tests and decisions that produced it. Reserving later data is not the same as validating a finding.”

## 3. Working product demo — 2:00

Run `make ms4-up` before presenting. Open localhost:18770. Select the synthetic sample; prepare it; point out the research/embargo/holdout split and prior looks; start the deterministic investigation; open Pipeline and Research record; show the counted tests and export. Say explicitly that the model responses in this repeatable demonstration are deterministic while statistics and persistence are real. Show the separate live smoke as proof of actual provider integration. If the network fails, use the saved screenshot and live receipt without presenting them as a newly completed run.

## 4. Deployment architecture — 1:15

“The frontend ships in the API container. Upload preparation and test computation are separate responsibilities. The worker sees metadata and output, not a mounted data panel or database credentials. The test service owns the data-facing computation and the PostgreSQL ledger. One command builds and starts all of this.”

## 5. Counted research — 1:15

“Hypothesis, design, test, audit, robustness, conditional decision, final claim. The model supplies structured proposals; the service supplies statistics; code applies the thresholds. Research-family accounting follows a return panel and team across runs. Repeated identical tests and distinct new tests have different accounting. Restarting does not erase history.”

## 6. Failure and recovery — 1:00

“An HTTP retry returns the same run ID. A crashed worker never silently replays a possibly counted job. We preserve partial artifacts and display interrupted status. A database record used internally by the test counter now merges into the public investigation instead of becoming a duplicate run with missing tests.”

## 7. Registered evaluation — 1:30

“The registered suite has 280 fresh cases, distinct from the cases used to select settings. For Opus on correlated-padding cases, false claims were 11/40 free, 1/40 prompted and 7/40 harness. The registered harness/free comparison is inconclusive: p=.125 and a difference interval spanning zero. Keep the prompted comparator and keep models separate.”

## 8. Detection and cost — 1:00

“On single-planted cases, all-signal detection is 111/120, 89/120 and 94/120. Costs are $0.098, $0.110 and $0.068 per case. Removing claims can improve a false-claim metric while harming detection. These are separate outcomes and the UI should not hide the tradeoff.”

## 9. Conditional-stage diagnostic — 1:15

“In response to the feedback, we froze a synthetic grid before execution: nulls, copies, overlapping genuine signals and a later regime change; four correlations; 20 seeds per cell. Production statistic functions, no model calls. This isolates the statistical component. It is not a new full-pipeline confirmation.”

## 10. What the diagnostic reveals — 1:30

“At correlation .6, copied false claims fall from 20/20 to 1/20 with genuine signal retained in all 20. At .99, genuine detection falls to 5/20 in the copy mechanism, and neither pair survives together in the two-genuine-signal mechanism. Conditional rejection means insufficient incremental evidence in this sample, not proof a signal has no structural effect. Independent later confirmation can expose instability but also loses power.”

## 11. Software verification — 1:15

“341 tests pass with real PostgreSQL integration, including append-only permissions and cross-connection visibility. Coverage ranges from 82.60% to 95.51%; each package has its own 50% gate. Browser tests cover the real upload/queue/statistics/history flow and restart persistence. CI builds and repeats these checks on pushes and pull requests without model secrets.”

## 12. Scope and next evidence — 1:15

“MS4 delivers a reproducible local product and a more honest evaluation. The local UI does not automatically run holdout scoring, and our results do not establish universal harness superiority. Next: a fresh full-pipeline overlap evaluation, grouped-signal alternatives evaluated without tuning on the test set, and MS5 cloud/auth/distributed deployment.”

## Questions to prepare for

**Does the harness win?** Not universally. The registered primary comparison is inconclusive; prompted rules performed well on the false-claim metric; detection and cost differ. Show denominators and uncertainty.

**Is this just a mocked app?** The default demo mocks model role replies only. Preparation, statistics, HTTP services, PostgreSQL and saved artifacts are real. The separate live smoke used gpt-4.1-mini, completed with 11 test rows and about $0.0032 usage. It is only a wiring check.

**Can the model access holdout data?** The worker has no data mount; it can ask the test interface for allowed tests. The service rejects holdout requests. The test service itself mounts prepared data, so do not claim a separate physical holdout vault.

**What if the user retries or the worker crashes?** Request IDs are durable and idempotent. A started job with no completion receipt is marked interrupted on worker restart; its partial evidence and counted tests remain. A new investigation does not reset the research family.

**Why do real signals disappear?** High correlation leaves little residual variation. The component diagnostic uses a fixed hurdle and does not run the entire backward-elimination pipeline; it establishes a power/identifiability concern, not a whole-system accuracy number.

**Why not automatically validate on holdout?** The scorer is separate, and repeated access must be governed. The local product currently labels validation as not run; implementing the governed confirmation workflow is future work.

**What does coverage measure?** Executed Python statements in each backend package. It does not prove scientific correctness or cover browser behavior; known-answer statistical tests, real database tests and browser system tests provide additional evidence.

**Is MCP implemented?** The current test interface includes an MCP surface and tests. The MS4 Docker network keeps it local. We do not claim general arbitrary-code test execution.

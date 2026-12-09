# The Evidence Story: MS4 presenter script

**13:25 planned presentation, including a two-minute demo.** Slides 14–17 are Q&A only. Notes are also embedded in the PowerPoint.

## Before screen sharing

- Open https://honest-alpha-api-545275608783.us-central1.run.app/#new and enter the operator code privately.
- Keep saved run `#run/r-898be5602aff` and the screenshot on slide 3 ready.
- Backup if the sample upload is slow: prepared dataset `#dataset/df33aabb4111952acaf8d951769f66e6257fab8fed9dc363056e91c451eb53f2` has 0 counted looks and its own data family, so it can be launched once. Checked December 9, 9:30 a.m. ET. Don't use it for rehearsal, or it won't be fresh for the meeting.
- Open https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/48311286404 and `tests/e2e/workflow.spec.cjs`.
- One presenter drives the browser. If a step stalls for more than 20 seconds, switch to the saved evidence. Do not exceed the two-minute walkthrough.
- Every teammate should review Coverage-and-QA.md. Do not say multi-node or automatic cloud release has been demonstrated.

## Who presents what

Every teammate should be able to answer a question on any section; Patrick can direct repo-level questions to anyone. Fill in the owners and rehearse the handoffs once.

| Block | Slides | Time | Owner |
|---|---|---|---|
| Problem, product and live demo | 1–4 | 0:00–4:15 | ____ |
| Harness, request flow, GCP and tests | 5–8 | 4:15–8:40 | ____ |
| Benchmark, results, next sweep and close | 9–13 | 8:40–13:25 | ____ |

## Close with one question for Patrick

Slide 13 ends with this question, so his answer shapes the MS5 plan: *"For a hosted-model harness, what should count as the MS5 retraining and validation gate? Would a versioned synthetic benchmark with preset thresholds for invalid runs, false claims and genuine-signal retention, run automatically on any model or prompt change, satisfy it?"*

## 1. What makes a finding worth trusting?

**0:00–0:30**

0:00–0:30. Imagine a quant analyst bringing a promising predictor to the investment committee. The first question is simple: how many ideas did you try before this one looked good? Today we will show the product we built to make that answer inspectable.

## 2. The winning result hides the search

**0:30–1:25**

0:30–1:25. A researcher tries profitability, changes a date window, then tries a different sort. A result finally clears the usual threshold. Without the search history, the reviewer sees only the winner.

This is a deliberately simple illustration: twenty independent null tests, each with a 5% false-positive probability, give about a 64% chance of at least one false positive. Real financial tests are correlated, so this is a teaching example, not our measured error rate.

The product value is a defensible research record: what was proposed, what was tested, what was rejected, and what happened on reserved months.

Sources: Illustration: 1 − 0.95^20 = 0.6415; independence assumed; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md

## 3. The product makes the evidence inspectable

**1:25–2:15**

1:25–2:15. The user uploads a monthly firm panel with candidate predictors and next-month returns. They can add definitions and hypotheses. Preparation shows a chronological research and holdout split.

The redesigned report puts the candidate on the left, its statistical evidence in the center, and the decision beside it. This lets a reviewer ask why this candidate survived without reading an entire model transcript.

If asked about the "stub model" text in the screenshot: the public demo uses fixed model replies, labelled `stub`; the statistics, ledger and holdout are real. The library preserves prior investigations. Loading, failure, empty and inconclusive states are explicit. The output supports further research; an association is not a causal claim or a trading recommendation.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/api/api/static/workspace.js; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md

## 4. Watch one investigation become an audit trail

**2:15–4:15**

2:15–4:15. Open the public HTTPS link. Enter the operator code privately before screen sharing. Start with a fresh synthetic sample. Show preparation and the date split, launch, then trace one retained candidate to its statistic, family count and stage decision.

Explain immediately: this deployed demonstration uses fixed model replies with real preparation, statistics, PostgreSQL and Kubernetes. It demonstrates integration, not model quality.

Freeze the finding and evaluate reserved months. Show the separate receipt and closed family. If the run takes over 20 seconds, open saved run r-898be5602aff. Never reopen an already consumed sample as a fresh experiment.

At 3:45 switch to GitHub Actions and the workflow.spec.cjs acceptance test. Point to ledger/export equality and frozen-claim preservation. The same interaction is automated. At 4:15 advance even if a browser step was skipped.

Sources: https://honest-alpha-api-545275608783.us-central1.run.app/#new; https://honest-alpha-api-545275608783.us-central1.run.app/#run/r-898be5602aff; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/tests/e2e/workflow.spec.cjs; https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/48311286404

## 5. The model proposes and our services enforce

**4:15–5:20**

4:15–5:20. The model chooses hypotheses and test designs, reviews evidence, and chooses bounded follow-up checks. Code fixes the stage order and limits, validates schemas, computes the statistic outside the model, and decides eligibility for a final claim.

Why agentic? Candidate ideas and follow-up choices depend on context and previous evidence. A known fixed test list can be scripted. We use model judgment where the search is open-ended, while keeping accounting and statistical execution deterministic.

We use vendor models through an API. We have not fine-tuned them. OpenHands is a reference harness in earlier comparisons, not our deployed orchestrator. MCP is the protocol to our test tools, not a model.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/harness/pipeline.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md

## 6. A result must cross a durable boundary

**5:20–6:25**

5:20–6:25. Upload validation creates research and reserved data, plus metadata for the worker. The API publishes a metadata-only job and returns 202 with a run ID. The browser polls it.

The worker discovers the MCP tools and submits an explicit test. The test service records a new look before returning the statistic. An identical canonical test reuses the stored result. A repeated launch request returns the original run ID.

The worker has no raw-data mount or PostgreSQL credentials. The API owns the one-shot holdout reservation. Once reserved data is opened, the whole exact return-panel/team family closes. Failed evaluation consumes access rather than allowing repeated peeking.

The prepared volume holds both splits; research-month restrictions are enforced by the service. This is a trusted service boundary, not a claim of a physically isolated data vault.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/holdout.md

## 7. The shared research record runs on GCP

**6:25–7:40**

6:25–7:40. Follow the request from left to right. Cloud Run terminates HTTPS and proxies through Direct VPC egress to an internal GKE load balancer. The API serves the UI and publishes the queue item. One worker runs the harness and calls the test service over MCP. PostgreSQL holds the ledger.

The prepared data, run artifacts and database have persistent volumes. Pod replacement preserves evidence. Network boundaries prevent the worker from directly reaching the database.

Why cloud? The team shares one service and one record that persists beyond a laptop process. Kubernetes gives us service discovery, probes, replacement and controlled rollouts.

Be precise: all four workloads currently run on one node. We verified one-to-two-to-one API replicas and consistent receipts, on that node. Multi-node storage and scheduling remain open. The public deployment uses fixed model replies; the external model endpoint is used only in live mode.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/https-gateway/README.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/kubernetes/README.md; GKE read-only inspection, 2026-12-09: one Ready node, four healthy workload pods

## 8. We test the promises users depend on

**7:40–8:40**

7:40–8:40. Unit tests check schemas, statistics and failure states. PostgreSQL integration tests check durable shared counts, permissions and concurrent holdout reservations. Browser system tests drive upload through holdout under Compose and Kubernetes.

The latest targeted rerun passed all 44 receipt-integrity tests. They inject bad receipts after a test commits: the run must stop without a claim, without replaying the test, and without erasing the committed count.

GitHub Actions builds and runs fatal-error lint plus tests on push and pull request. The submitted baseline recorded 86.22% aggregate backend coverage against the course minimum of 50%; our configured gate is 70%. That is a historical exact-run measure, not a freshly recomputed total.

The release job is written for main and requires cloud configuration. A milestone4 push runs validation; it does not automatically redeploy the live GKE app.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/.github/workflows/ms4.yml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/tests/test_receipt_integrity.py; https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/47234956821; https://harvard-iacs.github.io/2026-AC215/milestone4/

## 9. A benchmark needs known answers

**8:40–9:35**

8:40–9:35. On user uploads we do not know the truth. For evaluation, the generator creates cases with known planted effects and keeps the answer key away from discovery. That lets us measure false claims and missed real predictors separately.

The established suite has tiers zero through six: no signal, three signal strengths, one real signal beside a correlated copy, and two genuine correlated signals at two strengths. The final two tiers are exploratory and have a documented sanity-label collision.

The seven-factor sweep is different: it varies direction rule, conditional check, audit wording, hypothesis budget, reasoning effort, audit visibility and whether a reason is required. Seven stages, seven settings and seven tiers should not be conflated.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_dev.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_twin.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-experiment-log.md

## 10. Fewer false claims came with missed signals

**9:35–10:40**

9:35–10:40. This is a newer live-model experiment using GPT-4.1-mini through OpenRouter, not the fixed-response public demo. We compare two evidence-audit arms that differ in whether the conditional check runs.

Across the same 24 cases, cases with a false claim fell from eight to three. Genuine planted predictors retained fell from 32 to 26 of 32. Both arms produced 24 valid claims. These are two different denominators: cases on the left, individual predictors on the right.

The sample has only four shared seed blocks and six scenario cells. Treat this as descriptive evidence on these cases, not independent replication or a universal performance estimate. The current shipped-audit arm separately had one schema failure among 24 attempts; it is not hidden in this cleaner ablation.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-records.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; Original experiment commit e0acc462b1fc6e70a63922bdf58c60abe3eb31da, 2026-12-02 UTC

## 11. The failures tell us what to test next

**10:40–11:35**

10:40–11:35. Looking only at the aggregate would miss the important failure modes. In the check-on arm, three of eight copy cases still produced a false claim. Those copies can also replicate marginally on later data, so a holdout pass does not establish unique attribution.

For genuinely overlapping predictors, the procedure retained 12 of 16. It lost four real contributors. For regime change, it retained all eight research-period predictors, but none passed the later-data check.

That later check was descriptive marginal replication, not the production holdout scorer. These results justify better attribution and shift tests. They do not justify claiming guaranteed error control or guaranteed investment performance.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/analyze_results.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md

## 12. The next sweep should target those failures

**11:35–12:35**

11:35–12:35. The repository already has seven tiers numbered zero through six. I interpret the suggestion about tiers seven and eight as two additional stress tests, which would make nine tiers total. If the intent was eight total, launch tier seven first.

Proposed tier seven takes the observed regime-change mechanism into a versioned suite. Proposed tier eight expands the search opportunity with many correlated null candidates and repeat-run pressure. The latter challenges both search discipline and the family accounting boundary.

Use existing correlated-pair tiers to tune attribution. Vary hypothesis budget and conditional policy first, then audit wording. Compare with a free agent given the same rules in prose. The old larger confirmation showed that a disciplined baseline can beat our frozen design on padding cases.

Freeze data, scoring and promotion criteria before the next run. Keep development and confirmation seeds separate, preserve invalid attempts and repeats, and report false claims, detection, validity and resource cost. Repair the existing twin-tier sanity-label collision before treating it as confirmation evidence.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_twin.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-confirmation-plan.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/evidence/ms3/confirm/analysis.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/Next-Sweep.md

## 13. MS4 turns the method into a working product

**12:35–13:25**

12:35–13:25. We now have an upload-to-evidence product, a custom MCP harness, a durable ledger and one-shot validation, automated tests, and shared HTTPS access to GKE. The architecture connects every one of those choices to the user’s need to inspect a result.

The written MS4 criteria emphasize local integration, design documentation, CI and testing. We have also deployed on GKE. Patrick’s requested multi-node demonstration and a verified automatic cloud release remain explicit gaps, not accomplishments we should imply.

The next research step is a frozen enhanced sweep targeting copies, genuine overlap and changing regimes. The next infrastructure step is storage and scheduling across nodes, followed by the same acceptance checks.

Close: the question we started with was what makes a finding worth trusting. Our contribution is that the person judging the finding can see how it was earned. Then ask the question on the slide about the MS5 validation gate, and invite questions.

Sources: https://harvard-iacs.github.io/2026-AC215/milestone4/; https://notes.wisprflow.ai/shared/z7-evVRU2wUpRb9uenCq2BBg2_aEH5FHGoIbNO-lXsw; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/Coverage-and-QA.md

## 14. Appendix: the interface evolved around the decision

**Q&A only**

Use this slide for the MS4 wireframe requirement. The upload/preparation/investigation/review flow persists. The new design prioritizes candidate-level evidence, visible dispositions and separate validation instead of making the reader scan run statistics.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/images/wireframe-screens-1-2.png; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/ui-redesign.md

## 15. Appendix: API contracts and code ownership

**Q&A only**

Point to /docs for the full OpenAPI specification. The frontend is static HTML/CSS/JS packaged in the FastAPI image. The API owns validation and queue publication; the worker owns research orchestration; the test service owns computation and counting; the scorer owns planted-truth evaluation.

Local startup: make ms4-up. Browser http://127.0.0.1:18770 and API docs /docs. Docker Compose is the runtime prerequisite; deterministic mode requires no provider credentials.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/README.md

## 16. Appendix: the strongest baseline deserves airtime

**Q&A only**

This prevents a selective success story. On 40 padding cases with the recorded Opus model, the frozen design made 7 false claims, the free agent 11, and the disciplined free agent 1. The preregistered primary comparison against the free agent was not confirmed: exact McNemar p=.125.

The disciplined-baseline comparison is secondary and unadjusted. Model labels are the identifiers in the archived experiment records. Do not blend this study with the newer GPT-4.1-mini six-cell experiment or treat them as one pooled estimate.

This is why the next sweep includes an instructed baseline and why our product claim emphasizes externally enforced accounting and inspectable evidence, rather than unconditional model-quality superiority.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/evidence/ms3/confirm/analysis.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-confirmation-plan.md

## 17. Appendix: claims we can and cannot make

**Q&A only**

The ledger enforces accounting for service-visible tests within the exact return-panel/team family. It does not establish a theorem of validity for arbitrary adaptive searches or external data access.

Holdout is a frozen marginal replication check. A correlated copy may pass. A failed conditional check is not proof of zero effect, and the elimination procedure can retain a final survivor on its marginal association.

One GKE node is current fact. Multiple pods on that node do not establish multi-node resilience. CI validation has successful runs; deploy-on-main is configured code and needs a verified cloud release before we call it operational.

The public deployment is demo mode. Keys are private and absent from slides. Fixed model replies are integration evidence, not live-model performance.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/holdout.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/.github/workflows/ms4.yml


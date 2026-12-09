# The Evidence Story: MS4 presenter script

**14:00 planned presentation, including a two-minute demo, leaving one minute of the 15-minute slot.** Slides 15–16 are Q&A only. Notes are also embedded in the PowerPoint.

## Before screen sharing

- Open https://honest-alpha-api-545275608783.us-central1.run.app/#new and enter the operator code privately.
- Keep saved run `#run/r-898be5602aff` open in a second tab.
- Backup if the sample upload is slow: prepared dataset `#dataset/df33aabb4111952acaf8d951769f66e6257fab8fed9dc363056e91c451eb53f2` has 0 counted looks and its own data family, so it can be launched once. Checked December 9, 9:30 a.m. ET. Don't use it for rehearsal, or it won't be fresh for the meeting.
- Open https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/48311286404 and `tests/e2e/workflow.spec.cjs`.
- One presenter drives the browser. If a step stalls for more than 20 seconds, switch to the saved run. Keep the walkthrough to two minutes.
- Every teammate should review Coverage-and-QA.md. Present multi-node placement and automatic release as the MS5 plan.

## Who presents what

Every teammate should be able to answer a question on any section; Patrick can direct repo-level questions to anyone. Fill in the owners and rehearse the handoffs once.

| Block | Slides | Time | Owner |
|---|---|---|---|
| Problem, product and live demo | 1–4 | 0:00–4:15 | ____ |
| Harness, request flow, GCP and tests | 5–8 | 4:15–8:40 | ____ |
| Benchmark, W&B study, results, next sweep and close | 9–14 | 8:40–14:00 | ____ |

## Close with one question for Patrick

Slide 14 ends with this question, so his answer shapes the MS5 plan: *"For a hosted-model harness, what should count as the MS5 retraining and validation gate? Would a versioned synthetic benchmark with preset thresholds for invalid runs, false claims and genuine-signal retention, run automatically on any model or prompt change, satisfy it?"*

## 1. What makes a finding worth trusting?

**0:00–0:30**

0:00–0:30. Imagine a quant analyst bringing a promising predictor to the investment committee. The first question is simple: how many ideas did you try before this one looked good? Today we will show the product we built to make that answer inspectable.

Sources: Cover artwork: src/api/api/static/art/observatory.webp

## 2. The winning result hides the search

**0:30–1:25**

0:30–1:25. A researcher tries profitability, changes a date window, then tries a different sort. A result finally clears the usual threshold. Without the search history, the reviewer sees only the winner.

Run twenty independent tests of predictors with no real effect at a 5% threshold, and there is a 64% chance that at least one looks significant. Search alone manufactures winners.

Honest Alpha delivers the record that answers this: what was proposed, what was tested, what was rejected, and what happened on reserved months.

Sources: 1 − 0.95^20 = 0.6415; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md

## 3. The product makes the evidence inspectable

**1:25–2:15**

1:25–2:15. The researcher uploads a monthly firm panel with candidate predictors and next-month returns, and can add definitions and hypotheses. Preparation shows the chronological split between research and reserved months.

The report puts the candidate on the left, its statistical evidence in the center, and the decision beside it. A reviewer sees why this candidate survived without reading a model transcript.

The library keeps every prior investigation. Loading, failure, empty and inconclusive states are all explicit in the interface.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/api/api/static/workspace.js; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md

## 4. Watch one investigation become an audit trail

**2:15–4:15**

2:15–4:15. Open the HTTPS link and enter the operator code before screen sharing. Start with a fresh synthetic sample, show preparation and the date split, launch, then trace one retained candidate to its statistic, family count and stage decision.

The demo uses fixed model replies with real preparation, MCP statistics, the PostgreSQL ledger and holdout on GKE.

Freeze the finding and evaluate the reserved months. Show the separate receipt and the closed family. If the run takes over 20 seconds, open saved run r-898be5602aff. If the upload is slow, launch prepared dataset #dataset/df33aabb4111 directly.

At 3:45 switch to GitHub Actions and the workflow.spec.cjs acceptance test. Point to ledger/export equality and frozen-claim preservation: the same interaction runs automatically. At 4:15 advance.

Sources: https://honest-alpha-api-545275608783.us-central1.run.app/#new; https://honest-alpha-api-545275608783.us-central1.run.app/#run/r-898be5602aff; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/tests/e2e/workflow.spec.cjs; https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/48311286404

## 5. The model proposes and our services enforce

**4:15–5:20**

4:15–5:20. The model chooses hypotheses and test designs, reviews evidence, and picks bounded follow-up checks. Code fixes the stage order and limits, validates schemas, computes every statistic outside the model, and decides eligibility for a final claim.

Why agentic? Candidate ideas and follow-ups depend on context and earlier evidence, which a fixed test list cannot capture. Model judgment drives the open-ended search; deterministic services own the accounting and the statistics.

We call vendor models through an API and built our own orchestrator around them. MCP is the protocol between the harness and our test tools.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/harness/pipeline.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md

## 6. A result must cross a durable boundary

**5:20–6:25**

5:20–6:25. Upload validation creates the research and reserved splits plus metadata for the worker. The API publishes a metadata-only job and returns 202 with a run ID, which the browser polls.

The worker discovers the MCP tools and submits an explicit test. The test service records a new look before it returns the statistic. An identical test reuses the stored result, and a repeated launch request returns the original run ID.

The worker has no raw-data mount and no PostgreSQL credentials. The API owns the one-shot holdout reservation: once reserved data is opened, the whole return-panel family closes, and a failed evaluation still consumes that access.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/holdout.md

## 7. The shared research record runs on GCP

**6:25–7:40**

6:25–7:40. Follow the request left to right. Cloud Run terminates HTTPS and forwards through Direct VPC egress to an internal GKE load balancer. The API serves the UI and publishes the queue item. The worker runs the harness and calls the test service over MCP. PostgreSQL holds the ledger.

Prepared data, run artifacts and the database sit on persistent volumes, so replacing a pod preserves the evidence. Network policy keeps the worker away from the database.

Why cloud? The team shares one service and one research record that outlives any laptop. Kubernetes gives us service discovery, health probes, pod replacement and controlled rollouts.

We scaled the API from one replica to two and back on one GKE node. Every replica returned the same holdout receipt and 11 counted looks. Multi-node placement is the next step.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/https-gateway/README.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/kubernetes/README.md; GKE inspection, 2026-12-09: four healthy workload pods

## 8. We test the promises users depend on

**7:40–8:40**

7:40–8:40. Unit tests cover schemas, statistics and failure states. PostgreSQL integration tests cover durable shared counts, permissions and concurrent holdout reservations. Browser system tests drive upload through holdout under both Compose and Kubernetes.

The 44 receipt-integrity tests inject bad receipts after a test commits. The run must stop without a claim, without replaying the test, and without erasing the committed count. All 44 pass.

GitHub Actions builds, lints and runs every suite on each push and pull request. The submitted build reached 86.22% backend line coverage; CI enforces 70% per package, and MS4 requires 50%.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/.github/workflows/ms4.yml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/tests/test_receipt_integrity.py; https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/47234956821; https://harvard-iacs.github.io/2026-AC215/milestone4/

## 9. A benchmark needs known answers

**8:40–9:50**

8:40–9:50. User uploads have no answer key, so we evaluate on generated cases with planted effects. Every tier comes from our suite spec files and plants a known answer among ten candidate predictors. The scorer holds the key and the agent never sees it, so we measure false claims and missed predictors separately.

Walk the table top to bottom. Tier zero has nothing to find. Tiers one to three plant one real signal at falling strength. Tier four adds a correlated copy of the real signal. Tiers five and six plant two genuine signals that are correlated with each other. Tiers seven and eight are next: a real effect that fades or reverses after the research period, and a much larger search with many correlated null candidates and repeated runs.

Our seven-factor sweep varies the harness itself: direction rule, conditional check, audit wording, hypothesis budget, reasoning effort, audit visibility and whether a reason is required.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_dev.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_twin.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-experiment-log.md

## 10. The settings study explains which controls mattered

**9:50–10:35**

9:50–10:35. Patrick asked to see the W&B evidence directly. Earlier development experiments selected ten hypotheses and conditional re-testing. We froze that design before this exploratory screen of seven settings, 32 configurations and 60 practice datasets.

Two effects stand out: ten ideas versus five increased genuine-signal retention by 33.5 percentage points, and conditional re-testing reduced copy claims by 25 points. A separate held-out comparison also favored re-testing: 35% to 17.5%, p = 0.039.

The screen explains the controls we had already chosen and informs the next iteration. The next slide revisits re-testing with a newer model.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-experiment-log.md; https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/4bpube9e; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/evidence/ms3/confirm/analysis.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-confirmation-plan.md#2-what-is-frozen-and-why-the-screen-comes-after; The held-out p = 0.039 is a secondary, unadjusted comparison against counting-only. The seven-factor screen is exploratory.

## 11. Conditional checks cut false claims from 8 to 3

**10:35–11:40**

10:35–11:40. This is a live-model experiment with GPT-4.1-mini through OpenRouter. The two evidence-audit arms differ only in whether the conditional check runs.

On the same 24 cases, cases with a false claim fell from eight to three, and genuine planted predictors retained went from 32 to 26 of 32. Every run in both arms produced a valid claim.

In this sample, false-claim cases fell by more than half. These 24 cases share four seed blocks, so this is a descriptive comparison. The next slide shows where the six lost predictors come from.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-records.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; Original experiment commit e0acc462b1fc6e70a63922bdf58c60abe3eb31da, 2026-12-02 UTC

## 12. The failures tell us what to test next

**11:40–12:35**

11:40–12:35. The aggregate hides the failure modes. With the check on, three of eight copy cases still produced a false claim, and a correlated copy can replicate on later data too.

For genuinely overlapping predictors, the procedure kept 12 of 16. Under regime change it kept all eight research-period predictors, and none held up in the later period.

These three failure modes define the next round: sharper attribution between correlated predictors and explicit tests for regime shifts.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/analyze_results.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md

## 13. The next sweep targets those failures

**12:35–13:10**

12:35–13:10. Tiers seven and eight from the benchmark slide turn the regime-change and search-size failures into versioned tests.

Tune on the existing correlated-pair tiers: hypothesis budget and conditional policy first, then audit wording. Compare against a free agent given the same rules in prose.

Freeze data, scoring and promotion criteria before the confirmation run. Keep development and confirmation seeds separate, keep every invalid attempt and repeat, and report false claims, detection, validity and cost.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_twin.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-confirmation-plan.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/evidence/ms3/confirm/analysis.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/Next-Sweep.md

## 14. Since MS3: each piece of feedback has an answer

**13:10–14:00**

13:10–14:00. Close the loop on MS3. Patrick asked for clearer statistics, the W&B results, harder copy and overlap cases, checks on later periods, evidence in the frontend, and CI. The middle column shows where each answer lives: intervals and denominators throughout, the settings study on slide 10, the failure breakdown on slide 12, the one-shot holdout, the new report, and the automated tests.

For MS5: multi-node storage and placement, automatic release on merge to main, and the tier 7–8 sweep with a frozen confirmation run.

Close: we started by asking what makes a finding worth trusting. Our answer is that the person judging it can see exactly how it was earned.

Then ask the question on the slide: would a versioned synthetic benchmark with preset thresholds for invalid runs, false claims and genuine-signal retention, run automatically on every model or prompt change, satisfy the MS5 validation requirement? Then invite questions.

Sources: https://harvard-iacs.github.io/2026-AC215/milestone4/; https://notes.wisprflow.ai/shared/z7-evVRU2wUpRb9uenCq2BBg2_aEH5FHGoIbNO-lXsw; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/Coverage-and-QA.md

## 15. Appendix: the interface evolved around the decision

**Q&A only**

Use this slide for the wireframe requirement. The upload, preparation, investigation and review flow from MS1 and MS2 carried through; the new design puts candidate-level evidence, visible decisions and separate validation first.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/images/wireframe-screens-1-2.png; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/ui-redesign.md

## 16. Appendix: API contracts and code ownership

**Q&A only**

Point to /docs for the full OpenAPI specification. The frontend is static HTML/CSS/JS packaged in the FastAPI image. The API owns validation and queue publication; the worker owns research orchestration; the test service owns computation and counting; the scorer owns planted-truth evaluation.

Local startup: make ms4-up. Browser http://127.0.0.1:18770 and API docs /docs. Docker Compose is the runtime prerequisite; deterministic mode requires no provider credentials.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/README.md

# The Evidence Story: MS4 presenter script

**14:00 planned presentation, all inside the slides, leaving one minute of the 15-minute slot.** Slides 19–20 are Q&A only.

Each slide has **What to cover** (3–5 high-level bullets), then a **Verbatim transcript** in paragraphs, then **Sources**. The PowerPoint contains the same structure. The transcript starts with the main point, explains the visible slide and connects it to the next step. The expanded main transcript is about 2,050 words. Target 14–15 minutes at roughly 145–150 words per minute, and rehearse once with pauses and slide transitions. The timestamps below are pacing targets.

## Before the meeting

- There is no live demo. Slides 4–8 walk through a real saved investigation with screenshots from the deployed app, then the CI run that repeats it.
- Optional, for Q&A only: keep https://honest-alpha-api-545275608783.us-central1.run.app/#run/r-898be5602aff open in a background tab. Browse only; don't launch anything.
- Every teammate should review Coverage-and-QA.md. Present multi-node placement and automatic release as the MS5 plan.

## Who presents what

Every teammate should be able to answer a question on any section; Patrick can direct repo-level questions to anyone. Fill in the owners and rehearse the handoffs once.

| Speaker | Block | Slides | Time | Name |
|---|---|---|---|---|
| Speaker 1 | Problem, product and screenshot walkthrough | 1–8 | 0:00–4:15 | ____ |
| Speaker 2 | Harness, request flow, GCP and tests | 9–12 | 4:15–8:40 | ____ |
| Speaker 3 | Benchmark, W&B study, results, next sweep and close | 13–18 | 8:40–14:00 | ____ |

The script hands over with "[Speaker 2]" and "[Speaker 3]"; say the teammate's name there.

## Close with one question for Patrick

Slide 18 ends with this question, so his answer shapes the MS5 plan: *"For a hosted-model harness, what should count as the MS5 retraining and validation gate? Would a versioned synthetic benchmark with preset thresholds for invalid runs, false claims and genuine-signal retention, run automatically on any model or prompt change, satisfy it?"*

## 1. What makes a finding worth trusting?

**0:00–0:30 · Speaker 1**

**What to cover**

- Introduce Honest Alpha and the team.
- Frame the problem: a promising result can hide a long search.
- Promise an inspectable record of how the finding was earned.

**Verbatim transcript**

Hi, we're Saul, Roshan and Brandon. This is Honest Alpha.

Imagine a researcher brings you a stock predictor that looks impressive. Before trusting it, you would want to know how many other ideas they tried.

Honest Alpha is a research agent that keeps that history attached to its findings. We'll show the product, how we enforce its research rules, and what our experiments taught us.

**Sources**

Cover artwork: src/api/api/static/art/observatory.webp

## 2. The winning result hides the search

**0:30–1:25 · Speaker 1**

**What to cover**

- Repeated testing creates apparent winners even when nothing is real.
- Explain the 64% example and its independence assumption.
- Connect the hidden search to the quantitative researcher’s decision.
- Motivate recording every attempt, especially in automated research.

**Verbatim transcript**

A winning result can be misleading when we cannot see the search behind it.

The squares represent twenty independent tests of predictors with no real effect. With a five percent cutoff for each test, there is about a sixty-four percent chance that at least one looks significant. The highlighted square is the apparent winner. Reporting only that result hides the other attempts that helped produce it.

An agent can search through ideas quickly, which makes that accounting especially important. Our user is a quantitative researcher deciding which findings deserve further investigation. They need to see the result in the context of the whole search. That is the problem our product addresses. Without the denominator, a reviewer cannot tell whether the result appeared on the first attempt or after many unsuccessful variations.

**Sources**

1 − 0.95^20 = 0.6415; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md

## 3. The product makes the evidence inspectable

**1:25–2:15 · Speaker 1**

**What to cover**

- Orient the audience: candidate on the left, evidence in the middle, decision on the right.
- Explain how the original upload-and-report wireframe evolved around the reviewer’s decision.
- Explain the input and the research record the user receives.
- Connect the example’s result to its eleven counted tests and separate holdout check.
- Identify fixed model replies in this deployment, with real statistics and persistence.

**Verbatim transcript**

The product gives a researcher the evidence needed to review a finding. We evolved the original upload-and-report wireframe around the reviewer’s decision: the candidate, its evidence and what happened on reserved data.

They upload monthly company data with candidate predictors and next-month returns. This report shows what comes back. On the left is the candidate, earnings yield. The middle shows the statistical evidence from research and from the reserved months. On the right are the validation decision and the search count: eleven tests went into this investigation.

The reviewer can see both why the candidate passed and how much searching preceded it. In this deployed example, the model's replies are fixed for repeatability. Data preparation, statistics, the ledger and holdout evaluation are real. The next screenshots follow this saved investigation through the application.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/api/api/static/workspace.js; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md

## 4. Step 1: the reserved months are locked first

**2:15–2:35 · Speaker 1**

**What to cover**

- Reserve the final evaluation data before research begins.
- Point out the 66 research months, one-month gap and 29 reserved months.
- Explain why later data must stay outside the research loop.

**Verbatim transcript**

We first set aside data for an independent final check. This screen shows sixty-six research months, a one-month gap and twenty-nine reserved months. Research uses only the earlier period. Keeping the later months outside that loop gives us a way to test the frozen finding on data it did not use to develop.

**Sources**

https://honest-alpha-api-545275608783.us-central1.run.app/#dataset/df33aabb4111952acaf8d951769f66e6257fab8fed9dc363056e91c451eb53f2

## 5. Step 2: every test is counted, and the bar rises

**2:35–3:05 · Speaker 1**

**What to cover**

- Show that every test has a row in the ledger.
- Explain why the passing threshold rises as the search grows.
- Use V5 to show how accounting changes a decision.

**Verbatim transcript**

The ledger makes the size of the search affect the decision. Each test gets a row, and the passing threshold rises from 1.96 to about 2.84 across these eleven tests.

Look at V5 at test eight. Its statistic is 2.71, above the usual 1.96 cutoff but below the current threshold of 2.73. This particular test therefore fails. Recording the search changes what we accept as evidence.

**Sources**

https://honest-alpha-api-545275608783.us-central1.run.app/#ledger/r-2525d8561266

## 6. Step 3: every candidate's fate is on the record

**3:05–3:30 · Speaker 1**

**What to cover**

- Show where each candidate stopped and why.
- Explain the contribution check using V3 and V5.
- Connect the evidence trail to a reviewer’s question about rejected candidates.

**Verbatim transcript**

This view explains each candidate's outcome. V1, V2 and V4 did not clear the counted-test threshold. V3 survived the additional contribution check, while V5 failed when we accounted for V3.

That check asks whether a candidate adds information beyond another finding. A reviewer can trace both accepted and rejected candidates to the evidence behind the decision.

**Sources**

https://honest-alpha-api-545275608783.us-central1.run.app/#run/r-898be5602aff

## 7. Step 4: the reserved months are opened once

**3:30–3:55 · Speaker 1**

**What to cover**

- Freeze the finding before opening the reserved months.
- Read the separate validation result: 2.17 versus a 1.645 threshold.
- Explain one-time access and closure of the research family.

**Verbatim transcript**

Now we test the frozen finding on the reserved months. Earnings yield scores 2.17 against the specified 1.645 threshold, so it passes this check.

The app saves a separate validation receipt and closes the research family. Further investigations on that family are refused. That prevents us from using the final check as another round of research feedback.

**Sources**

https://honest-alpha-api-545275608783.us-central1.run.app/#run/r-898be5602aff; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/holdout.md

## 8. CI repeats this walkthrough on every push

**3:55–4:15 · Speaker 1**

**What to cover**

- Show the successful Compose and Kubernetes CI jobs.
- Explain that the browser test repeats the user workflow automatically.
- Highlight evidence consistency and persistence through restart.

**Verbatim transcript**

The workflow also runs automatically. These green jobs build and test the application in Docker Compose and Kubernetes on every push and pull request.

The browser test checks the ledger, frozen claim and family closure, then restarts the services to check persistence. That turns the walkthrough into a repeatable acceptance test. Next, we'll explain the architecture behind it.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/48330943163; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/tests/e2e/workflow.spec.cjs; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/.github/workflows/ms4.yml

## 9. The model proposes and our services enforce

**4:15–5:20 · Speaker 2**

**What to cover**

- Explain the division of responsibility between model judgment and enforced rules.
- Walk through propose, specify, measure and challenge.
- Define MCP and the saved test receipts in plain language.
- State what we built and why an agent is useful.

**Verbatim transcript**

The core design lets the model make research choices while our services enforce the rules.

Follow the four steps. The model proposes a hypothesis and gives a reason for testing it. It specifies the test before seeing the result. Our statistical service computes that result, and the model can then choose bounded follow-up checks. MCP is the protocol used to call those tools.

The two panels show the division of responsibility. The model chooses which ideas deserve attention. Code owns the test count, the rising hurdle and the checks on saved evidence before publication. A request to be careful in a prompt cannot itself enforce a test budget or verify a statistic. Those responsibilities belong to the services.

Our contribution is the harness that coordinates and constrains this process. An agent is useful because hypotheses and follow-ups depend on context and earlier evidence. Those choices remain flexible while the accounting rules stay under software control.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/harness/pipeline.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md

## 10. Every test enters the record before its result returns

**5:20–6:25 · Speaker 2**

**What to cover**

- Explain why recording must happen before the result returns.
- Follow the browser, API, worker, test service and database sequence.
- Distinguish a new test from an exact repeat.
- Connect service permissions and holdout closure to enforcement.

**Verbatim transcript**

The research rules matter only if the system can enforce them. This diagram shows the order that prevents a disappointing test from disappearing.

The browser uploads the data. The API prepares it, queues a job and returns a run identifier. The worker asks the statistical service for a test. Before returning the answer, that service commits the counted attempt to PostgreSQL, our durable ledger.

That ordering means the model receives the result only after the attempt is on the record. An exact repeat reuses the saved answer without adding another look. Returning a run identifier also lets the browser track a long investigation without holding one HTTP request open until all the research finishes.

The worker has no raw-data mount or database credentials. The API separately controls access to the holdout and closes the research family after reservation. Each service has a specific responsibility that supports the research policy.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/holdout.md

## 11. The shared research record runs on GCP

**6:25–7:40 · Speaker 2**

**What to cover**

- Explain the cloud’s value: one shared, persistent research record.
- Trace HTTPS through Cloud Run into the GKE workloads.
- Explain Kubernetes service discovery, health checks and pod replacement.
- State the demonstrated scope: API replicas scaled on one node with consistent receipts.
- Mention local reproduction and multi-node work as the next step.

**Verbatim transcript**

We deployed the system so the team can share one research record that outlives any individual laptop.

Start at the left of the diagram. Cloud Run provides the normal HTTPS link and forwards privately into GKE, Google's managed Kubernetes. Inside are the API and UI, the investigation worker, the statistical test service and PostgreSQL.

Kubernetes handles service discovery, health checks and pod replacement. Persistent volumes keep the data and saved evidence when a pod is replaced. Cloud Run is the front door. The investigation worker and evidence store remain in Kubernetes, so the diagram shows where the actual work happens.

We tested scaling the API from one replica to two and back. Both replicas returned the same holdout receipt and eleven counted tests. That demonstrates consistent access to the record on our current single node. Multi-node placement remains the next step. For local reproduction, the application also starts with the single command make ms4-up.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/https-gateway/README.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/kubernetes/README.md; GKE inspection, 2026-12-09: four healthy workload pods

## 12. We test the promises users depend on

**7:40–8:40 · Speaker 2**

**What to cover**

- Organize tests around promises the user relies on.
- Cover retries, receipt integrity, holdout races and restart persistence.
- State CI build, lint, test and coverage checks.
- Separate software correctness from research quality.

**Verbatim transcript**

Our tests focus on failures that would make the research record unreliable.

Read the table as promises to the user. A retry should not create a second investigation. Invalid test receipts should not become published evidence. Competing requests should not reopen reserved months. A restart should not erase the record.

We test those behaviors at several levels, including forty-four receipt-integrity tests, real PostgreSQL integration and browser acceptance tests. Every push and pull request runs builds, lint and automated tests. The submitted build recorded 86.22 percent backend line coverage. CI requires seventy percent, above the course's fifty percent threshold. The browser tests matter because individual components can pass while their combined user flow still fails. They exercise the connections the user actually depends on.

This establishes evidence about application behavior. We then need a different evaluation to ask whether the research method finds useful signals and avoids misleading claims. That is the purpose of the next section.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/.github/workflows/ms4.yml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/tests/test_receipt_integrity.py; https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/47234956821; https://harvard-iacs.github.io/2026-AC215/milestone4/

## 13. A benchmark needs known answers

**8:40–9:50 · Speaker 3**

**What to cover**

- Explain why synthetic datasets provide an answer key the agent cannot see.
- Define the two errors: false discoveries and missed genuine findings.
- Original suite: tiers 0–4, five tiers because numbering starts at zero.
- Tiers 5 and 6 already exist as exploratory tests of two genuine overlapping contributors.
- Tiers 7 and 8 are planned benchmark additions, not completed tiers.

**Verbatim transcript**

To evaluate the research method, we need to know which findings should survive. We generate datasets with known effects and keep that answer key hidden from the agent.

The table tests two costly mistakes: accepting false discoveries and discarding real ones. Tier zero contains no real signal. Tiers one through three make a genuine signal progressively weaker.

Tier four adds a correlated copy. It looks useful because it shares information with the original predictor. That was the original five-tier suite, numbered zero through four. Tiers five and six already exist as exploratory extensions: both similar predictors really contribute. A useful check should reject the copy without automatically discarding genuine overlap. That distinction prevents an easy but unhelpful solution: rejecting almost everything. We want a system that protects researchers while still finding useful relationships.

We therefore already have seven tiers, numbered zero through six. Tiers seven and eight are planned benchmark additions for changing relationships and larger searches. They are not completed tiers. The later sweep slide focuses on those next additions.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_dev.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_twin.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-experiment-log.md

## 14. The settings study explains which controls mattered

**9:50–10:35 · Speaker 3**

**What to cover**

- Place the exploratory W&B screen after the design freeze.
- Describe the scope: seven settings, 32 configurations and 1,920 runs.
- Explain the two main effects shown by the charts.
- Define the re-test as checking additional information beyond other findings.
- Bridge to the newer experiment that isolates that check.

**Verbatim transcript**

The earlier W&B screen asks which settings change the balance between discovery and false claims. We ran it after freezing the design: seven settings, thirty-two configurations and 1,920 runs.

The left chart shows that allowing ten ideas instead of five increased genuine-signal retention by 33.5 percentage points. On the right, re-testing reduced copy claims by twenty-five points. The screen explains the effects of choices made during earlier development. It did not select a new configuration after we had already frozen the design.

Re-testing asks whether a candidate adds information beyond the other findings. A copy can look convincing by itself, so this check matters. The next experiment isolates it with a newer model and measures both its benefit and cost.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-experiment-log.md; https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/4bpube9e; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/evidence/ms3/confirm/analysis.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-confirmation-plan.md#2-what-is-frozen-and-why-the-screen-comes-after; The held-out p = 0.039 is a secondary, unadjusted comparison against counting-only. The seven-factor screen is exploratory.

## 15. Re-testing reduces false claims but loses real signals

**10:35–11:40 · Speaker 3**

**What to cover**

- Introduce the risk of counting shared information as separate discoveries.
- Explain the conditional re-test before discussing the numbers.
- Compare the same model and cases with the check off and on.
- Read both outcomes: fewer false-claim cases, fewer genuine predictors retained.
- Conclude with the next question: which useful signals did we lose?

**Verbatim transcript**

A candidate can look useful while mostly repeating information we already found. Treating it as another independent discovery could mislead the researcher.

The conditional re-test asks whether it still adds information after accounting for the other findings. We tested the same model on the same twenty-four cases, changing whether that check was enabled.

The left chart shows the benefit: cases with a false claim fell from eight to three. The right chart shows the cost: genuine predictors retained fell from thirty-two to twenty-six. The charts use different units, datasets on the left and individual predictors on the right.

So this check reduced misleading findings in the sample, but discarded useful ones too. The decision is how to keep that protection while losing fewer real signals. To answer it, we need to understand those six losses. Keeping every candidate would preserve detection but leave the copy problem. Rejecting too aggressively would improve apparent safety while making the tool less useful.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-records.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; Original experiment commit e0acc462b1fc6e70a63922bdf58c60abe3eb31da, 2026-12-02 UTC

## 16. We need to separate copies from genuine overlap

**11:40–12:35 · Speaker 3**

**What to cover**

- Locate the six lost genuine predictors: four in overlap cases and two in copy cases.
- Explain why borrowed signal and genuine overlap require different decisions.
- Read the remaining copy failures and retained overlapping predictors.
- Treat later-period persistence as a separate question.
- Use these results to motivate the next evaluation.

**Verbatim transcript**

The breakdown tells us where to improve. Four of the six lost genuine predictors came from overlapping-signal cases, and two came from copy cases. We need a better way to separate borrowed information from genuine contributions.

On the left, copies still caused false claims in three of eight cases. In the middle, we retained twelve of sixteen genuine overlapping predictors. Those two panels show the tension the re-test must manage.

The last panel asks a separate question: does the relationship persist? In the changing-relationship cases, none of eight research-period findings passed the later check. A useful association during research can disappear later. That is why we evaluate persistence separately and include changing relationships in the next benchmark. Passing an earlier statistical threshold therefore cannot substitute for checking later data. The two checks answer different questions about the same proposed finding.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/analyze_results.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md

## 17. The next sweep must preserve more useful findings

**12:35–13:00 · Speaker 3**

**What to cover**

- Tune re-testing to reduce false claims while preserving useful findings.
- Keep existing tiers 0–6, including exploratory overlap tiers 5 and 6.
- Proposed tiers 7 and 8 add changing relationships and larger searches; they are not yet implemented benchmark tiers.
- Tune on development data, freeze the choice, then confirm against a strong baseline.

**Verbatim transcript**

We keep the existing tiers zero through six, including the overlap tests in five and six. Seven and eight are planned additions for changing relationships and larger searches. We will tune re-testing to preserve genuine overlap while rejecting copies.

The bottom row sets the discipline: tune on practice data, freeze the choice, then confirm against a strong baseline on fresh data. Success requires both fewer false claims and useful findings retained.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_twin.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-confirmation-plan.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/evidence/ms3/confirm/analysis.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/Next-Sweep.md

## 18. Since MS3: each piece of feedback has an answer

**13:00–14:00 · Speaker 3**

**What to cover**

- Connect Patrick’s feedback to the MS4 evidence shown today.
- Distinguish completed work from the MS5 plan.
- Return to the value: findings with an inspectable research history.
- Ask how a hosted-model project should satisfy the MS5 validation gate.

**Verbatim transcript**

The feedback from MS3 shaped what we built and what we chose to show today.

The left column lists the requests. The middle points to the evidence: clearer statistical comparisons, the W&B study, harder cases, later-period checks, an inspectable report and automated tests. These now sit inside a working application.

The right column is the MS5 plan: multi-node GKE deployment, automatic release on merge, a model validation gate and the expanded sweep. The application now makes the research process visible and testable. The next milestone strengthens deployment and uses the evaluation to guide changes to that process.

We began by asking what makes a finding worth trusting. Our contribution is a record that lets a researcher examine how that finding was earned.

We have one question for you: because we use a hosted model, what should count as the MS5 retraining and validation gate? Would a benchmark with preset thresholds, run on model or prompt changes, meet that requirement?

**Sources**

https://harvard-iacs.github.io/2026-AC215/milestone4/; https://notes.wisprflow.ai/shared/z7-evVRU2wUpRb9uenCq2BBg2_aEH5FHGoIbNO-lXsw; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/Coverage-and-QA.md

## 19. Backup: the interface evolved around the decision

**Q&A only · Anyone**

**What to cover**

- Compare the original wireframe with the implemented product.
- Show continuity in the upload, investigation and review workflow.
- Explain why candidate, evidence and decision now lead the layout.

**Verbatim transcript**

This comparison shows how the product evolved from the original wireframes.

The left side established the basic flow: upload data, run an investigation and review the output. The right side is the implemented workspace. It keeps that flow but organizes the result around the reviewer's decision: which candidate survived, what supports it and what happened on reserved data.

That change makes the evidence easier to inspect without asking a reviewer to reconstruct the investigation from a long activity log.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/images/wireframe-screens-1-2.png; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/ui-redesign.md

## 20. Backup: API contracts and code ownership

**Q&A only · Anyone**

**What to cover**

- Explain the API through the primary user workflow.
- Highlight repeat-safe launches and one-time holdout semantics.
- Locate frontend, API, harness and statistical-service responsibilities in the code.
- Point to OpenAPI and the one-command local setup for deeper inspection.

**Verbatim transcript**

The API follows the user's workflow. POST datasets uploads and prepares data. POST runs starts an investigation and returns its identifier. Repeating the same request identifier retrieves that investigation instead of creating another.

The GET endpoints return saved findings, tests and stages. The holdout endpoint freezes and validates an eligible finding once. Export keeps the research claim and its separate validation record together.

The bottom of the slide maps those responsibilities to the code: the API package contains the frontend and HTTP layer, the harness orchestrates research, and the test service computes and records statistics. The generator and scorer support evaluation. Full contracts are available at slash docs, and make ms4-up starts the local application.

**Sources**

https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/README.md

# The Evidence Story: MS4 presenter script

**14:00 planned presentation, all inside the slides, leaving one minute of the 15-minute slot.** Slides 19–20 are Q&A only.

Each slide below has **key points** (glance at these) and a **script to read verbatim**. Words in [brackets] are stage directions, not lines. The same text is in the PowerPoint speaker notes. Keep the slide time budgets below and rehearse once to confirm delivery pace.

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

**Key points**

- Open with the question on the slide.
- One line on what Honest Alpha is: a research agent with a record you can inspect.

**Say this**

> Hi, we're Saul, Roshan and Brandon, and this is Honest Alpha.

> So, quick question to start. Say a colleague walks up with a stock predictor that looks amazing. What's the first thing you'd want to know?

> For us it's: how many other ideas did you try before this one worked? That's what this project is about. Honest Alpha is a research agent that keeps a record you can actually go and inspect.

Sources: Cover artwork: src/api/api/static/art/observatory.webp

## 2. The winning result hides the search

**0:30–1:25 · Speaker 1**

**Key points**

- Search manufactures winners: 20 tries at a 5% cutoff gives a 64% chance of at least one fluke.
- The report shows the winner and hides the other 19.
- Our user is a quant researcher who needs to see the whole search, not just the result.

**Say this**

> Here's the problem in one picture. Imagine you test twenty predictors, and none of them actually does anything. Pure noise.

> If you use the usual five percent cutoff, there's about a sixty-four percent chance that at least one of them still looks significant. [Point at the gold square.] That's this one. And that's the one that ends up in the report. The other nineteen just quietly disappear.

> And AI agents make this worse, not better, because they can try ideas really fast. So the question isn't only "is this result good?" It's "what did it take to get here?"

> That's who we built for: a quant researcher who needs to see the whole search, not just the winner.

Sources: 1 − 0.95^20 = 0.6415; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md

## 3. The product makes the evidence inspectable

**1:25–2:15 · Speaker 1**

**Key points**

- The report puts candidate, evidence and decision side by side.
- Input: a monthly firm panel. Output: findings with the search attached (here, 11 counted tests).
- Say it plainly: the deployed app uses fixed model replies; the statistics, ledger and holdout are real.

**Say this**

> So what does the researcher actually get? This is our report page.

> They upload a monthly panel of firms, with candidate predictors and next month's returns, and what comes back looks like this.

> On the left is the candidate, here it's earnings yield. In the middle is the evidence: it cleared the research test with a t of about five, and then, on months it had never seen, about two point two. And on the right is the decision, plus the count. Eleven tests went into this search.

> So you're not just seeing a number, you're seeing how it was earned. Quick note: in the deployed app the model's replies are fixed, so it's repeatable, but the statistics, the ledger and the holdout are all the real thing. Let me walk you through how this one was earned, step by step.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/api/api/static/workspace.js; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md

## 4. Step 1: the reserved months are locked first

**2:15–2:35 · Speaker 1**

**Key points**

- Upload a monthly panel: 66 research months, a 1-month gap, 29 reserved months.
- The reserved months stay locked until the very end.

**Say this**

> Step one. You upload your data, here a monthly panel from 2012 to 2019 with five candidate predictors.

> Before anything runs, the app shows you the split. Sixty-six months for research, a one-month gap, and twenty-nine months locked away. Nobody touches those yet, not the agent, and not us.

Sources: https://honest-alpha-api-545275608783.us-central1.run.app/#dataset/df33aabb4111952acaf8d951769f66e6257fab8fed9dc363056e91c451eb53f2

## 5. Step 2: every test is counted, and the bar rises

**2:35–3:05 · Speaker 1**

**Key points**

- Every test gets a row in the ledger: 11 for this investigation.
- The hurdle rises with each test, from 1.96 to 2.84.
- V5 at t = 2.71 clears the usual 1.96, but at test 8 the bar is 2.73, so it doesn't count.

**Say this**

> Step two. The agent starts testing, and this is the ledger. Every single test gets a row.

> Watch the hurdle column. The first test needs 1.96, the usual bar. By the eleventh test, it needs 2.84.

> So look at this one. V5, at test eight, has a t of 2.71. In a normal paper, that's a finding. Here, the bar is already 2.73, so it doesn't count. That's the whole idea in one row.

Sources: https://honest-alpha-api-545275608783.us-central1.run.app/#ledger/r-2525d8561266

## 6. Step 3: every candidate's fate is on the record

**3:05–3:30 · Speaker 1**

**Key points**

- The evidence trail shows where each candidate stopped and why.
- V1, V2, V4 never cleared the counted-test bar; V3 survived the conditional check; V5 dropped once V3 is held fixed.

**Say this**

> Step three. This is the evidence trail. For every candidate, you can see where it stopped and why.

> V1, V2 and V4 never cleared the counted-test bar. V3, earnings yield, survived, including the check where we hold V5 fixed. And V5 didn't survive once we accounted for V3.

> So if someone asks, "why wasn't this a finding?", the answer is right here.

Sources: https://honest-alpha-api-545275608783.us-central1.run.app/#run/r-898be5602aff

## 7. Step 4: the reserved months are opened once

**3:30–3:55 · Speaker 1**

**Key points**

- Freeze the finding, then open the 29 reserved months once.
- V3: t = 2.17 against a 1.645 bar. Passed.
- A separate receipt is saved and the family closes: new investigations are refused.

**Say this**

> Step four, the final exam. We freeze the finding, then open the reserved months exactly once.

> Earnings yield comes in at 2.17, against a bar of 1.645, so it passes. That result goes on its own receipt, separate from the original finding.

> And now this research family is closed. Try to start another investigation on the same data, and the app refuses. No going back to keep fishing.

Sources: https://honest-alpha-api-545275608783.us-central1.run.app/#run/r-898be5602aff; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/holdout.md

## 8. CI repeats this walkthrough on every push

**3:55–4:15 · Speaker 1**

**Key points**

- The same walkthrough runs in GitHub Actions on every push, under Docker Compose and Kubernetes.
- It checks export = ledger, the frozen claim, the closed family, and survival after a restart.
- Handoff to Speaker 2.

**Say this**

> And we didn't just click through this once. This exact walkthrough runs in GitHub Actions on every push, under Docker Compose and on Kubernetes.

> It checks that the export matches the ledger, that the receipt keeps the original claim, that a closed family gets refused, and that all of it survives restarting the servers.

> So that's the product. Now [Speaker 2] is going to show you what's under the hood.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/48330943163; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/tests/e2e/workflow.spec.cjs; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/.github/workflows/ms4.yml

## 9. The model proposes and our services enforce

**4:15–5:20 · Speaker 2**

**What the audience should understand**

Explain why model judgment needs enforceable research rules.

**Key points**

- The model chooses ideas and follow-ups. Our code owns statistics and publication rules.
- MCP is the tool protocol. A receipt is the saved record of a computed test.

**Say this**

> Imagine the model finds something promising and wants to try three variations. That flexibility is useful, but every extra attempt changes how impressive the eventual winner really is.

> Our harness organizes that search. The model proposes an idea and specifies a test before seeing its result. A separate service computes the statistics and records the attempt. MCP is the protocol the model uses to call those tools.

> The model can then choose bounded follow-ups. Our code enforces the limits, raises the statistical hurdle as the search grows, and checks the saved test records before publishing a claim.

> We use an agent because proposing research ideas and interpreting earlier evidence need contextual judgment. We built the harness so that judgment operates inside rules the model cannot rewrite.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/harness/pipeline.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md

## 10. Every test enters the record before its result returns

**5:20–6:25 · Speaker 2**

**What the audience should understand**

Explain how we prevent an inconvenient test from disappearing.

**Key points**

- Record the test before returning its result.
- Repeats reuse saved evidence. Holdout access closes further research.

**Say this**

> The accounting only helps if the system actually enforces it. Could an agent see a disappointing result and leave it out of the record?

> Follow one request. The browser uploads data. The API prepares it and queues an investigation. The worker requests a statistical test. Before the test service returns the answer, it commits the attempt to PostgreSQL, our durable ledger.

> That order matters: the model gets the result only after the service has counted it. An exact repeat returns the saved answer without adding another look.

> The worker has neither raw-data access nor database credentials. At the end, the API opens the reserved months once and closes the research family. Those service boundaries make the research rules enforceable.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/holdout.md

## 11. The shared research record runs on GCP

**6:25–7:40 · Speaker 2**

**What the audience should understand**

Connect Kubernetes and cloud deployment to shared, persistent evidence.

**Key points**

- Cloud Run provides HTTPS. GKE runs the application workloads.
- Persistent volumes preserve evidence through pod replacement.
- One node, with API replica consistency tested from one to two and back.

**Say this**

> A research record has to survive closing a laptop or replacing a server. That is why we deployed this as a shared cloud service.

> Follow the diagram from the browser. Cloud Run provides the HTTPS entry point and forwards privately to GKE, Google's managed Kubernetes. Inside, the API serves the UI, the worker runs investigations, the test service computes statistics, and PostgreSQL stores the ledger.

> Kubernetes manages service discovery, health checks and pod replacement. Persistent volumes keep the evidence when a pod is replaced. For local reproduction, the same application starts with make ms4-up.

> We tested the API at one replica, then two, then one again. Both replicas returned the same holdout receipt and eleven counted tests. That demonstrates consistent access to the shared record on our current single node. Multi-node placement is the next step.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/https-gateway/README.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/kubernetes/README.md; GKE inspection, 2026-12-09: four healthy workload pods

## 12. We test the promises users depend on

**7:40–8:40 · Speaker 2**

**What the audience should understand**

Distinguish a reliable application from a good research method.

**Key points**

- Connect each test to a user consequence.
- Show CI builds, lint, database tests, browser tests and coverage.
- Transition: can the system distinguish real findings from misleading ones?

**Say this**

> If a retry creates another investigation, or a restart loses the search history, the evidence becomes misleading. Our tests target those consequences.

> We check that retries reuse the original investigation. Forty-four receipt-integrity tests check that invalid evidence cannot become a published claim. Concurrent requests cannot reopen reserved months. Browser tests run the user flow and restart the services to check persistence.

> Every push and pull request builds the containers, runs lint and backend tests, and runs browser acceptance tests in Compose and Kubernetes. The submitted build had 86.22 percent backend coverage, with a seventy percent gate in CI.

> That checks application behavior. We also need to know whether the research method keeps useful signals and rejects misleading ones. [Speaker 3] will show how we measure that.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/.github/workflows/ms4.yml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/tests/test_receipt_integrity.py; https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/47234956821; https://harvard-iacs.github.io/2026-AC215/milestone4/

## 13. A benchmark needs known answers

**8:40–9:50 · Speaker 3**

**What the audience should understand**

Explain the answer key and the two mistakes the benchmark measures.

**Key points**

- Measure false discoveries and missed genuine predictors together.
- A copy shares an existing signal. Two overlapping genuine predictors both contribute.
- Existing tiers are 0–6. Tiers 7 and 8 are proposed additions.

**Say this**

> To judge research quality, we need to know which findings should survive. Real user data rarely gives us that answer key, so we generate datasets with known effects and keep the key hidden from the agent.

> The table tests two costly mistakes: accepting a false discovery and throwing away a real one. Tier zero has no signal. Tiers one through three make a real signal progressively harder to find.

> Tier four adds a copy of a real predictor. It looks useful because it shares the original signal. Tiers five and six make the distinction harder: both similar predictors really contribute. A good check should reject the copy while retaining both genuine contributors.

> Those are the existing tiers. The proposed additions test changing relationships over time and larger searches. This gives the experiments a purpose: measure what each safeguard catches and what useful evidence it loses.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_dev.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_twin.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-experiment-log.md

## 14. The settings study explains which controls mattered

**9:50–10:35 · Speaker 3**

**What the audience should understand**

Show what the earlier settings study tells us about search and screening.

**Key points**

- Design choices came before this exploratory screen.
- 33.5 percentage points is an absolute change in retention rate.
- Define re-testing before showing the newer comparison.

**Say this**

> Which settings change that balance? This is the earlier W&B study Patrick asked to see. After freezing the design, we screened seven settings across 1,920 runs.

> Allowing ten ideas instead of five increased the share of genuine signals found by 33.5 percentage points. The re-test step reduced copy claims by twenty-five points.

> That step asks whether a candidate adds information beyond the other findings. It matters because a copy can look convincing on its own. The next experiment isolates this check with a newer model and measures both its benefit and its cost.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-experiment-log.md; https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/4bpube9e; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/evidence/ms3/confirm/analysis.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-confirmation-plan.md#2-what-is-frozen-and-why-the-screen-comes-after; The held-out p = 0.039 is a secondary, unadjusted comparison against counting-only. The seven-factor screen is exploratory.

## 15. Re-testing reduces false claims but loses real signals

**10:35–11:40 · Speaker 3**

**What the audience should understand**

Show the benefit and cost of the conditional re-test.

**Key points**

- The check asks whether a candidate adds information beyond accepted findings.
- False-claim cases: 8 of 24 to 3 of 24. Genuine predictors retained: 32 to 26.
- These are different units. The next question is which useful predictors were lost.

**Say this**

> Suppose we already found one useful predictor. A second one looks good too, but it may mostly repeat the same information. Claiming both as separate discoveries could mislead the researcher.

> The conditional re-test asks: does this candidate still add information after accounting for the other findings?

> We compared the same model on the same twenty-four cases, switching that check off and on. On the left, cases with a false claim fell from eight to three. On the right, genuine predictors retained fell from thirty-two to twenty-six.

> So the check helped reject misleading findings, but also discarded useful ones. The charts count different things: affected datasets on the left, individual predictors on the right.

> This small comparison tells us what to investigate next: can we keep the protection while losing fewer real signals? We start by looking at those six losses.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-records.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; Original experiment commit e0acc462b1fc6e70a63922bdf58c60abe3eb31da, 2026-12-02 UTC

## 16. We need to separate copies from genuine overlap

**11:40–12:35 · Speaker 3**

**What the audience should understand**

Translate the experiment into specific failure modes and research priorities.

**Key points**

- Six lost genuine predictors: two in copy cases, four in overlap cases.
- Three of eight copy cases still contain a false claim.
- Later-period failure motivates temporal validation, a separate question from attribution.

**Say this**

> Four of the six lost genuine predictors came from cases where two real contributors looked similar. The other two came from the copy cases. So our next challenge is separating borrowed signal from genuine overlap without discarding useful findings.

> The first panel shows the remaining false claims: copies still slipped through in three of eight copy cases. The middle panel shows the cost: we kept twelve of sixteen genuine overlapping predictors.

> The final panel asks a different question: will a finding persist? In the changing-relationship cases, none of eight research-period findings passed the later check. That motivates testing future performance separately from whether a predictor contributed during research.

> Together, these results identify what to improve and what to measure next.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/analyze_results.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md

## 17. The next sweep must preserve more useful findings

**12:35–13:00 · Speaker 3**

**What the audience should understand**

Explain what the next sweep will change and how success will be judged.

**Key points**

- Tune the re-test policy against false claims and genuine retention together.
- Add temporal change and larger search scenarios, then confirm on fresh data.

**Say this**

> Next we will tune the re-test policy to reject copies while retaining genuine overlapping signals. Tier seven adds changing relationships, and tier eight adds larger searches.

> We will tune on practice data, freeze the choice, and compare it with a strong baseline on fresh data. Success means fewer false claims while retaining useful findings. Simply making fewer claims is not enough.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_twin.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-confirmation-plan.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/evidence/ms3/confirm/analysis.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/Next-Sweep.md

## 18. Since MS3: each piece of feedback has an answer

**13:00–14:00 · Speaker 3**

**Key points**

- Walk the three columns: what Patrick asked at MS3, where it lives now, the MS5 plan.
- Close on the opening question: you can see exactly how a finding was earned.
- Ask Patrick the question on the slide, then take questions.

**Say this**

> So, to wrap up. Last time you asked us for clearer stats, the W&B results, harder test cases, checks on later periods, evidence in the UI, and CI.

> On the left is what you asked for, in the middle is where each one lives today, and on the right is the plan for MS5: running across multiple nodes, automatic release when we merge to main, a model validation gate, and the tier seven and eight sweep.

> We started with one question: what makes a finding worth trusting? Our answer is that you can see exactly how it was earned.

> And we actually have one question for you. For a project like ours, where we use a hosted model and don't train it, what should count as the MS5 retraining and validation gate? Would an automatic benchmark run with set thresholds, on every model or prompt change, be enough?

> Thanks. Happy to take questions.

Sources: https://harvard-iacs.github.io/2026-AC215/milestone4/; https://notes.wisprflow.ai/shared/z7-evVRU2wUpRb9uenCq2BBg2_aEH5FHGoIbNO-lXsw; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/Coverage-and-QA.md

## 19. Appendix: the interface evolved around the decision

**Q&A only · Anyone**

**Key points**

- Use if asked about the UI or the wireframe requirement.
- Same flow as the MS1/MS2 wireframe; candidate, evidence and decision now come first.

**Say this**

> If it helps to see how the UI evolved: on the left is our wireframe from MS1 and MS2. Upload, run, memo.

> On the right is what we actually built. It's the same flow, but now the candidate, its evidence and the decision come first, instead of a page of run statistics.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/images/wireframe-screens-1-2.png; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/ui-redesign.md

## 20. Appendix: API contracts and code ownership

**Q&A only · Anyone**

**Key points**

- Use for API or code-organization questions.
- POST /datasets, POST /runs (repeat request ID gives the same run), GET /runs/{id}, POST /runs/{id}/holdout. OpenAPI at /docs.

**Say this**

> Quick tour of the API. POST /datasets uploads a CSV. POST /runs starts an investigation and returns a run ID, and if you repeat the same request ID, you get the same run back.

> GET /runs/{id} gives you the saved evidence, and POST /runs/{id}/holdout freezes the claim and validates it, once. The full OpenAPI spec is at /docs.

> On the code side: src/api is the frontend and HTTP, src/harness is the orchestration, and src/test_interface is MCP and the ledger.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/README.md

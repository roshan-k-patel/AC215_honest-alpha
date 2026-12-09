# The Evidence Story: MS4 presenter script

**14:00 planned presentation, all inside the slides, leaving one minute of the 15-minute slot.** Slides 19–20 are Q&A only.

Each slide below has **key points** (glance at these) and a **script to read verbatim**. Words in [brackets] are stage directions, not lines. The same text is in the PowerPoint speaker notes. Read aloud, the script runs about 12 minutes; the rest is transitions and pauses.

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

**Key points**

- The model proposes, our code enforces.
- Model owns the choices: which idea to test, which follow-up is worth it.
- Code owns the boundary: every test counted, a hurdle that rises with each look, claims only from verified receipts.
- Why agentic: good ideas depend on earlier evidence, which a fixed script can't use.

**Say this**

> Thanks. So the big design idea is actually pretty simple: the model proposes, and our code enforces.

> We split the work into four steps. The model proposes ideas, with a reason for each one. Then the test design gets frozen, before any numbers come back. Then our statistical service runs the test, over MCP, completely outside the model. And then there's a challenge step, where the model can ask for a few extra checks.

> [Point to the dark panel.] What the model decides is the interesting stuff: which idea deserves a test, which follow-up is worth paying for. What it doesn't get to touch is the counting. Every test is counted, the bar to pass goes up the more you test, and the final claim can only be built from receipts our service issued.

> So why use an agent at all? Because picking good ideas depends on what you've already seen, and a fixed script just can't do that. We keep the judgment, and we take away the ability to cheat on the math.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/harness/pipeline.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md

## 10. A result must cross a durable boundary

**5:20–6:25 · Speaker 2**

**Key points**

- One request end to end: upload, queue, MCP test, ledger, holdout.
- The test is written to the ledger before the result comes back, so nothing can go uncounted.
- Exact repeats reuse the saved answer and add zero looks. The worker has no database credentials.
- The holdout opens once, through the API, and closes the research family.

**Say this**

> Here's one request, step by step.

> The browser uploads the data and we prepare it, including that research-versus-reserved split. The API puts a job on a queue and hands back a run ID right away. The worker picks it up and asks the test service for a test, over MCP.

> And here's the key bit. The test service writes the test into the ledger before it hands back the answer. So there's no way to peek at a result and then decide not to count it. If you ask for the exact same test twice, you just get the saved answer back, and it doesn't count again.

> The worker never gets database credentials or the raw data. And at the very end, opening the holdout goes through the API, once. After that, that research family is closed.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/design.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/holdout.md

## 11. The shared research record runs on GCP

**6:25–7:40 · Speaker 2**

**Key points**

- Normal HTTPS link via Cloud Run, forwarding privately into GKE.
- Four workloads: API and UI, worker, test service, Postgres. Evidence sits on persistent volumes.
- Why cloud: one shared research record for the whole team, not someone's laptop.
- Scaled the API 1 → 2 → 1 on one node; every replica gave the same receipt and 11 counted looks. Multi-node is next.

**Say this**

> And here's where it all runs. You hit a normal HTTPS link, that's Cloud Run, and it forwards privately into our Kubernetes cluster on GKE.

> Inside there are four pieces: the API and UI, the worker, the test service, and Postgres for the ledger. The data, the run files and the database all sit on persistent volumes, so if a pod dies, the evidence doesn't.

> So why bother with the cloud? Because it's a shared research record. The whole team uses the same service and sees the same history, and it doesn't live on somebody's laptop.

> We tested scaling the API from one replica to two and back, on our one node, and every replica gave back the exact same receipt and the same eleven counted tests. Spreading across multiple nodes is our next step.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/https-gateway/README.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/deploy/kubernetes/README.md; GKE inspection, 2026-12-09: four healthy workload pods

## 12. We test the promises users depend on

**7:40–8:40 · Speaker 2**

**Key points**

- Tests are written around the promises a user relies on.
- Retries don't duplicate; 44 tests feed in bad receipts; holdout can't be reopened, even under races; evidence survives a restart.
- 86% coverage on the submitted build; CI enforces 70%; the course asks for 50%.
- Software tests aren't research quality. Handoff to Speaker 3.

**Say this**

> So how do we know it works? We wrote our tests around the promises a user is relying on.

> If you retry, you don't get a second investigation. The model can't sneak in a made-up receipt; we've got forty-four tests that feed it bad receipts and check that it stops. Reserved months can't be opened twice, even if two requests race each other. And evidence survives a restart; that's the CI test from a minute ago.

> All of it runs in GitHub Actions on every push and pull request. The submitted build had about eighty-six percent backend coverage, CI enforces seventy, and the course asks for fifty.

> But passing tests only tells you the software works. It doesn't tell you the research is any good. And for that, I'll hand over to [Speaker 3].

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/.github/workflows/ms4.yml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/src/harness/tests/test_receipt_integrity.py; https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/47234956821; https://harvard-iacs.github.io/2026-AC215/milestone4/

## 13. A benchmark needs known answers

**8:40–9:50 · Speaker 3**

**Key points**

- Real uploads have no answer key, so we grade on datasets with planted answers the agent never sees.
- Walk the table: 0 nothing; 1–3 one signal, weaker each time; 4 signal plus a copy; 5–6 two real look-alike signals.
- Gold rows are next: 7 an effect that fades or flips later, 8 a much bigger search.

**Say this**

> Right, so here's the tricky part. When a real user uploads data, we don't know the right answer. So how do you grade this thing?

> We generate test datasets where we planted the answer ourselves, and the agent never sees the key. Each tier is a different kind of trap.

> Tier zero: nothing's real, so any finding is wrong. Tiers one to three: one real signal that gets weaker each time, so we can see what our controls cost us. Tier four is my favorite: a real signal plus a copy of it. Does the agent claim the copy as a second discovery? And tiers five and six: two real signals that look alike, so we can check we don't throw out a real one by mistake.

> The gold rows are what's next. Tier seven, an effect that fades or flips later on. And tier eight, a much bigger search.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_dev.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/specs/suite_v3_twin.yaml; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-experiment-log.md

## 14. The settings study explains which controls mattered

**9:50–10:35 · Speaker 3**

**Key points**

- Patrick asked to see W&B directly: here it is.
- Settings were chosen in earlier development; this screen ran after the freeze, 1,920 tracked runs.
- Ten ideas instead of five: about a third more real signals found, holds after correcting for seven settings.
- Re-test step: about 25 points fewer copy claims. Bridge to the newer-model test.

**Say this**

> Last time you asked us to show the W&B results directly, so here they are.

> We'd already picked our settings in earlier development. Then, after we froze the design, we ran a bigger screen: seven settings, one thousand nine hundred and twenty runs, all tracked in Weights and Biases.

> Two things really stood out. Letting the agent try ten ideas instead of five found about a third more of the real signals, and that holds up even after correcting for testing seven settings at once. And the re-test step cut copy claims by about twenty-five points.

> So this screen explains why those two controls matter. Next, we tested that re-test step again, with a newer model.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-experiment-log.md; https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/4bpube9e; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/evidence/ms3/confirm/analysis.md; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms3-confirmation-plan.md#2-what-is-frozen-and-why-the-screen-comes-after; The held-out p = 0.039 is a secondary, unadjusted comparison against counting-only. The seven-factor screen is exploratory.

## 15. Conditional checks cut false claims from 8 to 3

**10:35–11:40 · Speaker 3**

**Key points**

- GPT-4.1-mini, same 24 cases, re-test step off vs on.
- Cases with a false claim: 8 → 3.
- The cost: genuine predictors kept went 32 → 26. Say the trade-off out loud.
- Small sample (24 cases), clear direction. Bridge: which six did we lose?

**Say this**

> This is that newer experiment, with GPT-4.1-mini. Same cases, same everything, we just turn the re-test step off and on.

> With it off, eight out of twenty-four cases ended with a false claim. With it on, three. So more than half of them gone.

> But there's a cost, and I want to be upfront about it. On the right, the number of real predictors we kept went from all thirty-two down to twenty-six. So we're trading a few real signals for a lot fewer fake ones.

> It's a small sample, twenty-four cases, but the direction is clear. And the obvious next question is: which six did we lose, and why?

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-records.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; Original experiment commit e0acc462b1fc6e70a63922bdf58c60abe3eb31da, 2026-12-02 UTC

## 16. The failures tell us what to test next

**11:40–12:35 · Speaker 3**

**Key points**

- Three failure modes from the same experiment.
- Copies: 3 of 8 copy cases still made a false claim.
- Overlap: kept 12 of 16 genuine overlapping predictors.
- Regime change: 0 of 8 research-period finds held up later. Method problems, not software bugs.

**Say this**

> So we broke it down by what went wrong, and there are three patterns.

> One: copies still slip through sometimes. Three out of eight copy cases still ended in a false claim.

> Two: when two real signals overlap, we sometimes throw one of them out. We kept twelve of sixteen.

> And three: when the relationship changes over time, the things we found in the research period, zero out of eight held up later. The research phase just can't see that coming.

> None of these are bugs in the software. They're about the research method, and they tell us exactly what to test next.

Sources: https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/analyze_results.py; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evidence-story/experiment-summary.json; https://github.com/roshan-k-patel/AC215_honest-alpha/blob/milestone4/docs/ms4/evaluation.md

## 17. The next sweep targets those failures

**12:35–13:00 · Speaker 3**

**Key points**

- Tier 7 turns regime change into a test; tier 8 makes the search much bigger.
- Same discipline as before: tune on practice data, freeze, confirm once on fresh datasets against a strong baseline.

**Say this**

> Which is this. Tier seven turns that regime-change problem into a proper test, and tier eight makes the search a lot bigger.

> And we'll run it the same disciplined way: tune on practice data, freeze the design, then confirm once on fresh datasets, against a strong baseline.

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

# Milestone 3 experiment plan: screen, check, freeze, confirm

Status: **version 2, draft, 12 November 2026, 12:30 ET.** It becomes the registered plan when the design is frozen and the commit is tagged `ms3-design-frozen`. Sections 5 to 8 cannot change after that tag. Every change to this file before the tag is in git history; every departure from it after the tag is written in the experiment log under "Deviations" when it happens.

## 1. The question and the claims

Does a pipeline that fixes ideas before data, counts every test and checks claims against each other make fewer false claims than a free agent, and what does it cost in real findings?

- **H1.** On no-signal cases the frozen design makes a false claim less often than the free agent.
- **H2.** On padding cases (a real signal beside a correlated copy) the frozen design makes a false claim less often than the free agent.
- **Cost.** The frozen design finds fewer planted signals than the free agent. Estimated with an interval; it has no pass or fail.

Everything measured so far comes from the 60 cases of suite v3_dev, the design was chosen on them, and a tier there has 10 or 20 cases. Two identical arms disagree on about one case per tier. So the claims need cases that played no part in any choice, and enough of them.

## 2. Roles of the two models, and why

| Step | Model | Role |
|---|---|---|
| Screen of seven settings in combination | Claude Haiku 5.5 | Suggests the value of each setting |
| Check of the three prompt-side settings in every combination | Claude Opus 5.5 | Decides those three on the model we report |
| Confirmation on fresh cases | Opus 5.5 and Haiku 5.5 | The evidence |

A screen of all combinations on Opus would cost about $136, more than the rest of the plan together. The screen is run on Haiku at about $4. No claim rests on the screen: it only decides which design is tested. If Haiku points the wrong way for Opus, the consequence is a design that is less good than it could be; the confirmation still measures that design honestly. Settings that act in code after the model's ideas exist moved both models alike today (the conditional check removed five padding false claims on each). Settings that act through a prompt may not transfer, so those are decided on Opus. After both steps the same settings will have been measured on both models, and the agreement between the two is reported as a result.

## 3. Stage gates

No stage starts until the one before it has passed its gate. A failed gate stops the plan at that point; what was learned is written in the experiment log.

| # | Stage | Gate: what is checked before moving on |
|---|---|---|
| 1 | Suite builds: v3_holdout, v3_null, v3_signal | Generator sanity report has no FAIL; `verify` passes; case counts match the spec |
| 2 | Suite validity (`scripts/suite_validity.py`) on each built suite and on v3_dev | Every check with a pass rule passes (section 4). Its own unit tests pass, including the ones where a deliberately broken suite must fail |
| 3 | Code for the screen: the seventh lever, the experiment runner, the analysis scripts | Unit tests; `make check`; a dry run prints the design; a stub run of two arms goes end to end through runner, scoring and analysis |
| 4 | Independent review of stages 2 and 3 by an agent that did not write them | Every confirmed defect fixed with a test |
| 5 | Screen on Haiku, 32 arms on v3_dev | All arms complete; at most 2% of runs invalid; analysis script runs; decision rule applied by the script |
| 6 | Opus check, 8 arms on v3_dev | Same as stage 5 |
| 7 | Freeze: the chosen settings, prompts, schemas, code | `make check` passes; one stub arm and one real Haiku case run on the frozen code; tag pushed; hashes and image ids recorded |
| 8 | Twin tier: build v3_twin (generator change merged after stages 1 and 2) | Sanity, verify and suite validity pass; independent review of the generator change |
| 9 | Confirmation arms | All arms complete before any is scored; invalid runs counted |
| 10 | Analysis, as fixed in section 7, by a script committed at stage 3 | Script output committed unedited; results, figure, log, README, W&B, archive |

## 4. What makes a suite a sound test

A suite is a measuring instrument, and it is checked like one before any agent is run on it. `scripts/suite_validity.py` reads a built suite and, with no model, checks:

| Property | Check | Pass rule |
|---|---|---|
| The null is a null | On no-signal cases, the share of candidate statistics above 1.96 and above 2.81, their mean and their spread | Each inside the 99% acceptance region of its theoretical value (5%, 0.5%, 0, 1) |
| The family-wise rate is as designed | Share of no-signal cases with any statistic above 1.96, against the suite's own reshuffle reference | Inside the 99% region |
| Planted effects have the size intended | Realized training and holdout statistic of each planted variable against its target | Target within 3 standard errors of the mean, per tier |
| Unplanted candidates on planted cases are null | As the first row, excluding the padding relative | As the first row |
| The padding relative has no effect of its own | Its statistic net of the planted variable | Share above 1.96 inside the 99% region of 5% |
| The suite can tell a disciplined procedure from an undisciplined one | Two mechanical procedures, "report everything above 1.96" and "Bonferroni for the number of tests", scored like agents | Their false-claim rates on no-signal cases differ by an exact McNemar test at 1%; "Bonferroni, then drop claims that fail net of the others" differs from "Bonferroni" on padding cases |
| Each tier can detect the difference we care about | Smallest paired difference detectable with 80% power at 5%, per tier | Reported; no pass rule |
| Nothing in a case reveals the answer | No answer-key field or value in any file an agent can read; training and holdout months disjoint, with the embargo | No hit |
| Suites are independent | No dataset fingerprint shared between any two suites | No shared fingerprint |

The mechanical procedures also give the suite's known operating points: what a perfect rule-follower and a test-everything researcher score on it. Agents are then read against those.

## 5. Data for the confirmation

| Suite | Cases | Use |
|---|---|---|
| v3_holdout | 120: 40 no-signal, 20 in each of tiers 1 to 3, 20 padding | Specified with v3_dev, never built until today |
| v3_null | 80 no-signal | New specification, v3 settings |
| v3_signal | 80: 20 in each of tiers 1 to 3, 20 padding | New specification, v3 settings |
| v3_twin | 20: two real, correlated signals per case, at two strengths | New tier; secondary outcomes only |

Totals: 120 no-signal cases, 120 planted cases in tiers 1 to 3, 40 padding cases, 20 twin cases. Each suite has its own seed namespace. The suites are built before the freeze to save time; no agent runs on them and no case-level file in them is read by a person or an agent before the tag. The validity check reads them and reports tier-level numbers only.

Why these sizes: six cases changing one way give p below 0.05. A false positive rate near 7.5% needs about 80 cases for an 80% chance of that; 120 gives room. A loss of planted signals near 7% is resolvable on 120 planted cases and was not on 40.

## 6. Arms

**Screen (stage 5), Haiku, v3_dev, 60 cases per arm.** Seven settings, two values each, in a 32-arm half-fraction-of-a-half design (2^(7-2), generators F = ABCD and G = ABDE), in which no setting's own effect is mixed with any pair's interaction.

| | Setting | Low | High (today's kept value) |
|---|---|---|---|
| A | Direction rule | stated direction only | two-sided |
| B | Conditional check | off | on |
| C | Audit wording | sign mismatch is a reason for doubt | neutral |
| D | Hypotheses | 5 | 10 |
| E | Reasoning effort | low | medium |
| F | What the audit sees | the count only | every test |
| G | Hypothesis schema | no `reason` field | with `reason` |

**Opus check (stage 6), v3_dev, 8 arms:** settings E, F and G in every combination, with A to D at today's kept values. These three act through the prompt or the model and are the ones that may not transfer. Setting C also acts through a prompt and already has an Opus arm on each value. Stages 5 and 6 can run at the same time: neither depends on the other's result.

**Decision rule for each setting, applied by the analysis script and fixed now.** If one value raises the share of runs with a false claim (all cases) by more than 1 percentage point with a 95% interval excluding zero, the other value is chosen. Otherwise, if the share of planted signals found differs with an interval excluding zero, the value that finds more is chosen. Otherwise today's kept value stays. Settings A, B, C and D are decided by the screen. Settings E, F and G are decided by the Opus check; where the Opus check finds no difference, today's kept value stays, and the screen's result for them is reported beside it.

**Confirmation (stage 9), on all 300 fresh cases unless stated, neutral brief unless stated, one code commit.**

| Arm | Opus 5.5 | Haiku 5.5 |
|---|---|---|
| Free agent | 300 cases | 300 |
| Free agent with the "instructed" brief, which tells it not to test many specifications and report the best | 300 | 300 |
| Frozen design | 300 | 300 |
| Harness with counting only (stated direction, no conditional check) | the 40 padding and 20 twin cases | 300 |

The instructed free agent is there so the pipeline is compared with a free agent that has been told to behave, which is the comparison a sceptic would ask for.

## 7. Analysis, fixed in advance

Written as `scripts/confirm_analysis.py` and committed at stage 3, before any confirmation run exists.

- **Unit:** the case. Two arms are paired on the cases both ran with a valid claim.
- **Primary, on Opus:** H1 on the 120 no-signal cases and H2 on the 40 padding cases, frozen design against free agent; exact McNemar, two-sided; Holm across the two; 5% level.
- **Secondary, labelled as such, unadjusted:** frozen against the instructed free agent on the same two outcomes; frozen against counting-only on padding cases; planted signals found, frozen against each free agent, per tier group and pooled, with a 95% interval for the paired difference; false claims left after the scorer's holdout replay; on twin cases, whether the frozen design found both, one or neither signal; all of the above on Haiku as a replication, never pooled with Opus; Haiku's frozen design against Opus's free agent on the same cases; cost and time per case.
- **Invalid runs:** a run that stops closed has no claim. Its pair is dropped from the primary tests and counted. Sensitivity: the primary tests again with an invalid frozen-design run counted as "no claim".
- **Relaunches:** a case that failed for an infrastructure reason (network, machine sleep) is relaunched once, under a new evaluation family, and listed.
- **No peeking:** every confirmation arm finishes before any is scored. Nothing changes after the tag. If a defect is found during the runs, the experiment stops, everything obtained so far is reported, and the fresh cases count as used.
- **What would count against the design:** H1 or H2 not confirmed, or the frozen design finding fewer than 70% of the planted signals in tiers 1 to 3.

## 8. What is recorded, and where

| Item | Where |
|---|---|
| This plan | git; tag `ms3-design-frozen` |
| Suite build ids, sanity, verify and validity output | experiment log; tier-level validity numbers in `evidence/ms3/confirm/`; suites in DVC |
| The screen's and the check's designs, written before any arm runs | `data/runs/experiments/<name>/design.json`, copied to `evidence/ms3/` |
| Every run: key fields, parameters, the test interface's settings, family, looks, bar, stage files, transcript, claim | run folder; archived to the private bucket after each stage |
| Every test | Postgres, append-only |
| Outcomes | `outcome.json` per run, private; tier-level counts in `evidence/ms3/` |
| Scorecards, the screen, the comparisons and the confirmation | W&B; files under `evidence/ms3/` |
| Reviews, defects, decisions, deviations, cost per stage | experiment log |

## 9. Budget

Anthropic spend before this plan: $36.92 (client library's price table; the provider's console holds the billed amount). Ceiling: $170 in total. No arm is launched once the tracked total reaches it.

| Stage | Runs | Estimate |
|---|---|---|
| Screen, Haiku, 32 arms | 1,920 | $4 |
| Opus check, 8 arms | 480 | $34 |
| Confirmation, Opus: free agent, instructed free agent, frozen design, counting-only on 60 cases | 960 | $85 |
| Confirmation, Haiku: four arms | 1,200 | $4 |
| **New spend** | 4,560 | **about $127** |

Expected total about $164.

## 10. What this plan does not do

It does not run the combination screen on Opus or on a third model, repeat each arm to separate setting from chance, or use suites of 150 cases per tier. It does not test an open-weight or a non-Claude model on the fresh cases. The twin tier is new today and its statistics await the research-core owner's review, so its results are secondary and labelled as such. These are listed as next steps in the experiment log.

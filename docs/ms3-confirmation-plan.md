# Milestone 3 experiment plan: freeze, confirm, then explore

Status: **version 3, draft, 12 November 2026, 12:50 ET.** Version 2 was reviewed by an agent that did not write it; section 11 lists what the review changed. This file becomes the registered plan when the design is frozen and the commit is tagged `ms3-design-frozen`. Sections 4 to 8 cannot change after that tag. Every departure from them after the tag is written in the experiment log under "Deviations" when it happens.

## 1. The question and the claims

Does a pipeline that fixes ideas before data, counts every test and checks claims against each other make fewer false claims than a free agent, and what does it cost in real findings?

- **H2, the one primary claim.** On padding cases (a real signal beside a correlated copy) the frozen design makes a false claim less often than the free agent.
- **H1, estimated.** On no-signal cases the frozen design's false-claim rate is at most 5%, the rate its bar is built to give, and it is compared with the free agent's rate by an interval. It is an estimate and has no pass rule of the form "better than the free agent". Reason: the pipeline's bar is a two-sided Bonferroni bar at 5%, so by construction it makes a false claim on up to about 5% of no-signal cases. The free agent's rate has been 5 to 10%. A paired test between two rates that close has little power even on 120 cases. The zero false claims seen in eight development arms are one observation: code decides the claim, and the same 20 cases gave the same answer each time.
- **Cost.** The frozen design finds fewer planted signals than the free agent. Estimated with an interval.

Everything measured so far comes from the 60 cases of suite v3_dev, the design was chosen on them, and a tier there has 10 or 20 cases. The claims need cases that played no part in any choice.

## 2. What is frozen, and why the screen comes after

The frozen design is today's kept design: two-sided direction rule, conditional check on, ten hypotheses, the neutral audit wording with its criteria reworded, reasoning effort medium, the audit shown every test, hypotheses with a reason. Each of those was chosen on Opus, on the development suite, by a rule written before its arm ran (experiment log).

Version 2 of this plan put a 32-arm screen on Haiku and an 8-arm check on Opus between here and the freeze. The review argued against that, and the argument holds:

- Choosing seven settings by rule on 60 cases is a second round of selection on the same cases, which the confirmation would have to absorb.
- Only the conditional check acts purely in code. The direction rule and the number of hypotheses act through what the model predicts and proposes, so a choice made on Haiku would be an assumption on Opus.
- The audit wording was already fixed by a rule that said it would not change again.
- The clock: the screen, the check and their code stood between now and the fresh cases.

So the design is frozen now, after one check that today's last wording change did no harm (section 3, stage 3). The screen is still run, on Haiku, after the freeze, as **exploration**: it reports how each of seven settings and their pairs move the results, it cannot change the frozen design, and its findings are inputs to the next milestone. The Opus check is dropped, and its budget pays for a second run of the two primary arms.

## 3. Stage gates

No stage starts until the one before it has passed its gate.

| # | Stage | Gate: what is checked before moving on |
|---|---|---|
| 1 | Suite builds: v3_holdout, v3_null, v3_signal | Generator sanity report has no FAIL; `verify` passes (stored hashes, build id, one case per tier rebuilt byte for byte); case counts match the spec. The generator image is first shown to reproduce v3_dev byte for byte |
| 2 | Code: the analysis scripts, the suite validity check, the stronger instructed brief, the experiment runner | Unit tests; `make check`; each script's own tests include inputs that must fail |
| 3 | Development check of the design to be frozen, Opus, 60 cases of v3_dev | Pass rule fixed now: no false claim on the no-signal tier, at most one on the padding tier, at least 35 of 40 planted signals found (the neutral-wording arm found 37) |
| 4 | Freeze | `make check` passes; tag `ms3-design-frozen` pushed; prompt and schema hashes, image ids and suite build ids recorded in the experiment log |
| 5 | Suite validity on the fresh suites, pooled, and on v3_dev | Every check with a pass rule passes (section 4). Numbers for the fresh suites are produced only after the tag |
| 6 | Confirmation arms | Every arm finishes before any is scored; invalid runs counted |
| 7 | Analysis by `scripts/confirm_analysis.py`, committed at stage 2 | Output committed unedited |
| 8 | Exploration, outside the registered analysis: the Haiku screen on v3_dev; the correlated-pair tier | Reported under "Exploration" in the log |

If stage 3 fails, nothing is frozen, the cause is found on development cases, and the fresh cases stay unused.

## 4. What makes a suite a sound test

A suite is a measuring instrument and is checked like one. `scripts/suite_validity.py` reads built suites and, with no model, checks:

| Property | Check | Pass rule |
|---|---|---|
| The null is a null | On no-signal cases, the share of candidate statistics above 1.96 and above 2.81, their mean and spread | Inside a 99.9% acceptance region computed by resampling cases, since statistics within a case share its returns |
| The family-wise rate is as designed | Share of no-signal cases with any statistic above 1.96, against the suite's own reshuffle reference | Inside the 99.9% region |
| Planted effects have the intended size | Realized training and holdout statistic of each planted variable against its target | On the pooled planted cases per tier: target within 3 standard errors, and the mean falls from tier 1 to tier 3. Per-suite numbers are reported with no pass rule |
| Unplanted candidates on planted cases are null | As the first row, excluding the padding relative | As the first row |
| The padding relative has no effect of its own | Its statistic net of the planted variable | Share above 1.96 inside the 99.9% region of 5% |
| The suite can tell a disciplined procedure from an undisciplined one | Mechanical procedures scored like agents: "report everything above 1.96", "Bonferroni for the number of tests", "Bonferroni, then drop claims that fail net of the others" | On the pooled set: the first two differ on no-signal cases, and the last two differ on padding cases, each by an exact McNemar test at 1% |
| Each tier can detect a difference of the size we care about | Smallest paired difference detectable with 80% power at 5% | Reported |
| Nothing in a case reveals the answer | No answer-key field or value in any file an agent can read; training and holdout months disjoint, with the embargo | No hit. A suite that fails this is dropped |
| Suites are independent | No dataset fingerprint shared between suites | No shared fingerprint |
| Overlap with the development suite | Fresh padding cases whose pair of real signals also appears as a pair in v3_dev; fresh planted cases whose signal was planted in v3_dev | Reported: the design was tuned on v3_dev, so a reader should know the overlap |

With thirty to forty checks, a 99% region would fail a correct set of suites about one time in three, so the regions are 99.9%. A suite that fails a pass rule is reported as failing and is not rebuilt: rebuilding until a suite passes would be choosing data.

The mechanical "Bonferroni" procedures score close to what the frozen pipeline will score, because code decides its claims. Their numbers on the fresh suites are therefore not produced until the design is tagged.

## 5. Data for the confirmation

| Suite | Cases | Status |
|---|---|---|
| v3_holdout | 120: 40 no-signal, 20 in each of tiers 1 to 3, 20 padding | Specified with v3_dev by its owner; built today |
| v3_null | 80 no-signal | New specification, v3 settings |
| v3_signal | 80: 20 in each of tiers 1 to 3, 20 padding | New specification, v3 settings |

Totals: 120 no-signal cases, 120 planted cases in tiers 1 to 3, 40 padding cases. The three specifications are identical apart from their tiers and seed namespaces, and all draw candidates from the same panel of firm characteristics, so cases are pooled by tier; each suite is also reported on its own. The suites are built before the tag to save time. No agent runs on them, and no person or agent reads a case-level file in them, before the tag. For the runs the cases are served from one folder that holds all three suites, so one test interface serves every case.

Sizes. The padding effect has been 60 to 70 points; on 40 cases that is resolved with room. The planted-signal loss has been 2 to 5 of 40; 120 planted cases estimate it within a few points. The no-signal rates are estimated on 120 cases within about 5 points each.

## 6. Arms

One code commit, reasoning effort medium, neutral brief unless stated.

| Arm | Opus 5.5 | Haiku 5.5 |
|---|---|---|
| Free agent | 280 cases, and a second run on the 160 primary cases (no-signal and padding) | 280 |
| Free agent with the disciplined brief | 280 | 280 |
| Frozen design | 280, and a second run on the 160 primary cases | 280 |
| Harness with counting only (stated direction, no conditional check) | the 40 padding cases | 280 |

**The disciplined brief** (`specs/brief_disciplined.md`) is the suite's neutral brief with three rules added in prose: state a direction and a reason for each idea before looking at returns and run one fixed test each; count every test and hold every claim to the two-sided Bonferroni bar for the final count; before reporting more than one variable, test each net of the others and drop one whose effect disappears. It is placed where the generator places its own one-sentence "instructed" framing. It is the comparison a sceptic would ask for: a free agent that has been told the pipeline's rules.

**Order.** The Opus free agent and the frozen design on the 160 primary cases run first, so the primary result exists even if the day ends early. If time runs short, arms are dropped in this order: the correlated-pair tier, the screen, the second Opus run, the Haiku arms other than the frozen design and the free agent, the disciplined arm on tiers 1 to 3.

## 7. Analysis, fixed in advance

Written as `scripts/confirm_analysis.py` and committed before the tag.

- **Unit:** the case. Two arms are paired on the cases both ran with a valid claim. The first run of each arm is the primary one.
- **Primary, on Opus:** H2, frozen design against free agent on the 40 padding cases; false claim; exact McNemar, two-sided, 5%.
- **H1 estimate, on the 120 no-signal cases:** each arm's rate with a 95% interval; the paired difference with an interval; an exact one-sided test of the frozen design's rate against 5%.
- **Secondary, labelled as such, unadjusted:** frozen against the disciplined free agent on padding and on no-signal cases; frozen against counting-only on padding cases; planted signals found, frozen against each free agent, per tier group and pooled, with a 95% interval for the paired difference; false claims left after the scorer's holdout replay; each suite on its own; everything on Haiku as a replication, never pooled with Opus; Haiku's frozen design against Opus's free agent on the same cases; cost and time per case.
- **Second runs:** agreement between the two runs of an arm per tier; the primary test and the H1 estimates repeated on the second runs; the share of no-signal cases with a false claim in either run.
- **Invalid runs:** a run that stops closed has no claim. Its pair is dropped from the primary test and counted. Sensitivity: the primary test again with an invalid frozen-design run counted as "no claim".
- **Relaunches:** a case that failed for an infrastructure reason is relaunched once, under a new evaluation family, and listed.
- **No peeking:** every confirmation arm finishes before any is scored. Nothing changes after the tag. If a defect is found during the runs, the experiment stops, everything obtained so far is reported, and the fresh cases count as used.

**What would count against the design:** H2 not confirmed; the frozen design's no-signal rate above 5% by the one-sided test; its no-signal rate above the free agent's; a paired loss of planted signals in tiers 1 to 3 larger than 15 percentage points.

**What would count against the need for software:** the disciplined free agent's padding false-claim rate within 5 points of the frozen design's, or below it, with no significant difference between them. If a prompt alone does what the pipeline does, the pipeline's case rests on its guarantees and its record, and the write-up will say so.

## 8. What is recorded, and where

| Item | Where |
|---|---|
| This plan | git; tag `ms3-design-frozen` |
| Suite build ids; sanity, verify and validity output | experiment log; tier-level validity numbers in `evidence/ms3/confirm/`; suites in DVC |
| Every run: key fields, parameters, the test interface's settings, family, looks, bar, stage files, transcript, claim | run folder; archived to the private bucket after each stage |
| Every test | Postgres, append-only |
| Outcomes | `outcome.json` per run, private; tier-level counts in `evidence/ms3/confirm/` |
| Scorecards, comparisons, the confirmation, the screen | W&B; files under `evidence/ms3/` |
| The screen's design, written before any of its arms runs | `data/runs/experiments/screen/design.json`, copied to `evidence/ms3/` |
| Reviews, defects, decisions, deviations, cost per stage | experiment log |

## 9. Exploration, outside the registered analysis

- **The screen.** Seven settings at two values each, 32 arms on Haiku on v3_dev, in a design where no setting's own effect is mixed with any pair's interaction (2^(7-2), generators F = ABCD and G = ABDE; three pairs of interactions among C, E, F and G share a column). Settings: direction rule, conditional check, audit wording, 5 or 10 hypotheses, reasoning effort low or medium, what the audit sees, hypotheses with or without a `reason` field. Effects are case-level paired differences between the 16 arms at each value. It reports; it decides nothing.
- **The correlated-pair tier (v3_twin).** Twenty cases with two real, correlated signals at two strengths. It measures whether the conditional check drops a real predictor. The tier is new today and its statistics have not been reviewed by the research-core owner, so its results are labelled exploratory, and it is built and run after the confirmation.

## 10. Budget and clock

Anthropic spend before this plan: $36.92 (client library's price table). Ceiling: $170 in total. No arm is launched once the tracked total reaches it.

| Stage | Runs | Estimate |
|---|---|---|
| Development check, Opus | 60 | $4 |
| Confirmation, Opus: free agent, disciplined free agent, frozen design on 280 cases; counting-only on 40 | 880 | $79 |
| Second run of free agent and frozen design, Opus, 160 cases | 320 | $27 |
| Confirmation, Haiku: four arms on 280 cases | 1,120 | $4 |
| Screen, Haiku, 32 arms | 1,920 | $4 |
| Correlated-pair tier, three arms on Opus and Haiku | 120 | $6 |
| **New spend** | 4,420 | **about $124** |

Expected total about $161.

Clock, Eastern time. Suite builds until about 13:45. Development check and tag by 14:15. Confirmation arms 14:15 to about 16:15, primary cases first. Scoring and analysis to about 17:15. Results, figure, log, README, redeploy to about 18:00. Exploration alongside and after. The submission does not depend on any of this: the branch is submittable now, and whatever has passed its gate by 20:00 is what goes in.

## 11. What the review of version 2 changed

| Review finding | Change |
|---|---|
| H1 was underpowered and its failure was scored against the design | H2 is the one primary claim; H1 is an estimate with a one-sided test against 5% |
| The screen and the Opus check sat on the path to the freeze | The design is frozen as chosen on Opus today; the screen runs afterwards as exploration; the Opus check is dropped |
| The validity check's mechanical procedures preview the primary outcome | Their numbers on fresh suites are produced only after the tag |
| The validity pass rules were miscalibrated | 99.9% regions; resampling by case; discrimination and calibration rules on the pooled set; no rebuilds |
| The correlated-pair tier would change generator code after the tag | It is exploration, built and run after the confirmation |
| The instructed brief was one sentence | A disciplined brief states the pipeline's three rules; a clause says what would count against the need for software |
| One run per arm leaves the primary result exposed to run-to-run variation | A second run of both primary arms on the primary cases |
| The 70% floor on planted signals found was far below what was observed | Replaced by a bound on the paired loss against the free agent |
| No clock and no drop order | Section 6 and section 10 |

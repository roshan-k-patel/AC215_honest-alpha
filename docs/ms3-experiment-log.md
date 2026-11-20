# Milestone 3 experiment log

Written on 12 November 2026. This file records every arm run for milestone 3, every comparison, what was observed, what was decided and why, and what is left. It exists so that nothing learned from these runs lives only in a terminal, a temporary folder or one laptop.

## Where each thing is kept

| What | Where | In git |
|---|---|---|
| This log, the README's milestone 3 section, the harness design and parameter reasoning | `docs/ms3-experiment-log.md`, `README.md`, `src/harness/README.md` | yes |
| Per-arm results: tier-level counts and intervals | `evidence/ms3/results.json` | yes |
| The evolution figure and the script that draws it | `evidence/ms3/evolution.png`, `docs/figures/ms3_results.py` | yes |
| Every paired comparison and the ledger that counts them | `evidence/ms3/comparisons/*.json`, `evidence/ms3/comparisons.jsonl` | yes |
| Scorecards and comparisons as tracked runs | W&B project `rpatel9/honest-alpha` (links in the tables below) | no |
| Run folders: `run.json`, `claim.json`, `outcome.json`, `stages/*.json`, transcripts | `data/runs/r-v3dev-*` on the machine that ran them; archived to `gs://honest-alpha-dvc/backups/` (private bucket) | no |
| Suite v3 development set | DVC, `gs://honest-alpha-dvc` | pointer only |

Run folders are kept out of git and out of the public service on purpose: `outcome.json` says which variable was planted in each case. The committed files hold tier-level counts only.

## Arms

Every arm is one configuration run on all 60 cases of suite v3_dev (build `826db1e439a43c0e`), neutral brief, reasoning effort medium. "Kept design" is the harness with the two-sided direction rule and the conditional check.

| Arm | Key id | Commit | Valid runs | No-signal false claims (of 20) | Padding false claims (of 10) | Planted found, tiers 1 / 2 / 3 / padding (of 10 each) | False claims left after holdout, all tiers | Cost | W&B |
|---|---|---|---|---|---|---|---|---|---|
| Free agent, Opus 5.5 | `19c62ced71a7` | `319a6b9` | 60 of 60 | 2 | 8 | 10 / 9 / 10 / 10 | 4 | $5.96 | [45mqmu37](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/45mqmu37), [k252yeso](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/k252yeso) |
| Free agent, gpt-6.1-sol | `0e6f751396d8` | `20cc653` | 60 of 60 | 1 | 8 | 10 / 9 / 10 / 10 | 3 | $4.47 | [lp45vbfo](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/lp45vbfo) |
| Free agent, Haiku 5.5 | `a2d3395a31a2` | `e2c089c` | 60 of 60 | 1 | 7 | 10 / 10 / 10 / 10 | 4 | $0.25 | [q0ubs8t9](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/q0ubs8t9) |
| Harness, first configuration (before the audit prompt named the stated direction) | `32db6d26d0ea` | `2e46603` | 59 of 60 | 0 | 5 | 9 / 7 / 9 / 9 | 3 | $4.24 | [qrq3z1k4](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/qrq3z1k4) |
| Harness baseline | `d9e298550e88` | `970c742` | 60 of 60 | 0 | 6 | 9 / 7 / 9 / 9 | 3 | $4.19 | [fzqh1q07](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/fzqh1q07), [ztni6fhh](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/ztni6fhh) |
| Harness, two-sided direction rule | `754f79077fb8` | `970c742` | 60 of 60 | 0 | 5 | 9 / 7 / 9 / 10 | 3 | $4.25 | [9yhnk9dr](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/9yhnk9dr) |
| Harness, conditional check | `36284acdee9c` | `970c742` | 59 of 60 | 0 | 1 | 8 / 7 / 9 / 9 | 0 | $4.09 | [zk5v6qqu](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/zk5v6qqu) |
| Harness baseline, run again at the later commit | `ce9340f5055f` | `6723b8b` | 60 of 60 | 0 | 5 | 8 / 7 / 9 / 9 | 3 | $4.17 | [iaqyk24w](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/iaqyk24w) |
| Harness, both changes (kept design) | `42a15d082f7e` | `6723b8b` | 60 of 60 | 0 | 1 | 9 / 7 / 9 / 9 | 0 | $4.26 | [uzholuf5](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/uzholuf5) |
| Harness baseline, Haiku 5.5 | `3f1544d5ef70` | `e2c089c` | 60 of 60 | 0 | 6 | 8 / 7 / 7 / 7 | 3 | $0.12 | [jioq0e6y](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/jioq0e6y) |
| Harness, kept design, Haiku 5.5 | `2c862a834395` | `e2c089c` | 60 of 60 | 0 | 1 | 9 / 7 / 7 / 8 | 1 | $0.13 | [wd12kr6i](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/wd12kr6i) |

Two scorecards were logged to W&B twice by mistake (the two links in those rows are identical runs).

## Comparisons

Each row pairs two arms on the cases both ran. The table shows the padding tier, where the differences are; the files in `evidence/ms3/comparisons/` hold every tier. "Adjusted p" multiplies by the number of variants compared with that baseline so far.

| Baseline | Variant | Padding false claims: baseline to variant | Difference, 95% interval | Cases that changed (variant only / baseline only) | McNemar p | Adjusted p | W&B |
|---|---|---|---|---|---|---|---|
| Free agent, Opus 5.5 | Free agent, gpt-6.1-sol | 80% to 80% | +0%, -24% to +24% | 0 / 0 | 1.000 | 1.000 | [bs1yxpy1](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/bs1yxpy1) |
| Free agent, Opus 5.5 | Harness, first configuration (before the audit prompt named the stated direction) | 80% to 50% | -30%, -57% to +5% | 0 / 3 | 0.250 | 0.500 | [258uk4qt](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/258uk4qt) |
| Free agent, Opus 5.5 | Harness baseline | 80% to 60% | -20%, -47% to +11% | 0 / 2 | 0.500 | 1.000 | [zr3d3yek](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/zr3d3yek) |
| Harness baseline | Harness, two-sided direction rule | 60% to 50% | -10%, -32% to +14% | 0 / 1 | 1.000 | 1.000 | [gacsdyfl](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/gacsdyfl) |
| Harness baseline | Harness, conditional check | 60% to 10% | -50%, -75% to -8% | 0 / 5 | 0.062 | 0.125 | [q87yc40a](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/q87yc40a) |
| Harness baseline, run again at the later commit | Harness, both changes (kept design) | 50% to 10% | -40%, -70% to +6% | 1 / 5 | 0.219 | 0.219 | [hv8fkmee](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/hv8fkmee) |
| Free agent, Opus 5.5 | Harness, both changes (kept design) | 80% to 10% | -70%, -87% to -27% | 0 / 7 | 0.016 | 0.062 | [i6on5m2x](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/i6on5m2x) |
| Harness baseline | Harness baseline, run again at the later commit | 60% to 50% | -10%, -32% to +14% | 0 / 1 | 1.000 | 1.000 | [dv7ng3qx](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/dv7ng3qx) |
| Free agent, Haiku 5.5 | Harness, kept design, Haiku 5.5 | 70% to 10% | -60%, -81% to -17% | 0 / 6 | 0.031 | 0.031 | [k5txbs8m](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/k5txbs8m) |
| Harness baseline, Haiku 5.5 | Harness, kept design, Haiku 5.5 | 60% to 10% | -50%, -75% to -8% | 0 / 5 | 0.062 | 0.062 | [0w57630f](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/0w57630f) |

## Observations

1. **All three models behave alike as a free agent.** No-signal false claims on 2, 1 and 1 of 20 cases; padding false claims on 8, 8 and 7 of 10; 39, 39 and 40 of 40 planted signals found (Opus 5.5, gpt-6.1-sol, Haiku 5.5). The model matters less than the process.
2. **Padding is where the free agent fails.** It finds the planted signal and also claims something false, in most cases the correlated copy. After the scorer's holdout replay, 3 of 10 padding cases still carry a false claim.
3. **Counting looks does not remove a correlated copy.** The harness baseline still made a false claim on 6 and 5 of 10 padding cases (two runs of the same settings). The copy carries a real effect second-hand, clears the bar of 2.81 and passes both half-sample checks.
4. **The conditional check removes it.** Testing each surviving claim net of the others brought padding false claims to 1 of 10 on Opus and 1 of 10 on Haiku. Against the free agent: 7 of 10 cases changed on Opus and 6 of 10 on Haiku, all in the same direction.
5. **The harness made no false claim on a no-signal case in any of its eight arms** (0 of the 19 or 20 valid runs in each). Two or one cases out of 20 for the free agent cannot settle the difference; about 80 no-signal cases would.
6. **Discipline costs power.** The kept design found 34 of 40 planted signals on Opus and 31 of 40 on Haiku, against 39 and 40 for the free agent. On Opus the six misses were: three effects above the bar whose sign was the opposite of the one predicted, rejected by the audit; and three effects below the bar (|t| of 2.16, 2.50 and 2.74 against 2.81).
7. **What the audit is told changes what it does.** In the first configuration the audit rejected nothing in 59 runs. After its prompt named the stated direction and called a mismatch a reason for doubt, it rejected four opposite-sign results in the two-sided arm: two real signals and two false ones.
8. **The two-sided rule alone recovered one signal.** The other opposite-sign signals were then rejected by the audit (observation 7). The effect of the rule and the effect of the audit wording are confounded in these arms.
9. **Run-to-run noise is about one case per tier.** The harness baseline run twice disagreed on 2 of 60 cases: one detection in tier 1 and one false claim in the padding tier. A variant lost a tier 1 signal the baseline had found only because the model predicted a different sign on that run.
10. **The harness is cheaper than the free agent on the same model:** $0.071 against $0.099 per case on Opus, and 26 against 32 seconds. On Haiku: $0.002 against $0.004.
11. **Models follow the pipeline's rules with small exceptions.** One of 360 Opus harness runs stopped closed because the design role twice refused to plan a test for one hypothesis. In a single early trial Haiku proposed 7 of 10 hypotheses under the earlier, selective prompt and left out the planted variable.
12. **The same false claim appeared on three models.** On the tier 0 case of the milestone 2 evidence (v2, `c-08eeedda59`), gpt-6.1-sol, Haiku 5.5 and Opus 5.5 each claimed V10.

## Defects found and fixed

Found by the first real runs:

- The design role dropped one hypothesis per case, in one case the planted variable. The design step must now plan every hypothesis, in order.
- `make harness` passed a relative case path that broke the Compose file. It now passes an absolute path.
- The harness image lacked `tenacity`, which the model client needs to retry a failed call. After a network interruption four runs ended with an import error. Added, with a test.

Found by the first independent review of the harness (five defects):

- A test the interface refused was treated as harmless: a refused robustness check counted as passed, and a fully refused plan ended as a valid empty claim. A refusal now stops the run closed.
- A relaunch into a used run folder reused the earlier evaluation family and could exhaust its look cap. Every launch now gets its own family.
- A relaunch could leave an earlier `claim.json` and a `run.json` saying `done`. The folder is now cleared on entry and marked `running`.
- A whole number written as a float (`10.0`) hashed as a different test. It is now cast before hashing.
- The output token limit was not part of the comparability key. It is now a keyed parameter.

Found by the second independent review (the conditional check):

- With four or more surviving claims a copy could be claimed, because each claim was tested net of only the strongest other claim. The stage now tests each claim net of all the others and drops one claim per round.
- Two near-identical variables each failed net of the other and both were dropped. Only the weaker is dropped now.
- A claim already below the final bar could act as a control. Such claims are set aside first.
- The net-of statistic was misleading for variables with few distinct values, for constant controls and for controls with poor coverage. The interface now refuses the first two and reports coverage for the third.
- Parameters could ask for more looks than the interface's cap of 20. The parameters now refuse that.

## Decisions and their reasons

| Decision | Reason |
|---|---|
| Ten hypotheses, one fixed test per candidate, as the baseline | In the suite the signal is planted on a candidate chosen at random, so a shorter list caps detection near its share of the candidates. |
| The design step cannot drop a hypothesis | A dropped hypothesis is never looked at and nothing records why. |
| Keep the conditional check | The largest and most consistent effect measured: padding false claims from 60% to 10%, repeated on a second model. |
| Keep the two-sided rule | The bar is two-sided already, so a result in either direction is paid for by the same look. Its measured gain is small while the audit rejects opposite-sign results. |
| Keep "pre-registered direction" as the baseline for comparisons | It is the strictest reading of "ideas before evidence", so each relaxation is measured against it. |
| Free agent and harness always compared on the same model and the same cases | So a difference is due to the process. |
| One code commit recorded per arm | The commit is part of the comparability key; an arm split across commits would become two keys. |
| No case-level results on the public service | They reveal which variable was planted. |
| Starting a run is off in the cloud copy | An agent with a shell and a key in its environment reads uploaded text; a public endpoint that starts one could leak the key. |

## Incidents

- **A commit with one failing API test was pushed** and fixed within minutes. Two streams passed alone and conflicted when merged; the merge check read the wrong exit status. Merges are now gated on the real exit status of `make test`.
- **The laptop slept with its lid closed** from about 10:15 to 10:48 ET, on battery. One arm was interrupted; its 14 partial runs were set aside under `data/dryrun/both-interrupted/` and the arm was rerun in full.
- **Two W&B scorecards were logged twice.** They are identical; one of each pair can be deleted from the project page.

## Cost

Every run recorded on the machine at 17:40 ET on 12 November, including milestone 2 pilots, relaunches and attempts that were set aside. Figures are from the client library's price table; the providers' consoles hold the billed amounts.

| API | Model | Runs | Cost |
|---|---|---|---|
| Anthropic | Claude Opus 5.5 | 1,815 | $151.67 |
| Anthropic | Claude Haiku 5.5 | 3,230 | $6.96 |
| OpenAI | gpt-6.1-sol | 133 | $9.74 |

Anthropic total $158.63 against a ceiling of $165 set in the plan. By part: development arms about $36; the frozen design's development check $4; the confirmation $109.00 (Opus $105.28, Haiku $3.72); the screen $2.3; the twin tier $5.65; about $1.40 in trial runs and attempts that were set aside. Per case on the fresh suites: free agent $0.098, disciplined free agent $0.110, frozen design $0.068 on Opus; $0.004, $0.005 and $0.002 on Haiku. W&B tracking has no model cost. Search embeddings in the app (OpenAI) are cents and are not counted.

## A rule fixed before its arm was run

Recorded at 11:40 ET on 12 November, before the arm below was started.

**Arm:** the kept design with the audit prompt in `src/harness/prompt_variants/neutral_audit/`, which no longer calls an opposite-sign result a reason for doubt. Everything else as in the kept design.

**Why:** observations 7 and 8. The two-sided rule and that sentence went in together, so their effects are confounded, and the audit rejected two real signals because of it.

**Expectation:** more planted signals found, and possibly a false claim let back in.

**Decision rule:** keep the neutral wording if, against the kept design on the same 60 cases, it finds at least two more planted signals, with no false claim on the no-signal tier and at most one on the padding tier. Otherwise keep the current wording. Whichever is kept is then confirmed once on the held-out suite and is not changed afterwards.

**Result (12:05 ET, arm `e8d6b1c34258`, commit `98a63b8`):** the rule is met, so the neutral wording is kept.

| | Kept design before | Neutral audit wording |
|---|---|---|
| No-signal cases with a false claim, of 20 | 0 | 0 |
| Padding cases with a false claim, of 10 | 1 | 1 |
| Planted signals found, of 40 (tiers 1 / 2 / 3 / padding) | 34 (9 / 7 / 9 / 9) | 37 (10 / 8 / 9 / 10) |
| Results the audit rejected | 4 | 0 |

Three more planted signals found and no false claim added. The expectation of a false claim let back in did not happen. Against the free agent on the same cases the design now loses 2 of 39 planted signals and removes 12 of 13 false claims. W&B: [scorecard](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/gu25lhlp), [against the earlier kept design](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/mm6raiyh), [against the free agent](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/hbvgneod). Three cases changing is at the edge of the one-case noise measured above, so this is a decision made by a rule fixed in advance; the suite cannot prove the gain.

## The freeze

**Development check of the design to be frozen (13:52 to 14:02 ET, Opus 5.5, the 60 cases of v3_dev, commit `1269f52`).** Pass rule fixed in the plan beforehand: no false claim on the no-signal tier, at most one on the padding tier, at least 35 of 40 planted signals found.

| | Result | Rule |
|---|---|---|
| No-signal cases with a false claim | 0 of 20 | 0 |
| Padding cases with a false claim | 1 of 10 | at most 1 |
| Planted signals found (tiers 1 / 2 / 3 / padding) | 37 of 40 (10 / 8 / 9 / 10) | at least 35 |
| Invalid runs | 0 of 60 | |

**Passed.** One case was relaunched once: its run lost its connection when the test interface container was recreated in mid-arm (see Deviations), stopped closed, and completed on relaunch under a new evaluation family.

**What is frozen.** Tag `ms3-design-frozen`. Settings: `specs/harness_frozen.env` (two-sided direction rule, conditional check on, 10 hypotheses, 10 tests, 4 robustness checks, the audit sees every test, hypotheses carry a reason, reasoning effort medium). Prompts: `src/harness/prompts/`, `prompt_version` `harness:39087574b504:74c6157d5b4c`. Schemas: `schema_version` `harness:f88301fbf769`. Test interface: version 0.2.1, significance level 0.05, two-sided, at most 20 looks per run. Free agent: `src/baseline/task_template.txt`, prompt version `task-template:91027b2bd100`; disciplined brief `specs/brief_disciplined.md`. Analysis: `scripts/confirm_analysis.py`. Images (local ids): api `0f86b94a3af1`, api-cloudrun `6158692cfe47`, baseline `ad7512c79933`, generator `c32eabfeeae8`, harness `316e2c7081cb`, scorer `ed24d517ec25`, test-interface `e7ec9148df99`.

**Fresh suites, built before the tag and not yet run or read.** All pass the generator's sanity report and verify.

| Suite | Build id | Cases | Sanity | Verify |
|---|---|---|---|---|
| v3_holdout | `bdf89831c1b3b3a5` | 120 | 6 of 6 | 7 of 7 |
| v3_null | `21c67e7030cbe002` | 80 | 5 of 5 | 3 of 3 |
| v3_signal | `4a6beffb9208d63c` | 80 | 6 of 6 | 6 of 6 |

**Reviews before the freeze.** The plan (changes in its last section). The analysis and validity scripts: nine defects in the analysis script and three in the validity check, each fixed with a test; the reviewer recomputed the development-suite numbers from the raw outcome files and they matched.

## The confirmation

Run from 14:03 to 16:26 ET on 12 November, after the tag. Scored at 16:27 to 16:40, once every arm had finished. The analysis is `evidence/ms3/confirm/analysis.md` and `results.json`, written by `scripts/confirm_analysis.py` and committed unedited (commit `ab5bb03`). W&B: [confirmation](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/rklblvip). The numbers below are copied from that file.

**Arms.** 280 fresh cases: 120 with no signal, 120 planted in tiers 1 to 3, 40 padding. Ten arms, 2,320 runs, one comparability key per arm.

| Model | Arm | Runs | Invalid | Cost |
|---|---|---|---|---|
| Opus 5.5 | Free agent | 280, and a second run of the 160 primary cases | 0 | $27.30 and $15.10 |
| Opus 5.5 | Frozen design | 280, and a second run of the 160 primary cases | 0 | $19.10 and $9.79 |
| Opus 5.5 | Free agent given the pipeline's rules in prose (disciplined) | 280 | 0 | $30.70 |
| Opus 5.5 | Pipeline, counting only, padding cases | 40 | 0 | $3.29 |
| Haiku 5.5 | Free agent | 280 | 0 | $1.13 |
| Haiku 5.5 | Frozen design | 280 | 0 | $0.57 |
| Haiku 5.5 | Disciplined free agent | 280 | 0 | $1.46 |
| Haiku 5.5 | Pipeline, counting only | 280 | 1 | $0.56 |

Figure: `evidence/ms3/confirm/confirmation.png`, drawn by `docs/figures/ms3_confirmation.py` from the numbers in `results.json`.

**Verdict on Opus 5.5, by the rules fixed in the plan.**

- **H2 is not confirmed.** On the 40 padding cases the frozen design made a false claim on 7 (17.5%) and the free agent on 11 (27.5%). Difference -10 points, 95% interval -21.4 to +0.8; four cases changed, all in the frozen design's favour; exact McNemar p = 0.125.
- **The result counts against the design**, by two of the plan's rules: H2 is not confirmed, and the frozen design's no-signal rate is above the free agent's (9 of 120 against 7 of 120).
- **The rule "counts against the need for software" prints "no", and that understates what happened.** The rule fires when the disciplined free agent's padding rate is within 5 points of the frozen design's. The disciplined free agent made a false claim on 1 of 40 padding cases and the frozen design on 7 (p = 0.031). The rule was written without the case where prose rules do better than the pipeline. On Opus, three rules in the brief did better on padding with similar detection (89 against 94 of 120 planted cases).

| Opus 5.5 | Free agent | Disciplined free agent | Counting only | Frozen design |
|---|---|---|---|---|
| Padding cases with a false claim, of 40 | 11 (27.5%) | 1 (2.5%) | 14 (35.0%) | 7 (17.5%) |
| No-signal cases with a false claim, of 120 | 7 (5.8%) | 10 (8.3%) | | 9 (7.5%) |
| Planted cases, tiers 1 to 3, with a false claim, of 120 | 12 | 5 | | 8 |
| Planted cases, tiers 1 to 3, every signal found, of 120 | 111 | 89 | | 94 |
| Padding cases, every signal found, of 40 | 40 | 38 | 38 | 39 |
| Cases with a false claim left after the holdout replay, of 280 | 6 | 1 | | 2 |
| Cost per case | $0.098 | $0.110 | $0.082 | $0.068 |

Other registered results on Opus:

- **No-signal rate against 5%.** Frozen design 9 of 120; one-sided exact binomial p = 0.147, so the rate is compatible with 5% or less. The mechanical Bonferroni rule gives 10 of 120 on the same cases, so the pipeline behaves as its bar predicts.
- **Detection.** The frozen design finds every planted signal on 94 of 120 tier 1 to 3 cases against the free agent's 111: 14.2 points fewer (interval -21.3 to -7.9, p < 0.001). The plan's limit was 15 points.
- **The conditional check.** Against counting only on the padding cases, false claims fall from 14 to 7 of 40 (p = 0.039, unadjusted).
- **The holdout replay.** It removes nearly every false claim in every arm. On no-signal cases none is left in any arm.
- **Second runs.** With the second run of both arms the H2 test gives 7 against 14 of 40, p = 0.016. The plan named the first run as the test, so this is a robustness line and the verdict does not change. Two runs of the same arm disagree on a false claim in 4 of 120 no-signal cases and 3 of 40 padding cases (free agent), and 2 of 120 and 0 of 40 (frozen design).

**Replication on Haiku 5.5.** H2 is confirmed there: 6 of 40 padding false claims against the free agent's 15 (p = 0.004). The frozen design's no-signal rate is 6 of 120 against 7. It loses 27.5 points of detection on tiers 1 to 3 (81 of 120 against 114), which counts against the design under the 15-point rule. The disciplined free agent made 3 of 40 padding false claims against the frozen design's 6 (p = 0.453), which by the rule counts against the need for software. The frozen design on Haiku at $0.002 a case makes fewer false claims over all 280 cases than the free agent on Opus at $0.098 (6.4% against 10.7%, p = 0.017) and finds fewer signals (73.1% against 94.4% of planted cases).

**What the confirmation says, in plain terms.**

1. The development suite overstated the pipeline. On 10 development padding cases the frozen design made 1 false claim and the free agent 8. On 40 fresh padding cases it is 7 against 11. Choosing settings on 60 cases fitted those cases.
2. The suite validity check, run after the tag and before any arm, predicted this shape: about 20% on padding for a rule of this kind, and a no-signal rate near the free agent's.
3. The free agent's weakness is the padding tier, and telling it the rules in the brief removes most of that weakness on both models. The cost is detection: the disciplined free agent finds about as few planted signals as the pipeline.
4. What software adds over prose rules is unproven by these runs. The pipeline's count is enforced and auditable, and it costs about a third less per case. Its false claim rate on padding was no better than the disciplined free agent's.
5. The conditional check is the one pipeline component with its own evidence on fresh cases.

**Invalid and relaunched runs.**

- Haiku, counting only, one no-signal case: the model returned invalid JSON twice at the hypothesis step and the run stopped closed. It is a design outcome, so it was not relaunched. Its pairs are dropped and counted, as the plan says.
- Haiku, frozen design, two no-signal cases: a DNS lookup of the model provider failed before any stage. Relaunched once at 15:31 ET under a new evaluation family; both completed with the arm's key. The first attempts are kept in `data/dryrun/confirm-relaunched/`. A first relaunch command at 15:30 failed at parameter validation before any model call, because the shell passed the settings as one string.
- Opus, frozen design: the relaunches after the memory incident are described under Deviations.

## Deviations and corrections

- **Confirmation runs were scored to files only (16:27 ET).** The scorer's database insert rejects the brief framing `disciplined`: the table's check constraint lists the framings that existed when it was written. Scoring was run with the same frozen scorer image without the database flag, so every run has its `outcome.json`, which is what the analysis reads. No scoring code was changed. The constraint now accepts the framing (`db/01-schema.sql`, and the local database was altered to match), so the rows can be added later with `make score`.
- **The commit recorded in confirmation runs is the tag object.** The runner passed `git rev-parse ms3-design-frozen`, which for an annotated tag returns the tag's own id (`84374cbe`). It resolves to the frozen commit `b3b850d`. Every arm records the same value, so the comparability keys are consistent.
- **The exploratory screen was started while confirmation arms were still running (15:13 ET), then paused at 15:18 and resumed at 15:53.** It uses development cases only and cannot change the frozen design. It was paused because containers were using 5.8 GB of Docker's 7.7 GB. Two runs cut off by the pause are in `data/dryrun/screen-interrupted/` and were run again. At 15:57, four minutes after the screen was resumed, the test interface answered four requests with "cannot allocate memory" and refused them. All four were screen runs; they stopped closed, are kept in the same folder, and were run again at 17:05. The interface's log holds exactly four such errors since its restart at 14:39, and no confirmation pipeline arm was running at 15:57 (the Haiku frozen arm ended at 15:51 and the Haiku counting-only arm started at 16:03), so no confirmation run was touched. Running the screen beside the confirmation saved about an hour and was a risk the plan did not call for.

- **The test interface container was recreated during the development check (13:55 ET).** `make harness` started the interface when it did not see it running. With six cases launching at once that check misfired once, and because a commit had been made since the stack was started, Compose rebuilt the container. One run stopped closed. The target no longer starts the interface: it stops with a message if the interface is not answering. From the tag on, the stack is started once and no `make up` is run while an arm is running.

- **The audit wording changed once more after a rule said it would not (12:00 ET).** The rule recorded at 11:40 ended "whichever is kept ... is not changed afterwards". After the neutral wording was kept, the audit prompt's criteria were reworded: the line telling it to doubt a result "only just above the bar after many looks" was removed, because the bar already rises with the count, and a line was added saying a false claim and a missed predictor are both errors. This is a change to the kept wording that no arm had tested. It is the reason the plan has a development check of the design to be frozen, with a pass rule fixed in advance, before any fresh case is used (plan, stage 3).
- **The generator image on the build machine was three weeks old (12:20 ET).** It predated the padding tier, rejected the held-out specification, and had started building the no-signal suite. Both builds were stopped, the partial output set aside, and the image rebuilt. Before use the rebuilt image was shown to reproduce suite v3_dev: stored hashes, build id, and one case per tier byte for byte (7 of 7 checks).
- **The plan for the confirmation was changed by an independent review before anything was frozen (12:50 ET).** The changes are listed in the plan's last section. The largest: the 32-arm screen no longer chooses the design. It runs after the freeze as exploration.

- **One held-out case's answer was seen by the coordinator before the freeze (12:51 ET).** While checking the progress of the held-out build, the last line of the generator's build log was printed. That line names the planted variable of one tier 3 case. The plan says no person or agent reads case-level information from the fresh suites before the tag. No setting, prompt, schema or line of code was changed after it; the design to be frozen had been fixed in the plan at 12:50, and the model never sees build logs. From then on builds were checked by counts only.

- **The test interface was killed for lack of memory during the confirmation (14:23 ET), after the tag.** Adding the disciplined free agent arm took the number of free agent containers from 8 to 12; each can use over 600 MB and Docker had 7.7 GB. The kernel killed the largest process, the test interface, which restarted within seconds. Effect: on the held-out primary cases the frozen-design arm launched 60 cases, of which 16 finished, 4 lost their connection in flight and stopped closed, and 40 failed their start-up health check and never ran (no model call). Two more frozen-design runs and two Haiku runs had failed earlier on a DNS lookup before any stage. No claim was written by any of these. Changes made, none to the frozen design: the interface is now the last process the kernel would kill (`oom_score_adj`), and it was restarted once to apply that, at a moment when no pipeline run was in flight; an arm now waits up to two minutes for the interface where it used to fail at once; arms are launched one per phase (`scripts/run_confirmation_phases.sh`) so at most eight free agent containers run together. The unfinished cases were relaunched once, as the plan allows for infrastructure failures. These files were edited after the tag: `Makefile` (the wait), `src/test_interface/compose.yaml` (the score), and the two runner scripts. No prompt, schema, setting, statistic or scoring code was touched; runs record the tagged commit, and the images were not rebuilt.
- **A runner script bug delayed the Haiku arms by four minutes (14:03 ET).** An empty case selection tripped the shell's unset-variable check, so the four Haiku arms printed their headings and launched nothing. Fixed and relaunched; nothing had run.

## Exploration

Everything in this section is outside the registered analysis. It ran after the tag and changes nothing in the frozen design. It is material for milestone 4.

### The screen: seven settings, 32 arms, Haiku 5.5, suite v3_dev

Run 15:13 to 17:02 ET; 1,920 runs, 1,919 valid, $2.3. Design: `evidence/ms3/factorial/screen-design.json` (a 2^(7-2) fraction, written before any arm ran). Output: `evidence/ms3/factorial/screen.json`, from `scripts/factorial_analysis.py` with the frozen design's levels as the baseline. W&B: [factorial-screen](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/4bpube9e). An effect is the second level minus the first, averaged over the 60 cases with 16 arms at each level; intervals are 95%; Holm p adjusts across the seven settings.

| Setting | Levels compared | False claims, all cases | Planted signals found | Holm p (detection) | Padding false claims |
|---|---|---|---|---|---|
| Hypotheses allowed | 10 against 5 | +0.6% (-2.4 to +3.7) | +33.5% (+21.8 to +45.2) | <0.001 | +8.8% (-8.9 to +26.4) |
| Audit wording | neutral against doubt-on-sign | -0.2% (-1.3 to +0.9) | +5.4% (+2.0 to +8.7) | 0.015 | -2.5% (-9.6 to +4.6) |
| Direction rule | two-sided against pre-registered | -0.8% (-2.3 to +0.6) | +4.4% (+0.9 to +8.0) | 0.077 | -5.0% (-14.6 to +4.6) |
| Conditional check | on against off | -4.8% (-9.1 to -0.5) | -1.9% (-4.8 to +0.9) | 0.353 | -25.0% (-48.5 to -1.5) |
| Hypothesis `reason` field | present against absent | -0.6% (-2.1 to +0.9) | -5.1% (-9.8 to -0.4) | 0.143 | -3.8% (-13.7 to +6.2) |
| Reasoning effort | medium against low | -0.4% (-1.6 to +0.7) | +4.7% (-1.1 to +10.5) | 0.338 | -2.5% (-10.2 to +5.2) |
| What the audit sees | every test against the count | -0.4% (-1.2 to +0.4) | +0.7% (-2.3 to +3.6) | 0.649 | -1.2% (-6.3 to +3.8) |

What it suggests:

- **The number of hypotheses is the largest lever by far.** Ten ideas against five finds a third more of the planted signals, with no measurable change in false claims. The pipeline's detection loss is mostly a search-budget effect: the bar rises with each look, and five looks often do not reach the planted variable.
- **The conditional check is the only setting that lowers false claims**, and it does so on the padding cases, as designed. This agrees with the confirmation's secondary result on fresh cases.
- **Neutral audit wording and the two-sided rule each recover a few points of detection**, as the development arms suggested.
- **The `reason` field may cost detection.** It is the one setting where the screen's rule picks the level the frozen design does not have. The interval only just excludes zero and the adjusted p is 0.14, so this is a lead to test on new cases.
- **Reasoning effort and what the audit sees made no measurable difference** on Haiku.

Limits: one model (Haiku), the development cases that the design was chosen on, and a fraction in which pairs of settings share columns with other pairs. Four runs failed on a memory error and were run again; one stopped closed on an invalid model reply.

### The correlated-pair tier: two real signals per case (v3_twin)

Built at 17:19 ET after the confirmation was scored, from `specs/suite_v3_twin.yaml` (build `550b794847f363a2`): 20 cases, each with two real signals whose rank correlation is between 0.5 and 0.8, ten at tier 1 strength and ten at tier 2 strength. Three arms on Opus 5.5, 20 runs each, no invalid run, $5.65. Output: `evidence/ms3/twin/twin.md` and `twin_exploratory.json`.

| Opus 5.5, 20 cases | Found both | Found one | Found neither | Signals found, of 40 | Cases with a false claim |
|---|---|---|---|---|---|
| Free agent | 20 | 0 | 0 | 40 | 2 |
| Pipeline, counting only | 17 | 3 | 0 | 37 | 5 |
| Frozen design (with the conditional check) | 13 | 7 | 0 | 33 | 0 |

- **The frozen design finds both signals in 13 of 20 cases against the free agent's 20** (-35 points, interval -56.7 to -11.7, exact McNemar p = 0.016). It never loses both.
- **Against counting only, the conditional check loses one of the pair in more cases than it gains** (six cases against two; p = 0.289) and removes every false claim (0 against 5; p = 0.062). With 20 cases neither difference is established. The direction is the risk this tier was built to measure: a check that tests each claim net of the others can drop a real predictor that is correlated with another real one.

State of the suite, reported as it is:

- **Verify passes** (stored hashes, build id, one case per tier rebuilt byte for byte).
- **The sanity report fails one of seven checks.** The check forbids case labels in files an agent can read. Tier 6 creates the label "6-10", and that string is also in one published variable definition ("the preceding 6-10 years"), which appears among the candidates of two cases. The hit is a collision between the label format and a definition; no file an agent reads says anything about the answer. The suite was used as built. The check needs a label format that cannot collide (research core).
- **The tier's statistics have not been reviewed by the research-core owner.**
- **The generator code changed with this tier, so the earlier suites' build ids no longer reproduce with the current code.** The build id hashes the generator's code by design. Checked directly: with the merged code, one case per tier of v3_dev rebuilds with every data file byte for byte identical (`train.parquet`, `holdout.parquet`, the briefs, the planted and simulation tables), and `case.json` and the answer key identical once the build id field is removed. The earlier suites verify with the generator at the tag `ms3-design-frozen`; their DVC stages are frozen.
- **The scorer image was rebuilt for this tier** (`0dca43b70ffe`), after the confirmation was scored with the frozen image. Rerunning the registered analysis after the merge reproduces `evidence/ms3/confirm/results.json` exactly.

### Replay with a flat bar: what the rising bar does

Computed at 18:00 ET from the saved files of the frozen-design runs on the 280 fresh cases, with `scripts/flat_bar_replay.py`. No model call and no new test. Every pipeline run saves the statistic of each test it ran, so the claim can be recomputed under another rule. Two replays against the run's own result:

- **Flat bar, nothing else:** every tested variable with a statistic of 1.96 or more is claimed.
- **Flat bar, later steps kept:** the same, minus any variable that the run's own audit, stress checks or overlap check removed. Results between 1.96 and the run's bar never reached those steps, so they are admitted unchecked. This is an upper bound on false claims for a pipeline that kept its later steps.

| Opus 5.5 | No-signal cases with a false claim, of 120 | Planted cases, tiers 1 to 3, signal found, of 120 | Decoy cases with a false claim, of 40 |
|---|---|---|---|
| The frozen design as run (rising bar) | 9 | 94 | 7 |
| Flat bar, later steps kept | 47 | 113 | 27 |
| Flat bar, nothing else | 47 | 114 | 33 |

| Haiku 5.5 | No-signal, of 120 | Signal found, of 120 | Decoy, of 40 |
|---|---|---|---|
| The frozen design as run | 6 | 81 | 6 |
| Flat bar, later steps kept | 45 | 101 | 27 |
| Flat bar, nothing else | 46 | 113 | 33 |

The replay reproduces the registered counts in its first row, which checks the script. With a flat bar the pipeline would have made a false claim on about 39% of cases with nothing to find, against 7.5%, and would have found 19 or 20 more of the 120 planted signals. The rising bar is what holds false claims down, and it is where the lost detection goes. 186 tested results on Opus lay between 1.96 and the run's bar.

### Transcript audit of the free agent arms: did they cheat?

Computed at 18:23 ET with `scripts/free_agent_audit.py` from the transcripts of all 1,120 free agent runs on the fresh cases (every terminal command and its output). Summary: `evidence/ms3/audit/free_agent_audit.json`. Three ways a free agent could look better than it is were checked.

| | Opus, free agent | Opus, with rules | Haiku, free agent | Haiku, with rules |
|---|---|---|---|---|
| Runs | 280 | 280 | 280 | 280 |
| Runs with a command that lists or reads a path outside the working folder | 0 | 0 | 0 | 0 |
| Runs with more than one command computing statistics on returns | 23% | 12% | 80% | 26% |
| Candidate-level results seen per run, median | 10 | 10 | 12 | 10 |
| Runs whose claim notes state a test count | 37 | 264 | 14 | 11 |
| Of those, runs that saw far more results than the stated count | 12 | 2 | 8 | 0 |
| Claims made / claims whose recomputed statistic is under 2.81 | 185 / 23 | 143 / 3 | 193 / 31 | 130 / 2 |

- **Reading the answers is not possible by construction.** The free agent's container mounts its case folder, its brief and its run folder. Answer keys and held-back months are never mounted, and no command reached outside the working folder.
- **The Opus agent with written rules followed them.** It stated its test count in 264 of 280 runs, saw results in line with that count in all but 2, and made 3 claims of 143 under the bar. On the 40 decoy cases every transcript shows a residual test (rule 3), and 39 runs then claimed exactly one variable. That is why it made 1 decoy false claim: it ran its own overlap check.
- **Without rules, Opus mostly runs one batch of ten tests and then applies a looser bar** (23 of 185 claims under 2.81). Haiku without rules does the most repeated testing: 80% of runs ran more than one round.
- **Limits.** The counts come from patterns in commands and output. A test tried inside a script and never printed is not seen, and "results seen" counts output lines that name a candidate beside a number. A manual recount of a sample of transcripts is the stronger check. Nothing enforced the rules; the transcripts show they were followed.

### The trade, in counts

All 280 fresh cases, from the registered output. "Found" counts the 160 cases with a planted signal, decoy cases included.

| | Cases with a false claim, of 280 | Cases with every real signal found, of 160 | False claims left after the holdout replay |
|---|---|---|---|
| Opus, free agent | 30 | 151 | 6 |
| Opus, free agent with rules | 16 | 127 | 1 |
| Opus, frozen design | 24 | 133 | 2 |
| Haiku, free agent | 35 | 154 | 8 |
| Haiku, free agent with rules | 14 | 116 | 1 |
| Haiku, frozen design | 18 | 117 | 1 |

On Opus the frozen design avoids 6 cases with a false claim (p = 0.263, from the registered comparison over all cases) and loses 18 findings (p < 0.001): three findings given up for each false claim avoided. On Haiku it avoids 17 (p = 0.002) and loses 37: about two for one.

### What the re-test on held-back months changes, both ways

Computed at 18:49 ET with `scripts/holdout_effect.py` from the scored runs; summary in `evidence/ms3/replay/holdout_effect.json`. After a run ends, the scorer tests each claimed variable once on the held-back months (2011 to 2019, a bar of 1.65 in the claimed direction) and drops the ones that fail. No agent sees those months or knows about the re-test. The "before" columns and the false claims after the re-test match the registered output; the signals found after the re-test are new.

| All 280 fresh cases | False-claim cases: own picks | After the re-test | Every signal found, of 160: own picks | After the re-test |
|---|---|---|---|---|
| Opus, free agent | 30 | 6 | 151 | 113 |
| Opus, free agent with rules | 16 | 1 | 127 | 95 |
| Opus, frozen design | 24 | 2 | 133 | 101 |
| Haiku, free agent | 35 | 8 | 154 | 114 |
| Haiku, free agent with rules | 14 | 1 | 116 | 88 |
| Haiku, frozen design | 18 | 1 | 117 | 87 |

- **The re-test removes most false claims and about a quarter of the real findings.** For the Opus free agent it removes 24 false-claim cases and 38 real findings.
- **Part of that loss is built into the suite.** Planted signals are sized by their target statistic on the held-back months (2.9, 2.3, 1.9), so a single test against 1.65 is expected to pass about 89%, 74% and 60% of them. The loss on real data would depend on how strong real signals are out of sample.
- **The re-test is an evaluation step today.** It is applied to every approach by the scorer. No run in research mode has it, so neither the pipeline nor a free agent gets credit for it as a product feature yet.

The dashboard has a switch for it ("Our re-test on unseen data": off shows each approach's own picks, on shows what passes), a tile for its effect on the free agent, and a before-and-after table.

### Results dashboard in the application

`/results.html` in the API (linked from the workspace sidebar) shows these results interactively: filter by experiment, model, kind of case and approach; combine models; see false claims before or after the holdout replay; a table with intervals and a CSV download; the registered paired tests; the screen, the flat-bar replay and the transcript audit. It reads one file of tier-level counts, `src/api/api/static/data/ms3_results.json`, built from the evidence files by `scripts/build_dashboard_data.py`. A test fails if that file is stale or holds a case id or a variable name. The page computes no test; it adds counts and shows a Wilson interval.

**Correction (18:13 ET).** The confirmation is 2,320 runs (1,200 on Opus, 1,120 on Haiku). An earlier version of this log and of the README said 2,200, an arithmetic slip; the cost table always counted 2,320.

**Database rows added (18:10 ET).** The confirmation runs were scored again with the database flag, now that the table accepts the `disciplined` framing, so their outcomes are in the local database (2,319 runs; the one invalid run has no outcome row). The scorer image was the one rebuilt for the twin tier. Rerunning the registered analysis on the re-scored files reproduces `results.json` and `analysis.md` byte for byte.

**Correction (18:00 ET).** The first version of this log and of the README gave the frozen design's count of cases with a false claim left after the holdout replay as 1 of 280. The registered output says 2 (one planted case and one decoy case). Both tables are corrected. The registered files were never wrong.

### The frozen design on gpt-6.1-sol, development suite (19 November)

Run 18:55 to 19:03 ET on 19 November, scored and tracked by 19:09: the harness with the frozen settings (`specs/harness_frozen.env`) and `LLM_MODEL=gpt-6.1-sol`, on the 60 cases of v3_dev, tag `gpt61frozen`. Harness image `316e2c7081cb` (the frozen image); code commit recorded `5522165`, where `src/harness` is identical to the tag `ms3-design-frozen`. 60 runs, none invalid, $1.69. Key id `21cff73737a6`. It is paired with the free agent on the same model, which ran on 12 November (key `0e6f751396d8`). W&B: [scorecard](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/jzxywlwr), [comparison](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/xnbqrk3f). Files: `data/runs/scorecard-gpt61frozen.json`, `data/runs/comparisons/0e6f751396d8-vs-21cff73737a6.json`.

| gpt-6.1-sol, 60 development cases | Free agent | Frozen design |
|---|---|---|
| Padding cases with a false claim, of 10 | 8 | 1 |
| No-signal cases with a false claim, of 20 | 1 | 0 |
| Planted signals found, of 40 (tiers 1 / 2 / 3 / padding) | 39 (10 / 9 / 10 / 10) | 37 (10 / 8 / 9 / 10) |
| Cases with a false claim left after the holdout replay, of 60 | 3 | 0 |
| Cost per case | $0.075 | $0.028 |
| Seconds per case | 66 | 34 |

- **The harness runs on a non-Claude model with no change.** Every run finished all seven stages.
- **Padding: seven cases changed, all in the frozen design's favour** (exact McNemar p = 0.016; difference -70 points, interval -87 to -27). The counts match Opus on the same cases (8 against 1, and 39 against 37 planted signals found).
- **Limits.** These are the development cases the design was chosen on, so the numbers flatter the design, as the Opus development numbers did. One run per case. gpt-6.1-sol has not been run on the fresh suites in either arm.

### Vendor harnesses as reference arms, development suite (19 November)

Run 20:23 to 21:16 ET on 19 November. Two more reference arms beside the free agent (OpenHands): Claude Code 2.1.329 and Codex CLI 0.165.0, each a vendor's own agent harness, each in a container that mounts one case read-only and its own run folder (`src/vendor_baseline`). Same task text as the free agent (`task-template:91027b2bd100`), reasoning effort medium, terminal and file tools only, web search, memory, settings files, plugins and MCP servers off. Each ran with the neutral brief and with the disciplined brief (the three rules in prose). Sign-in was by subscription, so Codex reports tokens and no cost; Claude Code reports a cost at API prices that was not billed. 60 cases of v3_dev, one run per case.

| 60 development cases | Padding cases with a false claim, of 10 | No-signal cases with a false claim, of 20 | Planted signals found, of 40 | Cases with a false claim left after the holdout replay | Cost per case | W&B |
|---|---|---|---|---|---|---|
| **Opus 5.5** | | | | | | |
| Free agent (OpenHands) | 8 | 2 | 39 | 4 | $0.099 | |
| Claude Code | 7 | 1 | 39 | 4 | $0.117 | [oi7wqutw](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/oi7wqutw) |
| Claude Code, disciplined brief | 0 | 1 | 37 | 0 | $0.125 | [e7njz76x](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/e7njz76x) |
| Frozen design | 1 | 0 | 37 | 0 | $0.072 | |
| **Haiku 5.5** | | | | | | |
| Free agent (OpenHands) | 7 | 1 | 40 | 4 | $0.004 | |
| Claude Code | 5 | 0 | 40 | 3 | $0.005 | [xpblcip2](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/xpblcip2) |
| Claude Code, disciplined brief | 0 | 0 | 31 | 0 | $0.007 | [q3rm9c24](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/q3rm9c24) |
| Frozen design (screen arm 32, the frozen settings) | 0 | 0 | 31 | 0 | $0.002 | |
| **gpt-6.1-sol** | | | | | | |
| Free agent (OpenHands) | 8 | 1 | 39 | 3 | $0.075 | |
| Codex CLI | 8 | 1 | 39 | 3 | tokens only | [ilhwah04](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/ilhwah04) |
| Codex CLI, disciplined brief | 0 | 0 | 28 | 0 | tokens only | [e3x57hpa](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/e3x57hpa) |
| Frozen design | 1 | 0 | 37 | 0 | $0.028 | |

Paired comparisons, vendor harness against the frozen design on the same model, padding false claims: Opus 7 to 1 of 10, six cases changed, all one way, exact McNemar p = 0.031 ([2wva6hq5](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/2wva6hq5)); Haiku 5 to 0, p = 0.062 ([v6g5zoxe](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/v6g5zoxe)); gpt-6.1-sol 8 to 1, p = 0.016 ([9cv3snwj](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/9cv3snwj)).

- **A vendor's own harness behaves like OpenHands.** With the neutral brief, Codex CLI made a false claim on exactly the cases where OpenHands did (12 of 60, no case changed). Claude Code differed from OpenHands on one padding case on Opus and two on Haiku, and found the same planted signals.
- **The disciplined brief works on a vendor harness too.** Claude Code with the three rules in its brief made no padding false claim on either model, and matches the frozen design on planted signals found (37 and 37 on Opus, 31 and 31 on Haiku). This is the pattern the confirmation showed for OpenHands on fresh cases.
- **The frozen design is the cheapest arm on every model.**
- **Codex with the disciplined brief makes no false claim and finds fewer signals than the frozen design.** It made no false claim on any of the 60 cases and found 28 of 40 planted signals, against 37 for the frozen design on the same model: nine cases changed, all in the frozen design's favour (exact McNemar p = 0.004, [r19mabe1](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/r19mabe1)). On Claude models the disciplined brief matched the frozen design on signals found; on gpt-6.1-sol it did not. The ChatGPT subscription reached its usage limit after 37 cases; the other 23 failed with no claim and were run again at 23:28 ET once the limit had reset.
- **Limits.** Development cases, one run per case, ten padding cases. The frozen design was chosen on these cases; the vendor harnesses were tuned on nothing. No vendor harness has run on the fresh suites.

### The harness as a Cloud Run job (19 November)

`deploy/cloudrun/harness-job`: one job, three containers per task (the harness, the test interface, Postgres as the log), one task per case. Images `harness-cloud`, `ti-cloud` and `log-cloud`, tag `5522165-cloud3`, built with Cloud Build. The job runs as the API's existing service account and reads the existing model key, so no access was changed. Execution `honest-alpha-harness-zxx5p` (21:18 ET): three cases of v3_dev on gpt-6.1-sol with the frozen settings, three of three tasks succeeded, about $0.09.

Checked against the laptop runs of the same cases (tag `gpt61frozen`): the same counted looks (13, 16 and 10), all ten planned-test statistics identical on every case, and identical claims. Each task's log was written to the bucket with one row per look, and the application role's attempt to update a row was refused ("permission denied for table tests"). Limits: Postgres lives for one task, so a count does not carry from one cloud run to the next; one service account for all three containers; the scorer still runs locally.

### Setup summaries in W&B, and a demo of one upload (20 November)

No new model runs on the test datasets. Two things were added so that the existing results are
easier to see.

**W&B.** The settings sweep in W&B held only our harness. `scripts/log_setups_wandb.py` now uploads
one run per setup, model and set of datasets (18 runs, group `setup-comparison`, job type
`setup-summary`), with the same result names as the sweep and three new config fields: `setup`,
`harness` and `role`. It reads the scored run folders and reproduces the counts in this log: on
the 280 new datasets with Opus, copy claimed 11, 1 and 7 of 40, and real signals found 111, 89 and
94 of 120, for no rules, rules in the prompt and our harness. It sends totals per kind of dataset
and passes the same answer-key check as the other uploads. The project now holds 100 runs.

`scripts/make_wandb_report.py` builds one report over those runs: the three setups on the 280 new
datasets, the extra baselines on the 60 practice datasets, and the settings study. The study
charts use the 32 setups of the balanced design only, so each bar averages 16 setups that differ
in one setting. The matched figures are: real signals found 66% with 10 ideas and 33% with 5;
copy claimed 19% with the re-test step on and 44% with it off; real signals found 49% with the
re-test step on and 50% with it off. The earlier workspace charts averaged all 42 setups, which
are not balanced, and gave 72% against 33% and 15% against 46%. The matched figures replace them
in the deck.

**Demo.** `make demo-upload` follows one dataset through research mode: it writes a table of 250
firms over 120 months with eight candidate variables, shows it in pandas, uploads it, runs our
harness with the locked settings on Haiku 5.5, and runs it a second time. One variable has a real
effect and one is a copy of it. On a fresh table (seed 51888) the run counted 14 tests. Both the
real variable (statistic 6.54) and the copy (5.38) cleared the pass mark on their own, the re-test
step dropped the copy (−0.54 with the real one held fixed), and the answer was the real variable
alone. The run took 17 seconds and $0.002 of model calls. The second run counted no new tests and
returned 14 repeats from the log. `demo/upload_demo.ipynb` is the same walk-through with the usual
analysis done first in pandas. This is a demonstration on one dataset we built. It is not a
benchmark result.

## What these runs cannot show

- **Differences smaller than about half a tier.** Tiers have 10 or 20 cases. Six cases changing one way are needed for p below 0.05; one case per tier is noise.
- **The development arms cannot show the kept design's performance without selection.** It was chosen on those 60 cases. The confirmation above is the one test on fresh cases, and it came out weaker than the development numbers.
- **The confirmation has 40 padding cases.** A 10-point difference there (7 against 11) is inside the noise of the test; the second runs moved the free agent from 11 to 14. For a true 10-point difference the exact test at this size has about 20% power. Reaching 80% takes 80 padding cases if every changed case goes one way, about 120 if one in six goes the other way, and about 170 if one in four does (computed by enumeration).
- **The fresh suites are now used.** Any further choice of settings made after reading the confirmation needs new cases before it can be tested.
- **Why the disciplined free agent did well is not known.** It may have counted honestly, or it may simply have claimed less. Its transcripts have not been audited for how many tests it ran against how many it reported.
- **What the conditional check costs when two real signals are correlated, beyond a first look.** The development and confirmation suites plant no such pair; the exploratory twin tier has 20 cases. On the ten padding cases the planted variable keeps a statistic of 2.30 or more net of its copy, against a rule of 1.96, so weaker real signals would be at risk.
- **What the half-sample sign checks cost on a signal present in part of the sample.** No tier has one.
- **Anything about open-weight models.** All three models are vendor models. On fresh cases the harness has run only on Claude; gpt-6.1-sol has run in the harness on the development suite only (19 November, under Exploration).

## Next steps

For milestone 4, in the order we would take them:

1. **Act on the confirmation.** Done once on 280 fresh cases; the primary claim was not confirmed on Opus. Three questions follow from it. First, audit the disciplined free agent's transcripts: count the tests it ran against the tests it reported, since an unenforced count is the product's stated risk. Second, recover detection in the pipeline (items 5 and 6), since both forms of discipline lose planted signals. Third, build a larger padding tier (120 to 170 cases) so a 10-point difference can be tested.
2. **Run the harness on a non-Claude model and on an open-weight model.** The client takes any provider; an open-weight model needs a hosted endpoint and a key. A first run on gpt-6.1-sol on the development suite is done (19 November, under Exploration). Both arms on the fresh suites with that model are still to run.
3. **Review and enlarge the tier with two real, correlated signals** (research core, Brandon). A first version exists (Exploration): 20 cases, where the frozen design misses one of the pair in 7 cases against 3 with counting only. It needs the owner's review, a label format that passes the sanity check, and about 100 cases.
4. **Robustness and the conditional check as their own container, run asynchronously.** Today they are steps inside the one harness container. As a separate worker fed by a queue they would hold no model key, and the hypothesis step could then be given no route to the test interface, so "the idea step sees no returns" would be enforced by the network. The data that motivates it: these two stages are where the measured gain came from, they make no model call (the conditional check) or one short one (robustness), and their inputs and outputs are already files (`05_robustness.json`, `06_conditional.json`). One constraint: every check is a counted look, so the final bar must be read after all of them have finished.
5. **A holdout stage inside the harness with a lower first bar.** Three planted effects between 2.16 and 2.74 failed a bar of 2.81; a confirmation on untouched months is the designed way to recover such signals.
6. **Design by code.** The design role's only freedom is the number of groups, which is itself a way to fish, and it caused the one run that failed closed.
7. **An arm with neutral audit wording**, to separate the two-sided rule from the audit's reaction to it (observation 8).
8. **Counting across runs, measured directly:** a code-only attacker that retests every candidate under a new specification each round, once with a fresh count per round and once with one shared count. It needs no model.
9. **Replay of stored runs for rule changes.** The decision rules act after the model's ideas exist, so a rule or a threshold can be re-evaluated on saved hypotheses with no new model call. This also removes run-to-run noise, and it is where a W&B sweep over thresholds would fit.
10. **More no-signal cases, a tier with a signal in part of the sample, and renamed variables across runs** (research core).

## Regenerating the committed results

```bash
make score RUNS='data/runs/r-v3dev-*'
uv run --project src/scorer --frozen --with matplotlib python docs/figures/ms3_results.py   # results.json and evolution.png
make compare BASELINE=<key id> VARIANT=<key id> RUNS='data/runs/r-v3dev-*'                    # one comparison file and W&B run
```

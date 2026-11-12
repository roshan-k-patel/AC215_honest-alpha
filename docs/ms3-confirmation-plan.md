# Confirmation experiment: plan

Status: **draft, written 12 November 2026, 11:50 ET.** It becomes the registered plan when the commit that freezes the design is tagged `ms3-design-frozen`. Nothing in sections 3 to 6 may change after that tag, and no held-out case is built or looked at before it.

## 1. What is being confirmed, and why a separate experiment is needed

Every result so far comes from the 60 cases of suite v3_dev. The design was chosen on those cases, and a tier there has 10 or 20 cases, so most differences are within noise (two identical arms disagree on about one case per tier). A claim about the design needs cases that played no part in choosing it, and enough of them.

The claims:

- **H1.** On no-signal cases the frozen design makes a false claim less often than the free agent.
- **H2.** On padding cases (a real signal beside a correlated copy) the frozen design makes a false claim less often than the free agent.
- **H3.** The conditional check is what removes padded claims: the frozen design makes fewer false claims on padding cases than the harness with counting alone.
- **Cost.** The frozen design finds fewer planted signals than the free agent. This is estimated, with an interval. It is a cost to report and has no pass or fail.

## 2. Steps before any held-out case exists

| Step | What | Check |
|---|---|---|
| A1 | The neutral audit wording becomes the baseline audit prompt (decided by the rule in the experiment log). | Prompt hash recorded |
| A2 | Audit prompt: remove the criterion "only just above the bar after many looks", which penalises the count a second time, and say that a false claim and a missed predictor are both errors. Design prompt: remove the phrase that contradicts "plan every hypothesis". (`value_weighted` stays in the robustness schema: it is a documented placeholder for when the test interface has value weights, and the harness refuses it today with a test.) | Unit tests |
| A3 | Every run records the test interface's settings (significance level, two-sided, look cap, interface version). The harness stops if it cannot read them. | Unit test |
| A4 | Logging: the ledger opens on uploaded data; the dataset page shows earlier looks, the current bar and the runs; a run on uploaded data says how many looks the data had before and after. | API tests, browser check |
| A5 | One command per arm that runs, scores, indexes for search, tracks in W&B and archives the run folders to the private bucket (`make arm`). | Stub run end to end |
| A6 | An independent review of the diff by an agent that did not write it. `make check` passes. | Report in the experiment log |
| A7 | Tag `ms3-design-frozen`. Record the commit, the prompt and schema hashes, and the image ids. | Tag pushed |
| B | The frozen design on the 60 development cases, on Opus and on Haiku. | Pass rule below |

**Pass rule for step B, fixed now:** on Opus the frozen design makes no false claim on the no-signal tier, at most one on the padding tier, and finds at least 35 of the 40 planted signals (the neutral-wording arm found 37). If it fails, the design is not frozen, the cause is found on development cases, and the held-out suite stays unbuilt.

## 3. Data

| Suite | Spec | Cases | Use |
|---|---|---|---|
| v3_holdout | `specs/suite_v3_holdout.yaml` (written with v3_dev, never built) | 120: 40 no-signal, 20 in each of tiers 1 to 3, 20 padding | Built once, after the tag |
| v3_null | `specs/suite_v3_null.yaml` (new: v3 settings, no-signal tier only, its own seed namespace) | 80 no-signal | Built once, after the tag |

Together: 120 no-signal cases, 60 planted cases in tiers 1 to 3, 20 padding cases. Each build passes the generator's sanity and verify checks and is pushed to the DVC remote; build ids go in the experiment log. No arm is run on a suite whose checks fail.

Why 120 no-signal cases: the free agent's rate has been 5 to 10%. Six cases changing one way give p below 0.05; at 7.5% that needs about 80 cases for an 80% chance, and 120 gives room.

## 4. Arms

All on the same 200 cases, neutral brief, reasoning effort medium, one code commit.

| Arm | Model | Replicates | Purpose |
|---|---|---|---|
| Free agent | Opus 5.5 | 2 | The comparison, and how much it varies run to run |
| Harness, counting only (stated direction, no conditional check) | Opus 5.5 | 1 | H3 |
| Frozen design | Opus 5.5 | 2 | H1, H2, cost |
| Free agent, frozen design | Sonnet 5.5 | 1 each | Does it hold on a middle model |
| Free agent, counting only, frozen design | Haiku 5.5 | 1 each | Does it hold on a small model |

Optional, on the OpenAI key: free agent and frozen design on gpt-6.1-sol, held-out suite only.

## 5. Analysis, fixed in advance

- **Unit:** the case. Two arms are paired on the cases both ran with a valid claim. Primary comparisons use replicate 1 of each arm.
- **Primary tests:** H1 on the 120 no-signal cases, H2 on the 20 padding cases; exact McNemar, two-sided; Holm correction across the two; 5% level.
- **Secondary:** H3 on the 20 padding cases. The difference in planted signals found (80 planted) with a 95% interval for paired proportions. False claims left after the scorer's holdout replay. The same comparisons on Sonnet and Haiku, reported as replications with no pooling across models. Agreement between replicates. For the free agent, the share of no-signal cases with a false claim in either of its two runs, against the frozen design in either of its two: what rerunning buys each of them. Cost and time per case.
- **Invalid runs:** a run that stops closed has no claim. The pair is dropped from the primary test and counted. Sensitivity analysis: treat an invalid frozen-design run as "no claim".
- **Infrastructure failures** (network, machine sleep): the case is relaunched once with `--retry-failed`, under a new evaluation family. Any relaunch is listed.
- **No peeking:** arms run to completion before any is scored. No setting, prompt, schema or code changes after the tag. If a defect is found during the runs, the experiment stops, the defect and every result obtained so far are reported, and the held-out suite counts as used.
- **What would count against the design:** H1 or H2 failing, or the frozen design finding fewer than 70% of the planted signals.

## 6. What is recorded

| Item | Where |
|---|---|
| This plan, frozen | git, tag `ms3-design-frozen` |
| Suite build ids, sanity and verify output | experiment log; DVC |
| Every run: `run.json` (key fields, parameters, test interface settings, family, looks, bar), stage files, transcript, claim | run folder; archived to the private bucket after each arm |
| Every test | Postgres, append-only |
| Outcomes | `outcome.json` per run (private); tier-level counts in `evidence/ms3/confirm/results.json` |
| Scorecards and comparisons | W&B, one run each, group `confirm`; comparison files and the ledger in `evidence/ms3/confirm/` |
| Deviations from this plan | experiment log, section "Deviations", written when they happen |
| Cost per arm | `run.json` usage, summed in the experiment log |

## 7. Budget

Anthropic spend so far: $36.92 (client library's price table). Ceiling for this plan: $165 in total, which leaves about $35 of a $200 credit. Arms stop being launched when the tracked total reaches the ceiling.

| Item | Runs | Estimate |
|---|---|---|
| Step B, development check, Opus and Haiku | 120 | $4.40 |
| Free agent, Opus, 2 replicates | 400 | $40 |
| Counting only, Opus | 200 | $14 |
| Frozen design, Opus, 2 replicates | 400 | $28 |
| Free agent and frozen design, Sonnet | 400 | about $17 (to be checked on one case first) |
| Three arms, Haiku | 600 | $1.60 |
| **Total new** | 2,120 | **about $105** |

Expected total about $142. The remaining room under the ceiling (about $23) is for relaunches and for one or two development-suite variants that change the structure of a schema, which is the one lever not yet tested.

## 8. Order and time

A1 to A7 and B: about 1 hour. Suite builds: about 55 minutes, one after the other. Arms: about 2 hours at four cases at a time. Scoring, analysis, figure, log, README, redeploy: about 1 hour. The machine must stay awake and on power throughout; run folders are archived after each arm so an interruption loses at most one arm.

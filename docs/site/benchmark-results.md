# Benchmark results

These are the aggregate results of the confirmation runs: three setups on the same 280 fresh synthetic datasets, on two models. Every figure is a count over a group of datasets. [Benchmark method](benchmark.html) describes the datasets, the setups and the scoring.

## What was run

| Item | Value |
|---|---|
| Datasets per setup and model | 280: 120 with nothing to find, 120 with one planted signal, 40 with a planted signal and a correlated copy |
| Setups | Free agent, agent with written rules, Honest Alpha's pipeline |
| Models | Claude Opus 5.5 (the larger model) and Claude Haiku 5.5 (the smaller model) |
| Runs per dataset | One per setup and model, plus a second run of the free agent and the pipeline on 160 datasets with the larger model |
| Invalid runs in these six groups | 0 |

The runs took place after the design was frozen. The figures come from the registered analysis in `evidence/ms3/confirm/` and from `docs/ms3-experiment-log.md`.

## Who reports a test count

A test count is the number a reader needs to judge a result. An audit of the transcripts of all 1,120 agent runs looked for a stated test count in each run's claim notes.

| Runs that state a test count, of 280 | Free agent | Agent with written rules | Honest Alpha |
|---|---|---|---|
| Larger model | 37 | 264 | Every run |
| Smaller model | 14 | 11 | Every run |
| Of the runs that stated a count, those that had seen far more results than the count (larger / smaller model) | 12 / 8 | 2 / 0 | Does not apply |

In the pipeline the server logs each test, so a count exists for every run on every model. In the two agent setups the count exists only when the agent writes it down.

## Datasets with a false claim

A dataset counts here when the run claimed at least one variable that has no planted effect.

| Datasets with a false claim, of 280 | Free agent | Agent with written rules | Honest Alpha |
|---|---|---|---|
| Larger model | 30 | 16 | 24 |
| Smaller model | 35 | 14 | 18 |

The same counts by kind of dataset:

| Kind of dataset | Model | Free agent | Agent with written rules | Honest Alpha |
|---|---|---|---|---|
| Nothing to find, of 120 | Larger | 7 | 10 | 9 |
| Nothing to find, of 120 | Smaller | 7 | 9 | 6 |
| One signal, of 120 | Larger | 12 | 5 | 8 |
| One signal, of 120 | Smaller | 13 | 2 | 6 |
| Correlated copy, of 40 | Larger | 11 | 1 | 7 |
| Correlated copy, of 40 | Smaller | 15 | 3 | 6 |

Paired on the same 280 datasets, Honest Alpha against the free agent gives 24 against 30 on the larger model (exact McNemar p = 0.263) and 18 against 35 on the smaller model (p = 0.002).

## Planted signals found

A dataset counts here when the run found every planted signal in it, with the right direction. 160 of the 280 datasets hold a planted signal.

| Datasets with every planted signal found | Free agent | Agent with written rules | Honest Alpha |
|---|---|---|---|
| Larger model, of 160 | 151 | 127 | 133 |
| Smaller model, of 160 | 154 | 116 | 117 |
| Larger model, one-signal datasets only, of 120 | 111 | 89 | 94 |
| Smaller model, one-signal datasets only, of 120 | 114 | 86 | 81 |

On the one-signal datasets the pipeline found 14.2 percentage points fewer than the free agent on the larger model (95% interval -21.3 to -7.9) and 27.5 points fewer on the smaller model.

## What the rising bar does

This is a replay with no model call and no new test. Every pipeline run saves the statistic of each test it ran. The replay recomputes the claims of the same runs with the bar fixed at 1.96.

| 120 datasets with nothing to find | Larger model | Smaller model |
|---|---|---|
| False claims with the bar rising, as run | 9 | 6 |
| False claims with the bar fixed at 1.96 | 47 | 45 or 46 |

| 120 one-signal datasets | Larger model | Smaller model |
|---|---|---|
| Signal found with the bar rising, as run | 94 | 81 |
| Signal found with the bar fixed at 1.96 | 113 or 114 | 101 or 113 |

Where two figures are given, the first keeps the removals made by the run's later checks and the second claims every result at 1.96 or above. With a fixed bar the larger model's runs would have made a false claim on about 39% of the datasets with nothing to find, against 7.5% as run. The fixed bar would also have found 19 or 20 more of the 120 planted signals.

## After the held-back check

After a run ends, the scorer tests each claimed variable once on the held-back months and drops the claims that fail. It applies this to every setup. No agent sees those months.

| All 280 datasets | False-claim datasets, as claimed | After the check | Every signal found (of 160), as claimed | After the check |
|---|---|---|---|---|
| Larger model, free agent | 30 | 6 | 151 | 113 |
| Larger model, written rules | 16 | 1 | 127 | 95 |
| Larger model, Honest Alpha | 24 | 2 | 133 | 101 |
| Smaller model, free agent | 35 | 8 | 154 | 114 |
| Smaller model, written rules | 14 | 1 | 116 | 88 |
| Smaller model, Honest Alpha | 18 | 1 | 117 | 87 |

The check removes most false claims and about a quarter of the real findings. Part of that loss is built into the suite. The planted signals are sized so that one test on the held-back months passes about 89%, 74% and 60% of them at the three strengths.

## The registered primary test

The plan named one primary test before the runs: on the 40 datasets with a correlated copy, the pipeline makes a false claim less often than the free agent, on the larger model.

| Model | Free agent | Honest Alpha | Difference | Exact McNemar p | Result |
|---|---|---|---|---|---|
| Larger | 11 of 40 | 7 of 40 | -10 points (95% interval -21.4 to +0.8) | 0.125 | Not confirmed |
| Smaller | 15 of 40 | 6 of 40 | -22.5 points (95% interval -36.2 to -8.4) | 0.004 | Confirmed |

The agent with written rules made a false claim on 1 of 40 of these datasets on the larger model and 3 of 40 on the smaller model. On the larger model that is fewer than the pipeline's 7 (p = 0.031). On the smaller model the difference from the pipeline's 6 is within noise (p = 0.453).

## What the results support

- **Both disciplined setups had fewer false-claim datasets in total than the free agent.** False-claim datasets fell from 30 to 16 and 24 on the larger model and from 35 to 14 and 18 on the smaller model. The pipeline's reduction on the larger model, 30 to 24, is within noise.
- **On datasets with nothing to find, the three setups were close.** The counts were 7, 10 and 9 of 120 on the larger model and 7, 9 and 6 on the smaller model. By the rules of the registered plan, the result counts against the pipeline's design on both models.
- **The rising bar does what it is meant to do inside the pipeline.** In the replay, the same runs with a fixed bar make at least five times as many false claims on datasets with nothing to find.
- **Written rules did about as well as the pipeline on that measure.** The agent with written rules had fewer false-claim datasets than the pipeline on both models.
- **Self-reporting of the count varied sharply by model.** With the same written rules, the larger model stated its count in 264 of 280 runs and the smaller model in 11. The smaller model's false-claim count stayed low, at 14 of 280 datasets. A reader of its reports still cannot tell how many tests stood behind them.
- **The disciplined setups found fewer planted signals.** The pipeline found every signal in 133 and 117 of 160 datasets, the agent with written rules in 127 and 116, and the free agent in 151 and 154.
- **The pipeline cost less per dataset.** The model cost was $0.068 per dataset for the pipeline, $0.098 for the free agent and $0.110 for the agent with written rules on the larger model. On the smaller model it was $0.002, $0.004 and $0.005.

What the pipeline adds over written rules in these runs is the record. The count is enforced and can be checked in the ledger for every run. These runs do not show a lower false-claim rate for the pipeline than for an agent that follows written rules.

## Limitations

- **Synthetic data.** Returns are shuffled and effects are planted. The base returns are simulated. The results describe process discipline under a known truth and say nothing about findings on real data.
- **Two models from one provider.** The fresh datasets were run on Claude Opus 5.5 and Claude Haiku 5.5 only. The two models are reported separately and never pooled.
- **One run per dataset.** A second run of the free agent and the pipeline on the larger model covered the 160 datasets with nothing to find or a correlated copy. In it the free agent's false claims on the 40 correlated-copy datasets moved from 11 to 14, and the primary test gave p = 0.016. The plan named the first run as the test.
- **Forty datasets with a correlated copy.** A 10-point difference at that size is inside the noise of the test.
- **Settings were chosen on development datasets.** The development suite overstated the pipeline. On its 10 correlated-copy datasets the pipeline made 1 false claim and the free agent 8. On the 40 fresh ones the counts were 7 and 11.
- **The transcript audit rests on patterns.** It counts patterns in commands and output. A test run inside a script and never printed is not seen. Nothing enforced the written rules.
- **The replay is a recomputation.** Results between 1.96 and a run's own bar never reached the run's later checks, so the fixed-bar figures are an upper bound for a pipeline that kept those checks.
- **The held-back check is an evaluation step here.** The scorer applied it to every setup after the runs. It is separate from the held-back check a researcher can open on their own dataset.
- **The fresh datasets are now used.** Any new setting needs new datasets before it can be tested.

## Next

- [Benchmark method](benchmark.html)
- [The held-back check](held-back-check.html)
- [Ledger tables](ledger.html)

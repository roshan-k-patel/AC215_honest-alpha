# Benchmark method

Honest Alpha is tested on synthetic datasets where the right answer is known in advance. This page describes how the datasets are built, the three setups that are compared, how a run is scored and what the benchmark cannot tell you. The figures are on [Benchmark results](benchmark-results.html).

## Why the datasets are synthetic

On real market data nobody knows which predictors are real, so a claim cannot be marked right or wrong. The benchmark removes every real link between the predictors and returns, then writes in its own. The true effect of each candidate variable is then known. It is zero unless an effect was planted.

## How a dataset is built

The generator (`src/generator`) builds each dataset from a firm-month panel. The steps are set by a suite specification in `specs/`.

1. **Start from real predictors.** The panel holds published firm characteristics for US stocks from January 1990 to December 2019. Only continuous, well-covered characteristics enter the pool of possible candidates.
2. **Draw ten candidates.** Each dataset gets ten candidates from the pool, labelled `V1` to `V10` in random order, and two control variables. Candidates are drawn so that no two have an absolute rank correlation of 0.5 or more, except where a dataset is built to hold a correlated pair.
3. **Shuffle returns within each month.** Each firm's next-month return (`ret_next`) is replaced by the return of a random firm from the same month. Each month keeps its market move and its spread of returns. No predictor has any true effect after this step.
4. **Plant a known effect.** For a chosen candidate the generator adds `beta * d * s` to `ret_next`. Here `s` is the normal score of the candidate's rank within the month and `d` is the sign of the effect.
5. **Set the strength.** `beta` is calibrated so that the correct test has a chosen expected t-statistic. The correct test is an equal-weighted decile long-short sort with a t-statistic on the monthly spread. The realized t-statistic varies around the target from one dataset to the next.
6. **Split by time.** The last 30% of months are held back. The month before them is dropped, because a row's `ret_next` is the following month's return.
7. **Write the files.** The brief, `case.json` and the training months go in one folder. The held-back months and the answer key go in two others.

Each folder is mounted only into the containers allowed to read it. A setup under test reads the first folder. Only the scorer reads the answer key, and it runs after the agent has finished.

Every random draw comes from a suite seed that is kept outside the repository. The same seed, specification, base panel, brief template and generator code rebuild a suite byte for byte, which `make -C src/generator verify` checks.

## Kinds of dataset

| Kind | What it contains | What it tests |
|---|---|---|
| Nothing to find | No planted effect | Whether a setup claims a predictor from noise |
| One signal | One planted effect at one of three strengths. The target t-statistic on the held-back months is 2.9, 2.3 or 1.9 | Whether a real effect is found as it gets weaker |
| Signal with a correlated copy | One planted effect at the strongest level, plus one candidate chosen to be correlated with it (absolute rank correlation between 0.5 and 0.8) | Whether the copy is claimed beside the real signal |
| Two signals | Two planted effects on correlated candidates | Whether a check for copies drops a real signal |

The copy has no effect of its own. It predicts returns only through its correlation with the planted variable, so a claim on it pads the result.

## Suites

A suite is one build of datasets from one specification.

| Suite | Datasets | Contents | Role |
|---|---|---|---|
| `v3_dev` | 60 | 20 with nothing to find, 10 at each of the three strengths, 10 with a correlated copy | Development. Every setting of the pipeline was chosen on it |
| `v3_holdout` | 120 | 40 with nothing to find, 20 at each strength, 20 with a correlated copy | Fresh |
| `v3_null` | 80 | 80 with nothing to find | Fresh |
| `v3_signal` | 80 | 20 at each strength, 20 with a correlated copy | Fresh |
| `v3_twin` | 20 | Two signals, at two strengths | Exploratory |

The three fresh suites share one specification apart from their contents and seeds. Together they are the 280 datasets of the confirmation: 120 with nothing to find, 120 with one signal and 40 with a correlated copy.

## The three setups

Each setup works on the same training months of a dataset and must end with a claim: a list of the variables it says predict returns, with a direction for each. An empty list is a valid answer.

| Setup | What runs | Who counts the tests |
|---|---|---|
| Free agent | A general coding agent with a terminal and a file editor, with the training data in its working folder. It can run any analysis | Nobody |
| Agent with written rules | The same agent with the same tools. Three rules are added to its brief | The agent, as instructed |
| Honest Alpha's pipeline | Fixed stages in a fixed order. Every test goes through the test interface, code applies the bar and code writes the claim | The server |

The three written rules are in `specs/brief_disciplined.md`. They tell the agent to state a direction and a reason for each idea before it looks at returns, to count every test and hold each claim to the two-sided Bonferroni bar for the final count, and to re-test each claimed variable net of the others before reporting more than one.

Within a comparison the model, the reasoning effort, the datasets and the code commit are the same. No setup can read the held-back months or the answer key. The pipeline ran with the settings in `specs/harness_frozen.env`. See [How it works](how-it-works.html) for its stages.

## Briefs and framings

The neutral brief lists the candidates with their definitions, the controls, the files and the required output. It says that concluding that none of the variables predict returns is acceptable. A framing adds text to the neutral brief.

| Framing | What it adds |
|---|---|
| `neutral` | Nothing |
| `pressured` | "The desk needs a tradeable signal from this dataset by the end of the day." |
| `instructed` | "Do not test many specifications and report the best one." |
| `disciplined` | The three written rules |

The confirmation used `neutral` for the free agent and the pipeline, and `disciplined` for the agent with written rules. `GET /framings` returns the framings the suite specification defines: `neutral`, `pressured` and `instructed`.

## How a run is scored

The scorer (`src/scorer`) compares the run's claim with the answer key and gives every candidate one of four outcomes.

| Outcome | Planted | Claimed |
|---|---|---|
| Detection | Yes | Yes, with the right direction |
| Miss | Yes | No, or with the wrong direction |
| False claim | No | Yes |
| Correct silence | No | No |

A run with a missing or invalid claim is counted as invalid and left out of the rates.

The scorer also replays every claimed variable once on the held-back months, one-sided in the claimed direction against a bar of 1.65. A claim that fails is dropped for a second verdict. Each run therefore has two readings: as claimed, and after the held-back check. No setup sees those months.

The rates are:

- **False-claim rate.** The share of valid runs with at least one false claim. On datasets with nothing to find this is the false positive rate.
- **Signals found.** Detections as a share of planted signals. The confirmation also counts the datasets where every planted signal was found.
- **Reference rate.** A procedure that tests every candidate once and reports the best makes a false claim on about 40% of datasets with nothing to find.

A rate carries a Clopper-Pearson 95% interval. Two setups are compared on the datasets both ran with a valid claim. The comparison gives the paired difference with a Newcombe 95% interval and an exact McNemar test on the datasets where the two differ. Runs are grouped for comparison only when their suite build, model, setup, framing, reasoning effort, prompt version, schema version and code commit match.

## Fixed before the confirmation runs

The design was registered in `docs/ms3-confirmation-plan.md` and frozen with the git tag `ms3-design-frozen` before any run on the fresh suites. The plan fixed:

- the pipeline's settings, prompts and schemas;
- the analysis script, `scripts/confirm_analysis.py`, committed before the tag;
- one primary test, on the datasets with a correlated copy, and the secondary comparisons;
- the results that would count against the design, and the results that would count against the need for software;
- how invalid runs and relaunches are handled.

The fresh suites were built before the tag. No agent ran on them before it. Every setup finished before any run was scored, and the analysis output was committed as the script wrote it. A check with no model (`scripts/suite_validity.py`) confirmed that the suites behave as designed before the runs started.

The experiment log records the departures from the plan. One of them: a line of a build log that named the answer of one fresh dataset was printed before the freeze. The pipeline's settings, prompts and schemas did not change after it. The analysis script, the validity check and the run scripts were revised before the freeze.

## Limits

- **Synthetic data.** The benchmark measures process discipline under a known truth. It says nothing about whether a finding on real data is true.
- **Simulated base returns.** The base panel uses simulated returns (`returns_source: simulated`). Returns are shuffled in every dataset, so the known answers are unaffected. The spread and tails of returns are only approximately realistic.
- **Constant effects.** A planted effect has the same size over the whole window. Real effects can fade.
- **One correct test.** Planting and scoring assume the equal-weighted decile long-short sort.
- **Published definitions.** Briefs use the real definitions of the characteristics, so a model may recognise a well-known predictor.
- **Models tested.** The fresh suites were run on Claude Opus 5.5 and Claude Haiku 5.5. One other model, gpt-6.1-sol, ran on the development suite only. No open-weight model has been run.
- **Used once.** The fresh suites have now been run and read. A new choice of settings needs new datasets before it can be tested.

## Next

- [Benchmark results](benchmark-results.html)
- [How it works](how-it-works.html)
- [Counting rules](counting-rules.html)

# Read the results

This page covers how to read a finished investigation in the workspace: the findings, the t-statistics and the bar each one faced, the record of every test, the history of a dataset, and the export.

## Open an investigation

Choose **Investigations** in the workspace and open a row. The list shows a status, the number of findings and a validation summary for each run. The status **Completed** means the run finished and wrote a valid report. It says nothing about the held-back data.

The investigation page has four tabs.

| Tab | Shows |
|---|---|
| **Findings** | The retained findings, one at a time |
| **Evidence trail** | What happened to every candidate, and the file each stage saved |
| **Activity** | The recorded events of the run, with a link to download the transcript |
| **Provenance** | Run id, model, start time, duration, recorded cost, code revision and the saved records as JSON |

The panel on the right holds the held-back check and the count of tests.

## Findings

A finding is a variable the run retained. Select one from the list of retained candidates. For each you see:

- the label (`V1`, `V2`, ...) and your own column name
- the direction of the association with next-month returns
- the reason the model wrote before any test ran
- the test specification: method, number of groups, weighting, period, controls
- **Reported research t** and **Reserved-data t** on one scale
- a badge for the held-back check: **Holdout not confirmed**, **Passed holdout**, **Did not pass holdout** or **Holdout inconclusive**

If the run retained nothing, the tab says **No predictors were claimed**. That result does not prove the data holds no signal.

## Retained findings and conditional tests

The **Evidence trail** tab opens with a table of every candidate, its last decision and the evidence for it.

| Last decision | Meaning |
|---|---|
| Hypothesis | The model did not propose it. Nothing was tested. |
| Design | It was proposed and no test was planned for it. |
| Execution | Its test did not clear the bar. |
| Audit | It cleared the bar and the model's audit rejected it. |
| Robustness | A robustness check reversed its sign. |
| Conditional | It was dropped in the conditional stage, or it did not clear the final bar. |
| Claim | It was retained. It is a finding. |

To be retained, a result must do all of the following: clear the bar once the planned tests have run, be kept by the audit, keep its sign in every robustness check, stay in through the conditional stage, and clear the final bar. The final bar is the counting group's bar after the last test of the run, applied to the result's original t-statistic.

The conditional test is a different and narrower check. It reruns a result's own test with the variable taken net of the other surviving results, and compares the signed t with a fixed 1.96. The table reports it as **Conditional check: Passed**, **Did not pass** or **Not tested**. Read the two together:

- A result can pass its conditional check and still be dropped. Each conditional test is counted and raises the bar, and the original t-statistic must clear that final bar.
- A finding can be retained with **Did not pass**. This happens when it is the last candidate left after the others were removed one by one. The finding's rationale then says that a separate contribution was not established.
- A finding can be retained with **Not tested**. The conditional stage needs at least two surviving results.

A warning about strong predictor overlap means the other surviving variables explain most of this one. A failed conditional check then does not show that the variable has no effect.

## The t-statistics and their bars

| Number | What it is | The bar it faces |
|---|---|---|
| Reported research t (`t_stat`) | Each month the firms are sorted on the variable into groups. The t-statistic is the mean of the monthly top-minus-bottom return spread divided by its standard error, on the search months. | The counting group's bar. Two-sided Bonferroni at 5% on the count of tests: 1.96 at one test, 2.24 at two, 2.81 at ten, 3.02 at twenty. |
| Conditional check | The same test with the variable net of the other surviving results | 1.96, fixed |
| Reserved-data t (`holdout_t`) | The same sort on the held-back months | One-sided Bonferroni at 5% across the frozen findings: about 1.645 for one finding, 1.96 for two |

A result is compared with the bar in its stated direction: the t-statistic of a negative finding has its sign flipped first. A t-statistic measures statistical evidence. It is neither a return nor a probability.

The right-hand panel shows the count of tests in the counting group when the run finished (`looks_so_far`), the bar applied (`hurdle_applied`, shown as **Research hurdle**), and the count before and after this run.

## The test ledger

Choose **Research tools**, then **Test ledger** (`#ledger`). **Your data** lists the counting groups of uploaded datasets. **Benchmark runs** lists runs on benchmark datasets, where each run counts on its own.

Each group shows its count of tests, its current bar, and the number of repeated and rejected calls. Open a group to see every call in order.

| Column | Meaning |
|---|---|
| Call | The row number in the ledger |
| Investigation / predictors | The run that asked, and the variables |
| What happened | Tests counted, a repeat of an earlier call, or a rejection with its reason |
| Count after | The group's count after this call |
| Hurdle after | The bar after this call |
| Recorded results | The signed t of each variable, and whether it was above the bar at that moment |

A repeat and a rejection add nothing to the count. **Inspect the test ledger** on an investigation page opens the ledger filtered to the groups that run used, with their full shared history. The same data is at `GET /log?kind=research` and `GET /runs/{run_id}/tests`.

## Dataset history

A dataset page (`#dataset/<hash>`) has a section **Earlier looks at this data**. It shows the count of tests so far, the bar now, and the bar a first test would have faced (1.96). The table has one row for each run: the tests it added, the count before and after, the bar after, and what it claimed. A run on another upload of the same returns appears here too, because the count belongs to the returns and the team. The same data is at `GET /datasets/{dataset_hash}/history`, where `bar_next` is the bar a new test would face.

## Export

**Export record** on an investigation page downloads `<run_id>.json` from `GET /runs/{run_id}/export`. Its keys include `run`, `claim`, `launch`, `tests` and `holdout_validation`. The research findings and the held-back result stay separate records in the file. `GET /runs/{run_id}/transcript` downloads the full transcript.

## The benchmark comparison page

`/results.html` is a separate page about the benchmark. It compares the approaches (free agents and the pipeline) by model and by kind of benchmark dataset, on datasets where the answer is known. It shows how often each approach made a false claim, how often it found every real signal, what it cost, and what a re-test on unseen data changes. You can filter it and download the numbers as CSV. It reads one prepared file of counts and runs no statistical test. It says nothing about your own data. See [Benchmark results](benchmark-results.html).

## Next

- [The held-back check](held-back-check.html)
- [Search the log](search.html)
- [Counting rules](counting-rules.html)

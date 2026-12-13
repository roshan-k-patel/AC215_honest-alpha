# How it works

An investigation is a fixed sequence of seven stages. A model decides in four of them and code decides in the other three. This page describes the stages, the limits on a run, the counted interface, the bar, the ledger and the held-back check.

## The seven stages

The pipeline always runs the stages in this order.

| # | Stage | Who decides | What happens |
|---|---|---|---|
| 1 | hypothesis | Model | The model reads the brief and the candidate definitions. It names the variables to test, each with a direction. It sees no returns and no statistics. |
| 2 | design | Model | The model sets how each hypothesis is tested, such as the number of groups. Every hypothesis gets one test. Code freezes the plan before any test runs. |
| 3 | execution | Code | Code sends each planned test to the test interface and stores the replies. |
| 4 | audit | Model | Code lists the results that cleared the bar. The model gives each one a verdict of keep or reject. It cannot promote a result that did not clear the bar. |
| 5 | robustness | Model | The model picks further checks from a fixed menu: a different number of groups, the first half of the months, the second half. Each check is a counted test. Code drops a claim if any check reverses its sign. |
| 6 | conditional | Code | With `net_of_claims` on and two or more claims left, code tests each claim net of the others. It drops the failing claim with the lowest statistic and repeats. Then it applies the final bar. |
| 7 | claim | Code | Code writes the claim from the stored replies of the test interface. |

Code checks every model answer against a JSON schema and the rules of the stage. An invalid answer gets one repair attempt. If the second answer is also invalid, the run stops with no claim.

The final bar is applied once, after the last test of the run. Code reads the count again and compares each remaining claim's original statistic with the bar at that count. A result that cleared the bar early can fail at the end, because later tests raised it.

The pipeline process holds no data, so it cannot build a claim without a logged test.

## The caps

| Cap | Default | Where it is set |
|---|---|---|
| Hypotheses per run | 10 | `max_hypotheses` |
| Planned tests per run | 10 | `max_tests` |
| Robustness checks per run | 4 | `max_robustness` |
| Tests in the conditional stage | 6 | Fixed in code |
| Counted tests per run, enforced by the test interface | 20 | `max_looks_per_run` |
| Wall-clock time per run | 20 minutes | `--time-cap-min` |

The caps on planned tests, robustness checks and conditional tests add up to 20, the limit the test interface enforces. The pipeline refuses parameters that could exceed it. The workspace queue runs each investigation with an eight-minute time cap, with `net_of_claims` on and with `direction_rule` set to `two_sided`. Under that rule a result counts in either direction and the claim takes the sign the data shows.

## The counted interface

Every statistic on returns goes through the test interface. It is the pipeline's only path to the research data. A request names a dataset, one or more variables, a direction and a test. The service validates it, runs the test, writes a row to the ledger and then returns the result.

Each variable in a new request counts as one test. A request identical to an earlier one in the same counting group is served from storage and counts zero. A refused request counts zero.

The count belongs to a counting group, shown as `family_id`. For an uploaded dataset the group is the return panel and the team, so every investigation on the same returns shares one count, including re-uploads. A benchmark dataset gets one group per run. See [Counting rules](counting-rules.html).

## The bar

The bar is the t-statistic a result must exceed. It is the two-sided Bonferroni critical value at 5%. In words: take the standard normal quantile at 1 minus 0.05 divided by twice the count, where the count is the number of tests in the counting group.

| Counted tests | Bar |
|---|---|
| 1 | 1.96 |
| 10 | 2.81 |
| 20 | 3.02 |

Each reply from the test interface carries the count after the call (`looks_so_far`), the bar at that count (`hurdle`) and whether each result clears it (`passes_hurdle`). A result passes when its t-statistic in the stated direction is above the bar.

## The ledger

The ledger is a set of tables in Postgres. Every call on a known dataset is one row: counted tests, repeats and refused requests. A refused request with a missing or unknown `case_id` leaves no row. A counted row holds the request, the result, the running count and the code version. The application's database role can insert these rows. It cannot update or delete them.

In the workspace, **Test ledger** under **Research tools** shows each counting group with its count, its bar and every call. See [Ledger tables](ledger.html) for the columns.

## The held-back check

Preparation splits a dataset by time into research months, a gap and held-back months. The test interface refuses any test that asks for months outside the research months.

When an investigation finishes with at least one finding, you can freeze the findings and test them once on the held-back months. The check is one-sided in each finding's frozen direction, with a Bonferroni correction at 5% across the frozen findings. Each finding passes, does not pass or is inconclusive.

Opening the held-back data closes the counting group. The test interface refuses further tests in it and the server refuses new investigations on the same returns. See [The held-back check](held-back-check.html) for the conditions and the record it leaves.

## Next

- [Run an investigation](investigation.html)
- [Counting rules](counting-rules.html)
- [The held-back check](held-back-check.html)

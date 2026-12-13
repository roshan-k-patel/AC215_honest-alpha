# Counting rules

This page gives the exact rules the test interface uses to count tests and set the bar. The rules are the same for `POST /tests` and for the MCP tool `run_test`, because both run the same code.

## What counts as one test

One test is counted for each entry in `variables` of a new, accepted request. A request with three variables counts three. A request can name 1 to 10 variables.

The count is written to the ledger before the result is returned. If the write fails, no result is returned and nothing is counted.

Each reply carries three numbers:

| Field | Meaning |
|---|---|
| `looks_this_call` | Tests counted by this call. Zero for a repeat. |
| `looks_so_far` | Tests counted in the counting group after this call. |
| `hurdle` | The bar at `looks_so_far`. |

`list_datasets`, `get_test_count` and `get_interface_settings` are never counted.

## Controls add nothing

Only the entries in `variables` are counted. The `controls` field and the names in `net_of` add nothing to the count.

The `controls` field is in the request schema, but the service does not apply controls to the sort. A request with a non-empty `controls` list is refused, including a list equal to the dataset's own control set. The reason is that the result would be the plain test again under a new hash, counted a second time.

## Repeats

The service computes a `spec_hash` for every accepted request. It is the SHA-256 of the request in a canonical form:

- `run_id` is left out.
- `variables` are sorted, so their order does not matter.
- Defaults are filled in: `n_groups` 10, `weighting` `equal`, `controls` empty, `start` and `end` at the first and last training month.
- `net_of` is sorted and included only when it names something.

A request whose `spec_hash` matches an earlier accepted request in the same counting group is a repeat. The stored result is returned. The repeat is logged with `repeat_of` set to the id of the earlier row, and it counts zero.

A repeat reports the current count and the current bar, and `passes_hurdle` is worked out again at that bar. A result that passed earlier can fail as a repeat after the count has grown.

The hash covers the whole request. `V1` tested alone and `V1` tested together with `V2` are two different requests, and `V1` is counted in both. A different `direction`, `n_groups`, month range or `net_of` list is also a new counted test.

## Refusals

A refused request returns `{"status": "rejected", "errors": [...], "counted": false}`. Over HTTP the status is 422. Over MCP it is a tool error with the same body. A refusal counts zero and has no result.

Refusals are written to the ledger with `status` `rejected`, the request and the reasons. There is one exception: a request with a missing or unknown `case_id` has no dataset to log against, so it leaves no row.

| Reason | When it is checked |
|---|---|
| The request does not match the schema. Examples: a missing or unknown field, a `run_id` that is not `r-` followed by hex digits, no variables or more than 10, a repeated variable, a name that is not `V` and a number, `n_groups` outside 2 to 20, more than five `net_of` names | Before the data is read |
| Unknown dataset (`unknown case <id>`) | Before the data is read |
| A variable outside the dataset's candidate list | Before the data is read |
| Months outside the training months, or `start` after `end` | Before the data is read |
| `"weighting": "value"` (the data has no size column) | Before the data is read |
| A non-empty `controls` list | Before the data is read |
| A `net_of` name outside the candidate list | Before the data is read |
| A variable tested net of itself | Before the data is read |
| The counting group is closed because its held-back data has been opened (`"code": "family_closed"`) | Before the test runs |
| The per-run cap would be exceeded | Before the test runs |
| `net_of`: a variable has too few distinct values | After the data is read |
| `net_of`: a named variable has no variation in at least one month | After the data is read |
| A variable has fewer than 2 months with a long-short spread, or the spread does not vary, so no t-statistic exists | After the sort |

A request with several variables is refused whole if any one of them fails a rule. There are no partial results.

## The per-run cap

One run can count 20 tests. The limit is the setting `TI_MAX_LOOKS_PER_RUN` and is reported as `max_looks_per_run`. A request is refused when the tests already counted for its `run_id`, plus the variables in the request, would exceed the limit. The message is `cap of 20 counted looks per run reached`.

Repeats are served even when the run is at the cap, because they count zero.

## Counting groups

The count belongs to a counting group, shown as `family_id`. The key depends on the kind of dataset.

**Research mode.** The dataset is an upload (`dataset_kind` is `user`, id `u-<hex>`). The key is the return panel and the team:

```text
<return_panel_id>|<team_id>
```

Every run by the same team on the same returns shares one count. A re-upload with the same returns joins the same group, even if predictor columns were added.

**Evaluation mode.** The dataset is a benchmark dataset (id `c-<hex>`). The key is the run and the dataset:

```text
<run_id>|<case_id>
```

Each run on each dataset starts from zero.

`return_panel_id` is a hash of the firm, month and next-month return of every row in the research and held-back months. Rows in the gap between them are left out. `team_id` comes from the service setting `TEAM_ID`.

Calls on one counting group are handled one at a time, so two concurrent calls get consecutive counts.

Once the held-back data of a counting group has been opened, the group is closed. Every later valid `run_test` request in it is refused with `"code": "family_closed"`. This needs the Postgres ledger. The in-memory log used without `DATABASE_URL` keeps no record of held-back checks.

## The bar

The bar is the two-sided Bonferroni critical value at 5%. With `k` counted tests in the group:

```text
bar = z(1 - 0.05 / (2k))
```

Here `z(p)` is the standard normal quantile at probability `p`. The value is rounded to four decimals. `k` is `looks_so_far` after the call, so a request with several variables is judged at the count that includes all of them.

| Counted tests | Bar |
|---|---|
| 1 | 1.96 |
| 5 | 2.5758 |
| 10 | 2.807 |
| 20 | 3.0233 |

Before any test is counted, `get_test_count` reports the bar at one test, 1.96. The 5% level is the setting `TI_ALPHA`.

## Passing the bar

Each result row has `t_stat`, `signed_t` and `passes_hurdle`.

- `t_stat` is the t-statistic of the mean monthly return of the top group minus the bottom group.
- `signed_t` is `t_stat` in the direction the request stated. For `"direction": "negative"` it is `t_stat` with the sign reversed.
- `passes_hurdle` is true when `signed_t` is greater than `hurdle`.

A large statistic in the opposite direction does not pass. A stored row keeps the value of `passes_hurdle` it had when it was written. Later tests raise the bar, so judge a result against the current bar.

## Tests net of other variables

The `net_of` field of the `test` object names other candidates to control for. Within each month, over the firms that have the tested variable and every named variable, each variable is turned into a normal score of its rank. The tested variable's score is regressed on the other scores and an intercept. The sort then runs on the residual. A firm with any of these values missing is left out of that month.

Limits:

- Up to five names, each a candidate of the same dataset, with no name repeated.
- A variable cannot be net of itself.
- An empty list is the plain test, with the same `spec_hash`.

A request with a non-empty `net_of` is a different test from the plain one. It has its own `spec_hash` and counts one test for each entry in `variables`.

Two refusals depend on the data. Both are logged and count zero.

- **Too few distinct values.** The tested variable or any named variable has fewer than the larger of `n_groups` and 20 distinct values in the median month.
- **A named variable with no variation.** It is constant in at least one month, so it explains nothing there.

**Fully explained.** When the named variables explain the tested variable almost completely (median monthly R squared above 0.999), nothing is left to sort on. The test is counted and the row has `t_stat` 0, `signed_t` 0, `mean_ls_return` 0 and `passes_hurdle` false, with `net_of_note` set to `fully explained by the net_of variables`.

Extra fields on a `net_of` result:

| Field | Where | Meaning |
|---|---|---|
| `net_of` | Top level | The names the statistics are net of, sorted. |
| `net_of_coverage` | Each result row | Share of the plain test's firm-months that also have every named variable. A low value means the sample changed as well as the question. |
| `net_of_r2` | Each result row | Median over months of the regression's R squared, between 0 and 1. |
| `net_of_note` | Each result row | Present only in the fully explained case. |

## Next

- [Agent guide](agent-guide.html)
- [MCP tools](mcp-tools.html)
- [Ledger tables](ledger.html)

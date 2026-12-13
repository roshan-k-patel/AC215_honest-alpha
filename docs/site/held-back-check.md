# The held-back check

The held-back check tests the findings of one finished investigation on the months that were kept out of the search. It can be used once for each counting group, and using it closes that group to further research.

## What it is and why it runs once

When you upload a dataset, the last 30% of its months are set aside ([Prepare your data](data.html)). No test in an investigation can use them. The held-back check takes the findings as they stand, freezes them, and tests each one on those months.

The check is useful only while the held-back months are unseen. If you could check, adjust the search and check again, those months would become part of the search, and the result would mean no more than a result from the search. So the server records the first request, allows no second one, and stops new research on that data.

Passing means the association also appeared in the held-back months. It does not establish a cause, and it does not promise future returns.

## Before you can request it

All of these must be true. If one is not, `POST` answers with status 409 and a `detail`. `GET` reports the first four as `unavailable` with a `reason`, and a closed counting group as `family_closed`. The others are checked when you send `POST`.

| Condition | Detail |
|---|---|
| The check is enabled | The API runs with `ENABLE_HOLDOUT=1`. The `make ms4-up` stack sets it. |
| The investigation came from the queue | It was started with `POST /runs` or the workspace |
| The investigation finished | Status `done`, with a valid report |
| It has at least one finding | An empty report cannot be checked |
| The dataset is an uploaded one | Its id starts with `u-` |
| Each finding uses a supported test | An equal-weighted long-short sort with 2 to 20 groups, with no controls and no net-of variables |
| The prepared data is unchanged | Its fingerprint matches the one the investigation recorded |
| No other investigation on the same data is active | None is queued, running or interrupted |
| The counting group has not been checked before | One check for each group |

## Request it

In the workspace, open the investigation. The panel on the right shows **Ready for an independent check**. Choose **Freeze findings and evaluate holdout** and confirm. No model is called.

By HTTP:

```bash
curl http://127.0.0.1:18770/runs/<run_id>/holdout
curl -X POST http://127.0.0.1:18770/runs/<run_id>/holdout
```

`GET` returns the status. `POST` runs the check and returns the receipt. On a server with `WRITE_ACCESS_TOKEN` set, `POST` needs `Authorization: Bearer <token>`.

| `state` | Meaning |
|---|---|
| `unavailable` | The check is disabled, or the investigation is not a finished queue run with findings. See `reason`. |
| `available` | The check can be requested |
| `reserved` | The check was opened and no result was recorded. The access is used. |
| `completed` | The check ran. See `per_candidate`. |
| `failed` | The check was opened and failed. No statistics are returned. The access is used. |
| `family_closed` | Another investigation in this counting group used the check. `run_id` names it. |

A second `POST` for the same investigation returns the saved receipt and computes nothing. A `POST` for another investigation in the same group answers with status 409.

## What happens, in order

1. The server writes a reservation with the frozen findings. From this moment the counting group is closed.
2. It checks that the prepared data still matches the recorded fingerprint and that the search months and held-back months do not overlap.
3. It runs the test for each finding.
4. It writes the result as a second record. With a database, the reservation is never changed.

If step 2 or 3 fails, the state is `failed`, no partial statistics are returned, and the check is not retried.

## The test and its threshold

For each finding the server sorts firms on the variable each month, using the finding's number of groups, and takes the top-minus-bottom return spread. It uses every held-back month. The t-statistic is the mean spread divided by its standard error.

The threshold is one-sided, in the direction the finding states, with a Bonferroni correction at 5% across the frozen findings. With one finding it is about 1.645. With two it is 1.96. A finding passes when its t-statistic, signed in its direction, is above the threshold.

A finding with fewer than 12 months of spreads, or with no defined t-statistic, is inconclusive: `passes_holdout` is `null`. Inconclusive is a separate result from failing. A panel of 36 to 38 months leaves 11 held-back months, so every finding on it is inconclusive. Upload at least 39 months if you plan to use the check.

## The receipt

| Field | Contents |
|---|---|
| `state` | `reserved`, `completed` or `failed` |
| `run_id` | The investigation whose findings were frozen |
| `family_id` | The counting group: the return panel id and the team id |
| `frozen_claim` | The findings exactly as they were tested |
| `claim_hash` | A hash of `frozen_claim` |
| `dataset_fingerprint` | The fingerprint of the prepared data |
| `manifest_hash` | A hash of the preparation record |
| `holdout_sha256` | A hash of the held-back data file |
| `research_code_commit`, `validation_code_commit` | The code revisions of the investigation and of the check |
| `policy` | `one-batch-per-family-v1` |
| `alpha` | `0.05` |
| `hurdle` | The threshold applied |
| `direction_policy` | The rule for the threshold, in words |
| `months` | First held-back month, last held-back month, number of months |
| `opened_at` | When the reservation was written |
| `per_candidate` | One entry for each finding: `variable`, `direction`, `holdout_t`, `n_months`, `passes_holdout`, `reason` |
| `interpretation` | A sentence on what a pass does and does not show |
| `error` | Present when the state is `failed` |
| `research_looks_at_open` | The counting group's count of tests when the check was opened (database only) |
| `counter_run_id`, `reservation_id`, `accounting` | The ledger's own references (database only) |

With a database, the reservation is a row in `holdout_looks` and the result is a row in `holdout_results`. The application's database role can insert and read these rows and cannot change or delete them. See [Ledger tables](ledger.html).

The workspace shows the result per finding under **Inspect reserved-data results and frozen receipt**. The export of the investigation includes the receipt as `holdout_validation`.

## What it closes

On a server with a database, after the reservation is written, for that counting group:

- **Further tests are refused.** The test interface answers `POST /tests` with status 422, `"code": "family_closed"` and `"counted": false`. The MCP tool `run_test` goes through the same code. The refusal is logged and adds nothing to the count.
- **Repeats are refused too.** The closed-group check comes before the lookup of stored results, so a test that ran before is no longer served.
- **New investigations are refused.** `POST /runs` answers with status 409 and `Reserved data has been opened; new research in this family is closed.`
- **Re-uploads are covered.** The counting group is the return panel and the team, so uploading the same returns again reaches the same closed group.

Everything already recorded stays readable: the investigations, the ledger and the receipt. Other counting groups are unaffected. Deleting files, restarting the server or turning `ENABLE_HOLDOUT` off does not reopen a group that the database records as closed.

## The `holdout_cap` value

The test interface has a setting `TI_HOLDOUT_CAP` with a default of 3. It is reported as `holdout_cap` in the test interface's `GET /health`, in `GET /families/{family_id}` beside `holdout_looks_used`, and in the MCP tools `get_interface_settings` and `get_test_count`.

These are answers of the test interface, which listens on port 8001. Only the development stack (`make up`) publishes that port on the host. A deployed stack does not expose the test interface outside the cluster.

No code compares anything with this value. The test interface refuses a test as soon as `holdout_looks_used` is 1 or more. The API writes at most one reservation for a counting group. So the limit in force is one check for each group, whatever `holdout_cap` says. Read `holdout_looks_used`: 0 means open, and 1 or more means closed.

## Next

- [Read the results](results.html)
- [Counting rules](counting-rules.html)
- [Ledger tables](ledger.html)

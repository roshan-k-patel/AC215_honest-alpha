# MCP tools

The test interface is an MCP server named `honest-alpha-test-service` with four tools. This page lists the inputs, outputs and errors of each one. To connect a client, see the [Agent guide](agent-guide.html).

## Summary

| Tool | Purpose | Counted |
|---|---|---|
| `run_test` | Run one test request | Yes, one test per variable |
| `list_datasets` | List the datasets the service can test on | No |
| `get_test_count` | Read the count and the bar for one dataset | No |
| `get_interface_settings` | Read the service version and counting policy | No |

Every tool returns one JSON object. It is sent twice: as the tool result's structured content, and as JSON text in a single text content item. A failed call sets the tool result's error flag and carries a JSON body that describes the failure.

The field names are the service's own. `case_id` is a dataset's id, `looks_so_far` is the number of counted tests, `hurdle` is the bar and `family_id` is the counting group.

## run_test

Runs one test of whether a variable predicts next month's return. The service validates the request, counts it, computes the statistic, writes a row to the ledger and then returns the result. This is the same call as `POST /tests`.

**Counted:** yes. One test for each entry in `variables`. A repeat of an earlier request and a refused request count zero. See [Counting rules](counting-rules.html).

### Input

The input schema is `schemas/spec.schema.json`. Unknown fields are refused.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `run_id` | string | Yes | The run making the call. `r-` followed by lowercase hex digits. Left out of `spec_hash`. |
| `case_id` | string | Yes | The dataset's id from `list_datasets`. |
| `variables` | array of strings | Yes | The candidates to test, 1 to 10 names with no repeats. Each name is `V` and a number. Each entry is one counted test. |
| `direction` | `positive` or `negative` | Yes | The sign of the effect, stated before the test. `signed_t` is reported in this direction. |
| `test` | object | Yes | How the test is run. Fields below. |

Fields of `test`:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `kind` | string | Yes | Must be `decile_long_short`. |
| `n_groups` | integer | No | Number of groups in the sort, 2 to 20. Default 10. |
| `weighting` | `equal` or `value` | No | Default `equal`. `value` is refused, because the data has no size column. |
| `start` | integer | No | First month as `YYYYMM`. Default: the first training month. |
| `end` | integer | No | Last month as `YYYYMM`. Default: the last training month. |
| `controls` | array of strings | No | Default empty. A non-empty list is refused. |
| `net_of` | array of strings | No | Up to five other candidates of the same dataset to control for. Default empty. See [tests net of other variables](counting-rules.html#tests-net-of-other-variables). |

### Output

The output matches `schemas/result.schema.json`.

| Field | Type | Meaning |
|---|---|---|
| `test_index` | integer | This run's call number. Logged refusals and repeats are included. |
| `spec_hash` | string | `sha256:` and 64 hex digits. The hash of the request in canonical form, without `run_id`. |
| `family_id` | string | The counting group. |
| `dataset_fingerprint` | string | `fp1:` and 64 hex digits. A content hash of the dataset. |
| `results` | array | One row for each variable. Fields below. |
| `looks_this_call` | integer | Tests counted by this call. Zero for a repeat. |
| `looks_so_far` | integer | Tests counted in the counting group after this call. |
| `hurdle` | number | The bar at `looks_so_far`. |
| `repeat_of` | string or null | The id of the earlier ledger row when this call was served from storage. Otherwise null. |
| `net_of` | array of strings | Present only when the request named `net_of` variables. |

Fields of each row in `results`:

| Field | Type | Meaning |
|---|---|---|
| `variable` | string | The variable tested. |
| `t_stat` | number | t-statistic of the mean monthly return of the top group minus the bottom group. |
| `signed_t` | number | `t_stat` in the stated direction. |
| `mean_ls_return` | number | Mean monthly long-short return. |
| `n_months` | integer | Months with a long-short spread. |
| `passes_hurdle` | boolean | True when `signed_t` is greater than `hurdle`. |
| `net_of_coverage` | number | `net_of` requests only. Share of the plain test's firm-months that also have every `net_of` variable. |
| `net_of_r2` | number | `net_of` requests only. Median monthly R squared of the regression. |
| `net_of_note` | string | Present only when the `net_of` variables explain the variable almost completely. `t_stat` is then 0. |

### Errors

Both kinds of failure set the tool result's error flag.

| Body | Meaning |
|---|---|
| `{"status": "rejected", "errors": [...], "counted": false}` | The request was refused. `errors` lists the reasons. Nothing was counted. The refusal is logged if the dataset exists. |
| The same, with `"code": "family_closed"` | The counting group is closed because its held-back data has been opened. |
| `{"status": "error", "errors": ["<type>: <message>"], "counted": false}` | The service failed, for example because the ledger write failed. No result is returned. |

The full list of refusal reasons is in [Counting rules](counting-rules.html#refusals).

## list_datasets

Lists the datasets this service can test on. It returns no data rows, no file path and no answer.

**Counted:** no.

### Input

None. The tool takes an empty object.

### Output

| Field | Type | Meaning |
|---|---|---|
| `datasets` | array | One entry for each dataset. Fields below. |

Fields of each entry:

| Field | Type | Meaning |
|---|---|---|
| `case_id` | string | The dataset's id. Pass it to `run_test` and `get_test_count`. |
| `candidates` | array of strings | The variables that may be tested. |
| `controls` | array of strings | The dataset's control variables. They cannot be tested. |
| `train_months` | object | `start` and `end` as `YYYYMM`, and `n`, the number of months. A test may use only these months. |
| `dataset_kind` | string | `user` for an uploaded dataset, `eval` for a benchmark dataset. |

### Errors

None of its own.

## get_test_count

Returns the count and the bar for one dataset's counting group, without running a test.

**Counted:** no.

### Input

| Field | Type | Required | Meaning |
|---|---|---|---|
| `run_id` | string | Yes | The run asking. It selects the counting group for a benchmark dataset. For an uploaded dataset it has no effect on the group. |
| `case_id` | string | Yes | The dataset's id. |

### Output

| Field | Type | Meaning |
|---|---|---|
| `family_id` | string | The counting group. |
| `looks_so_far` | integer | Tests counted so far in the group. |
| `hurdle` | number | The bar at that count. With no tests counted it is the bar at one test. |
| `holdout_looks_used` | integer | Checks on the held-back data recorded for the group. |
| `holdout_cap` | integer | A reported setting, default 3. No code enforces it. One held-back check is allowed for each counting group, and it closes the group. |
| `generated` | number | When the reply was built, as Unix time in seconds. |

### Errors

| Body | Meaning |
|---|---|
| `{"status": "rejected", "errors": ["unknown case <id>"]}` | No dataset has that id. |

## get_interface_settings

Returns the settings behind every count and bar the service reports. It returns no data and no credentials.

**Counted:** no.

### Input

None. The tool takes an empty object.

### Output

| Field | Type | Meaning |
|---|---|---|
| `version` | string | The interface version, for example `0.2.1`. |
| `team_id` | string | The team id used in the counting group of uploaded datasets. |
| `alpha` | number | The error rate the bar protects. Default 0.05. |
| `two_sided` | boolean | Whether the bar is two-sided. It is `true`. |
| `max_looks_per_run` | integer | Counted tests allowed for one run. Default 20. |
| `holdout_cap` | integer | A reported setting, default 3. No code enforces it. One held-back check is allowed for each counting group, and it closes the group. |

### Errors

None of its own.

## How pinning changes the inputs

An operator can fix the run and the dataset with `TI_MCP_RUN_ID` and `TI_MCP_CASE_ID`. A pinned field is removed from the input schemas, and the server overwrites any value the caller sends for it.

| Pinned | `run_test` required fields | `get_test_count` required fields | `list_datasets` |
|---|---|---|---|
| Nothing | `run_id`, `case_id`, `variables`, `direction`, `test` | `run_id`, `case_id` | All datasets |
| `run_id` | `case_id`, `variables`, `direction`, `test` | `case_id` | All datasets |
| `run_id` and `case_id` | `variables`, `direction`, `test` | None | The pinned dataset alone |

## Errors below the tool level

These apply to the HTTP transport at `/mcp`. They are HTTP responses and never reach a tool.

| Status | Cause |
|---|---|
| 401 | A token is required and the request has no `Authorization: Bearer <token>` header, or the token is wrong. |
| 404 | `/mcp` is not served, because neither `TI_MCP_TOKEN` nor `TI_MCP_OPEN=1` is set. |
| 421 | The `Host` header is not on the allowed list. |
| 403 | The `Origin` header is present and is not a local address. |

A call to a tool name the server does not have returns a tool error with `{"status": "rejected", "errors": ["unknown tool <name>"]}`.

## Next

- [Agent guide](agent-guide.html)
- [Counting rules](counting-rules.html)
- [JSON schemas](schemas.html)

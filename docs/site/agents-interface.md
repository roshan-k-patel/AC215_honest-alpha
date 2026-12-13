# Interface for agents

This page is the whole agent interface of Honest Alpha on one screen. It is written for an AI agent to read before it calls a tool.

## What the service is

The test interface is the only way to compute a statistic on returns. You send a test request. The service counts it, writes it to a ledger and then returns the result. The t-statistic a result must exceed is called the bar (`hurdle`). The bar rises with the number of counted tests (`looks_so_far`) in the dataset's counting group (`family_id`). For an uploaded dataset, every run on the same returns shares one counting group. For a benchmark dataset, each `run_id` has its own.

The one test available is `decile_long_short`. Each month, firms are sorted into groups on the variable. The statistic is the t of the mean return of the top group minus the bottom group.

## Where the endpoint is

The service speaks MCP over HTTP at `POST http://<host>:8001/mcp`. Each request stands alone and gets a JSON reply. There is no public MCP endpoint.

| Install | Where `/mcp` is reachable |
|---|---|
| Development stack (`make up`) | `http://127.0.0.1:8001/mcp` on the same machine. `TI_PORT` changes the port. |
| Local stack (`make ms4-up`) | `http://test-interface:8001/mcp`, inside the compose network only |
| Deployed stack (Kubernetes) | Inside the cluster only |

`/mcp` is off unless the operator turns it on. With `TI_MCP_TOKEN` set, send `Authorization: Bearer <token>` on every request. With `TI_MCP_OPEN=1` no token is needed. An agent that starts its own tools can run the stdio command `test-interface-mcp`.

## The four tools

| Tool | What it does | Counted |
|---|---|---|
| `get_interface_settings` | Returns `version`, `team_id`, `alpha`, `two_sided`, `max_looks_per_run` and `holdout_cap`. | No |
| `list_datasets` | Lists each dataset: `case_id`, `candidates`, `controls`, `train_months` and `dataset_kind`. Returns no data. | No |
| `get_test_count` | Takes `run_id` and `case_id`. Returns `family_id`, `looks_so_far`, `hurdle`, `holdout_looks_used`, `holdout_cap` and a `generated` timestamp. | No |
| `run_test` | Runs one test request and returns the statistics. | Yes: one test per entry in `variables` |

## Input of `run_test`

| Field | Type | Required | Meaning |
|---|---|---|---|
| `run_id` | string matching `^r-[0-9a-f]+$` | Yes | The run making the call. |
| `case_id` | string | Yes | The dataset's id from `list_datasets`. |
| `variables` | array of 1 to 10 unique names matching `^V[0-9]+$` | Yes | Candidates to test. Each entry is one counted test. |
| `direction` | `"positive"` or `"negative"` | Yes | The sign you state before the test. |
| `test.kind` | `"decile_long_short"` | Yes | The test. |
| `test.n_groups` | integer, 2 to 20 | No, default 10 | Number of groups in the sort. |
| `test.weighting` | `"equal"` or `"value"` | No, default `"equal"` | `"value"` is refused. |
| `test.start`, `test.end` | integer `YYYYMM` | No | First and last month. Default: the first and last month in `train_months`. |
| `test.controls` | array of strings | No, default `[]` | Must be empty. |
| `test.net_of` | array of up to 5 unique variable names | No, default `[]` | Other candidates to control for. A non-empty list is a different test and counts again. |

No other field is accepted. If the operator pins `run_id` or `case_id`, that field is absent from the tool's input schema and the server fills it in.

```json
{
  "run_id": "r-5a0ce",
  "case_id": "u-1a2b3c",
  "variables": ["V1"],
  "direction": "positive",
  "test": {"kind": "decile_long_short", "n_groups": 10}
}
```

## What comes back

| Field | Meaning |
|---|---|
| `results[]` | One entry per variable: `variable`, `t_stat`, `signed_t`, `mean_ls_return`, `n_months`, `passes_hurdle`. A `net_of` request adds `net_of_coverage`, `net_of_r2` and sometimes `net_of_note`. |
| `looks_this_call` | Tests counted by this call. 0 for a repeat. |
| `looks_so_far` | The counting group's count after this call. |
| `hurdle` | The bar at that count. |
| `repeat_of` | The id of the earlier ledger row when the result came from storage. Otherwise `null`. |
| `test_index` | This run's call number, with logged refusals and repeats included. |
| `spec_hash`, `family_id`, `dataset_fingerprint` | The request hash, the counting group and the dataset identity. |

`signed_t` is `t_stat` in the direction you stated. `passes_hurdle` is true when `signed_t` is above `hurdle`. A result with the opposite sign has a negative `signed_t` and does not pass.

## What is refused

A refused request returns `"status": "rejected"`, a list of `errors` and `"counted": false`. The tool result is flagged as an error. It counts zero. The service refuses:

- a request that does not match the input schema, or an unknown `case_id`
- a variable that is not in the dataset's `candidates`
- months outside `train_months`
- `"weighting": "value"`, or a non-empty `controls`
- a `net_of` list that names the tested variable or a non-candidate, or that the data cannot support
- a variable with fewer than two months of long-short returns, or with no variation in them
- a request that would take the run past the per-run cap
- any request after the dataset's held-back data has been opened (`"code": "family_closed"`)

## Repeats

An identical request is served from storage and counts zero. Two requests are identical when they have the same `spec_hash` in the same counting group. The hash covers the whole request after defaults are filled in and `variables` are sorted. It leaves out `run_id`. A repeat returns `looks_this_call` of 0, sets `repeat_of`, and recomputes `hurdle` and `passes_hurdle` at the current count.

The match is on the whole request. Testing `V1` alone after testing `V1` and `V2` together is a new test.

## The per-run cap

A `run_id` may add at most `max_looks_per_run` counted tests. The default is 20. A request that would pass the cap is refused whole. `get_test_count` reports the counting group's count. To know your run's own total, add up `looks_this_call` from your replies.

## Check before you spend a test

1. Call `get_interface_settings` and read `max_looks_per_run` and `alpha`.
2. Call `get_test_count` and read `looks_so_far` and `hurdle`.
3. Work out the bar your result will face. A request with n variables is judged at `looks_so_far` plus n.

The bar is the standard normal quantile at 1 minus `alpha` divided by twice the count. At 5% it is 1.96 at 1 test, 2.81 at 10 and 3.02 at 20. With no tests counted yet, `get_test_count` reports the bar for a count of 1.

## Next

- [Agent guide](agent-guide.html)
- [MCP tools](mcp-tools.html)
- [Counting rules](counting-rules.html)

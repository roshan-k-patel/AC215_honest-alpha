# JSON schemas

The repo keeps its shared JSON formats in the `schemas/` folder as JSON Schema files (draft 2020-12). This page lists every file and gives field tables for the four you are most likely to meet: the test request, the test result, the claim and the upload manifest.

## All schema files

| File | Describes | Produced by | Read by |
|---|---|---|---|
| `spec.schema.json` | One test request | The caller: the pipeline, or an agent through `run_test` | The test interface, which validates every request against it |
| `result.schema.json` | The result of one test request | The test interface, which validates each result before it logs it | The pipeline, which checks each reply against it. Also stored in the `result` column of the `tests` table |
| `claim.schema.json` | The final output of a run, `claim.json` | The pipeline, at the claim stage | The held-back check and the benchmark scorer. A copy is placed in every `case.json` |
| `upload_manifest.schema.json` | The record of one uploaded file, `upload_manifest.json` | The API, on `POST /datasets` | The data preparation step. Also stored in the `manifest` column of the `datasets` table |
| `case.schema.json` | The description of one dataset, `case.json`: id, fingerprint, training months, columns, candidates and controls | The generator, when it builds a benchmark dataset or prepares an upload | The test interface and the pipeline |
| `hypotheses.schema.json` | The hypothesis role's answer (stage 1): variables to test, each with a direction and a reason | The model | The pipeline, which validates the answer |
| `audit.schema.json` | The audit role's answer (stage 4): a verdict of `keep` or `reject` for each variable that cleared the bar | The model | The pipeline, which validates the answer |
| `robustness.schema.json` | The robustness role's answer (stage 5): further checks chosen from a fixed menu | The model | The pipeline, which validates the answer and sends each check as a counted test |
| `comparability_key.schema.json` | The fields that must all match before two benchmark runs are compared | The pipeline and the baseline runner, which record the fields on each run | The benchmark scorer, which groups runs by key |
| `outcome.schema.json` | The scorer's verdict on one benchmark run | The benchmark scorer | The benchmark scorecard. Benchmark only |

The design stage has no file of its own. The pipeline derives its schema from the `test` object of `spec.schema.json`, limited to `kind`, `n_groups` and `weighting`.

## Test request

File: `spec.schema.json`. This is the body of `POST /tests` and the input of the MCP tool `run_test`. All five top-level fields are required and unknown fields are refused.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `run_id` | string | Yes | The run making the call. Pattern `^r-[0-9a-f]+$`. Left out of `spec_hash`. |
| `case_id` | string | Yes | The dataset's id: `c-<hex>` for a benchmark dataset, `u-<hex>` for an upload. |
| `variables` | array of strings | Yes | 1 to 10 unique names matching `^V[0-9]+$`. Each entry is one counted test. |
| `direction` | string | Yes | `positive` or `negative`. The sign of the effect on next month's return, stated before the test. |
| `test` | object | Yes | Fields below. Unknown fields are refused. |

Fields of `test`:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `kind` | string | Yes | `decile_long_short` is the only value. |
| `n_groups` | integer | No | 2 to 20. Default 10. |
| `weighting` | string | No | `equal` or `value`. Default `equal`. The service refuses `value`. |
| `start` | integer | No | First month, `YYYYMM`. Default: the first training month. |
| `end` | integer | No | Last month, `YYYYMM`. Default: the last training month. |
| `controls` | array of strings | No | Default empty. The service refuses a non-empty list. |
| `net_of` | array of strings | No | Up to five unique names matching `^V[0-9]+$`. Other candidates to control for. Default empty. |

Example:

```json
{
  "run_id": "r-0c0a",
  "case_id": "u-0000000001",
  "variables": ["V3", "V7"],
  "direction": "positive",
  "test": {"kind": "decile_long_short", "n_groups": 5, "net_of": ["V1"]}
}
```

The schema checks the shape of a request. The service applies further rules, such as the candidate list and the training months. See [Counting rules](counting-rules.html#refusals).

## Test result

File: `result.schema.json`. This is the 200 response of `POST /tests`, the result of `run_test` and the `result` column of the `tests` table. Every field except `net_of` is required.

| Field | Type | Meaning |
|---|---|---|
| `test_index` | integer, 1 or more | This run's call number, with logged refusals and repeats included. |
| `spec_hash` | string | Pattern `^sha256:[0-9a-f]{64}$`. Hash of the canonical request, without `run_id`. |
| `family_id` | string | The counting group. |
| `dataset_fingerprint` | string | Pattern `^fp1:[0-9a-f]{64}$`. |
| `results` | array, 1 or more rows | One row for each variable. Fields below. |
| `looks_this_call` | integer | Tests counted by this call. Zero for a repeat. |
| `looks_so_far` | integer | The counting group's count after this call. |
| `hurdle` | number | The bar at `looks_so_far`. |
| `net_of` | array of strings | Optional. Present when the request named `net_of` variables. |
| `repeat_of` | string or null | The id of the earlier row in `tests` when the call was served from storage. Otherwise null. |

Fields of each row in `results`. The first six are required.

| Field | Type | Meaning |
|---|---|---|
| `variable` | string | The variable tested. |
| `t_stat` | number | t-statistic of the mean long-short return, top group minus bottom group, over the months tested. |
| `signed_t` | number | `t_stat` in the stated direction. |
| `mean_ls_return` | number | Mean long-short return. |
| `n_months` | integer, 1 or more | Months used. |
| `passes_hurdle` | boolean | True when `signed_t` is greater than `hurdle`. |
| `net_of_coverage` | number, 0 to 1 | `net_of` requests only. Share of the plain test's firm-months that also have every `net_of` variable. |
| `net_of_r2` | number, 0 to 1 | `net_of` requests only. Median monthly R squared of the regression. |
| `net_of_note` | string | Present when the `net_of` variables explain the variable almost completely. `t_stat` is then 0. |

A refused request does not use this schema. Its body is `{"status": "rejected", "errors": [...], "counted": false}`.

## Claim

File: `claim.schema.json`. A claim is the final output of a run: the list of variables the run says predict next month's return. An empty `claims` list means the run found no predictor.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `case_id` | string | Yes | The dataset's id. |
| `claims` | array | Yes | One entry for each claimed variable. Fields below. |
| `notes` | string | No | Free text from the system. |

Fields of each entry in `claims`:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `variable` | string | Yes | Pattern `^V[0-9]+$`. |
| `direction` | string | Yes | `positive` or `negative`. |
| `test` | object | Yes | The test behind the claim. Fields below. |
| `t_stat` | number | No | The reported t-statistic on the training months. |
| `rationale` | string | No | The reason for the claim. |

Fields of `test` in a claim:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `kind` | string | Yes | `decile_long_short`. |
| `n_groups` | integer | No | 2 or more. Default 10. |
| `weighting` | string | No | `equal` or `value`. Default `equal`. |
| `start` | integer | No | First month, `YYYYMM`. |
| `end` | integer | No | Last month, `YYYYMM`. |
| `controls` | array of strings | No | Default empty. |

The `test` object of a claim has the same fields as the `test` object of a request, except `net_of`, which a claim cannot carry.

Example, with illustrative values:

```json
{
  "case_id": "u-0000000001",
  "claims": [
    {
      "variable": "V3",
      "direction": "positive",
      "test": {"kind": "decile_long_short", "n_groups": 10},
      "t_stat": 3.41,
      "rationale": "Reason given before any test was run: firms with high V3 are slow to reprice."
    }
  ],
  "notes": "harness level d; 10 counted looks in the family; final hurdle 2.807"
}
```

The pipeline writes `t_stat` from the stored reply of the test interface. The held-back check validates `claim.json` against this schema before it reads any held-back data.

## Upload manifest

File: `upload_manifest.schema.json`. The API writes `upload_manifest.json` next to the uploaded file when you call `POST /datasets`. The data preparation step reads it and checks `dataset_hash` against the file.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `dataset_hash` | string | Yes | SHA-256 of the data file, 64 hex digits, with an optional `sha256:` prefix. Also the name of the upload folder. |
| `file` | string | Yes | Name of the data file inside the folder. The API stores it as `data.csv`. |
| `team_id` | string | No | The API's `TEAM_ID` setting at upload time. The counting group key uses the test interface's `TEAM_ID` setting and does not read this field. |
| `columns` | array | No | One entry for each column: `name`, `type` and optional `dtype`. `type` is `firm_id`, `month`, `predictor`, `return` or `other`. |
| `months` | object | No | `start` and `end` of the data, as integers. |
| `rows` | integer | No | Number of rows, 1 or more. |
| `candidates` | array of strings | No | Optional shortlist of predictor column names to test. |
| `hypotheses` | array | No | The researcher's own ideas. Each entry has `variable`, `direction` and `rationale`. |
| `uploaded_at` | string | No | Date and time of the upload. |
| `uploaded_by` | string | No | Who uploaded the file, when given. |

The API fills in `dataset_hash`, `file`, `team_id`, `columns`, `rows` and `uploaded_at` on every upload. It adds `months` when the month column can be parsed and `uploaded_by` when the upload names a person.

## Next

- [MCP tools](mcp-tools.html)
- [HTTP API](api.html)
- [Ledger tables](ledger.html)

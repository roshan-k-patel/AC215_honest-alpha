# Prepare your data

This page covers what you upload, how the columns are found, the checks an upload must pass, and how the server splits it into search data and held-back data. Nothing is tested when you upload.

## What to upload

Upload one table with one row per firm and month. You can send it as a single CSV, or as a zip, from which up to three files are read.

| File in the zip | Required | Contents |
|---|---|---|
| `panel.csv` | Yes | The data: firm id, month, predictors, next-month return |
| `dictionary.csv` | No | What each variable means, and whether it is a candidate or a control |
| `hypotheses.yaml`, `hypotheses.yml` or `hypotheses.json` | No | Your own ideas, written before any test |

The names in the zip are fixed and matched without regard to case. The files can sit at the top of the zip or inside one folder. Other files, such as a README or macOS metadata, are ignored. A dictionary or hypotheses file sent beside the zip replaces the one inside it.

In the workspace, choose **New investigation** (`/workspace.html#new`), pick the data file, optionally attach a dictionary and hypotheses, then choose **Prepare dataset**. The file chooser on that form lists CSV files. To send a zip, use the upload form in [the console](console.html) or `POST /datasets`.

If the server has a sample, the form shows **Use synthetic data**. The same files are served at `/sample/panel.csv`, `/sample/dictionary.csv` and `/sample/hypotheses.yaml`.

## The data file

Three columns have a role. Each is found in this order: the name you give on the form, then the default name, then a common name (case ignored).

| Role | Form field | Default | Common names also detected |
|---|---|---|---|
| Firm id | `firm_col` | `permno` | `firm`, `firm_id`, `firmid`, `id`, `ticker`, `gvkey`, `cusip`, `security_id`, `stock` |
| Month | `month_col` | `month` | `date`, `yyyymm`, `period` |
| Next-month return | `return_col` | `ret_next` | `ret_fwd`, `next_return`, `return_next`, `fwd_ret` |

If no firm id column is found by name and exactly one remaining column is non-numeric, that column is used as the firm id.

- **Month** can be `201201`, `2012-01` or a date. Months must be consecutive.
- **Return** is the return of the following month as a decimal. `0.05` means 5%.
- **Firm ids** that are text are mapped to integers in sorted order. The map is saved as `firm_map.csv` with the prepared data.
- **Every other column is a predictor.** It must be numeric, and its name may use letters, digits, `_` and `.` and must start with a letter or `_`. Missing values are allowed.

The first lines of the sample `panel.csv`:

```text
firm,month,accruals,asset_growth,earnings_yield,short_interest,analyst_dispersion,log_size,ret_next
F0001,2012-01,0.094535,-0.381464,,-1.695863,,1.415346,0.067162
F0002,2012-01,0.892642,-0.820924,,-1.711143,0.052247,0.47211,-0.054302
```

## The dictionary

A CSV with the columns `variable` and `definition`, and optionally `role`. The role is `candidate` (the default) or `control`. Candidates are the variables the search may test. Controls are listed in the brief the model reads and are never tested as predictors. A predictor with no dictionary line is a candidate.

```text
variable,definition,role
accruals,"Operating accruals (change in non-cash working capital minus depreciation) scaled by average total assets.",candidate
log_size,"Log of market capitalization.",control
```

Candidates are relabelled `V1`, `V2`, ... in column order. The dataset page shows each label beside your name for it.

## Hypotheses

A YAML or JSON list. Each item needs `variable` (a candidate, by your column name) and `direction` (`positive` or `negative`). `rationale` is optional. The list can also sit under a top-level `hypotheses` key. The model is told to treat these as ideas to test.

```text
- variable: analyst_dispersion
  direction: positive
  rationale: Investors demand compensation for disagreement risk.
```

## Limits

| Limit | Value |
|---|---|
| Months with returns | At least 36, with no gap |
| Firms in every month | At least 50 |
| Absolute return | At most 5 (500%) |
| Candidates | At least 1, at most 50 |
| Files in a zip | At most 50 |
| Unpacked size of the files read from a zip | At most 256 MB |

These come from `specs/prepare_v1.yaml` and `src/api/api/uploads.py`.

## Errors

A rejected upload returns status 422 with every problem found in `problems`. Nothing is stored.

| Message starts with | Cause |
|---|---|
| `data file is empty` | The file has no content |
| `data file is not a readable CSV` | The file cannot be parsed as CSV |
| `data file has a header and no rows` | No data rows |
| `missing required columns` | A firm id, month or return column was not found |
| `no predictor columns besides` | Only the three role columns are present |
| `predictors must be numeric` | A predictor column holds text |
| `'<column>' must be numeric` | The return column holds text |
| `column names must be identifiers` | A predictor name has other characters |
| `firm id column ... has N missing values` | Blank firm ids |
| `N rows have an unparseable month` | A month is in no accepted format |
| `N duplicate (firm, month) rows` | A firm appears twice in one month |
| `ret_next has N values with` | A return is above 5 in absolute value, which usually means percent units |
| `infinite values in` | A predictor or the return holds an infinite value |
| `N months with returns; need at least` | Fewer than 36 months |
| `months are not consecutive` | A month is missing in the sequence |
| `N months have fewer than` | A month has fewer than 50 firms |
| `predictor X is entirely missing` | A predictor has no values |
| `no candidate predictors` | Every predictor is marked as a control |
| `N candidates; at most` | More than 50 candidates |
| `data dictionary ...: needs columns` | The dictionary lacks `variable` or `definition` |
| `data dictionary: role must be` | A role other than `candidate` or `control` |
| `data dictionary: duplicate variables` | A variable is listed twice |
| `data dictionary names variables not in the data` | A dictionary line matches no numeric predictor |
| `hypotheses file is not valid YAML or JSON` | The file cannot be parsed |
| `hypotheses file: expected a list` | The content is not a list |
| `hypothesis N: needs` | An item lacks `variable` or `direction` |
| `hypothesis N: direction must be` | A direction other than `positive` or `negative` |
| `hypothesis about ...: not a candidate variable` | The variable is a control or is not in the data |
| `The zip ...` | The zip cannot be read, is password-protected, holds too many files, holds two files for one role, has no `panel.csv`, or is too large |

Uploading the same CSV again returns status 200 with `existing: true`. Uploading it with a different dictionary, different hypotheses or different column names returns status 409, and the saved preparation is left unchanged.

## Warnings

Warnings do not stop the upload. They are saved in `prepare_manifest.json` under `warnings` and shown on the dataset page.

| Warning | Trigger |
|---|---|
| `N rows with missing ret_next are dropped` | Rows without a return |
| `no definition for [...]` | A predictor has no dictionary line |
| `predictor X: only N% non-missing` | Fewer than half of a predictor's values are present |

## How the upload is split

The months are sorted. The last 30% of them, rounded to a whole month, become the held-back data. The one month before them is a gap month and is dropped from both parts, because each row carries the following month's return. The remaining months are the search data.

A panel of 96 consecutive months gives 66 search months, 1 gap month and 29 held-back months. The dataset page (`#dataset/<hash>`) shows the three lengths before you start anything.

The search data, the brief and the dataset description are written to one folder. The held-back data is written to a separate folder. The pipeline never opens either data file. It reaches the search data only through the test interface, which refuses any test outside the search months ([Counting rules](counting-rules.html)). The held-back data is used only by [the held-back check](held-back-check.html).

The dataset id is `u-` followed by ten characters of the data's fingerprint, so the same data always gets the same id. The count of tests belongs to the returns and the team. A re-upload of the same returns shares the count.

## Upload by HTTP

```bash
curl -X POST http://127.0.0.1:18770/datasets \
  -F data=@panel.csv \
  -F dictionary=@dictionary.csv \
  -F hypotheses=@hypotheses.yaml
```

Optional form fields are `firm_col`, `month_col`, `return_col` and `uploaded_by`. A new dataset returns status 201 with `dataset_hash`, `dataset_id`, `family_id`, `upload_manifest` and `prepare_manifest`. On a server with `WRITE_ACCESS_TOKEN` set, add `-H "Authorization: Bearer <token>"`. The upload record follows `upload_manifest.schema.json`, described in [JSON schemas](schemas.html).

## Next

- [Run an investigation](investigation.html)
- [Counting rules](counting-rules.html)
- [HTTP API](api.html)

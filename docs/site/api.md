# HTTP API

This page lists every route of the Honest Alpha API and of the test interface, with parameters and status codes. The examples use the local stack that `make ms4-up` starts at `http://127.0.0.1:18770`.

## Conventions

- Responses are JSON unless a route says otherwise.
- Reads are public. When the server sets `WRITE_ACCESS_TOKEN`, every request that is not `GET`, `HEAD` or `OPTIONS` must send `Authorization: Bearer <token>`. Without it the server answers `401` with `{"detail": "Operator access is required to change this workspace."}`. The tables mark these routes with "Token: yes".
- `GET /capabilities` tells a client whether the token is required (`write_access_required`) and whether investigations can be started (`can_start_run`).
- A request body or query value that fails validation gets FastAPI's standard `422` response.
- The API serves a generated reference with a form for each route at `/api-reference`, and the OpenAPI document at `/openapi.json`.

For a hosted install, replace the base address with `https://<your-host>`.

## Health

| Method | Path | Token | What it does | Status |
|---|---|---|---|---|
| GET | `/health` | no | Service facts: `ok`, `version`, `registry`, `db`, `data_dir`, `team_id`, `git_commit`, `model`, `reasoning_effort` | 200 |
| GET | `/ready` | no | `{"ready": true}` when the database answers | 200, 503 |
| GET | `/live` | no | `{"alive": true}` | 200 |
| POST | `/access` | yes | Checks the token and changes nothing. Answers `{"ok": true}`. A page can use it to confirm a token before it shows a form | 200, 401 |
| GET | `/capabilities` | no | What this server allows: `write_access_required`, `can_start_run`, `analysis_mode`, `demo_mode`, `model`, `sample_available`, `start_message` | 200 |

## Datasets

| Method | Path | Token | What it does | Status |
|---|---|---|---|---|
| POST | `/datasets` | yes | Upload, check and prepare a dataset | 201, 200, 409, 422, 500 |
| GET | `/datasets` | no | Every uploaded dataset, newest first, with its manifests | 200 |
| GET | `/datasets/{dataset_hash}/history` | no | Every counted test on this dataset's returns, run by run, with the count and the bar | 200, 404 |
| GET | `/sample/{name}` | no | A sample file. `name` is `panel.csv`, `dictionary.csv` or `hypotheses.yaml` | 200, 404 |
| GET | `/cases` | no | Dataset records in the ledger, uploads and benchmark datasets | 200 |

`POST /datasets` takes a multipart form.

| Field | Required | Meaning |
|---|---|---|
| `data` | yes | The CSV, or one zip that holds `panel.csv` and optionally `dictionary.csv` and `hypotheses.yaml` |
| `dictionary` | no | Variable definitions and roles. Replaces the one inside a zip |
| `hypotheses` | no | Your own hypotheses, as YAML or JSON. Replaces the one inside a zip |
| `uploaded_by` | no | A label stored with the upload |
| `firm_col`, `month_col`, `return_col` | no | Column names, when they differ from the defaults |

The response holds `dataset_hash` (the SHA-256 of the data file), `case_id`, `family_id`, `return_panel_id`, `dataset_fingerprint`, `existing`, and the two manifests.

| Status | Meaning |
|---|---|
| 201 | Stored and prepared |
| 200 | The same file with the same supporting inputs was already prepared. `existing` is `true` |
| 409 | The same CSV was already prepared with a different dictionary, hypotheses or column mapping. The saved preparation is unchanged. The body has `status: "conflict"`, `problems` and `dataset_hash` |
| 422 | The upload was rejected. `problems` lists every reason |
| 500 | Preparation failed for another reason |

See [Prepare your data](data.html) for the file format.

## Investigations

| Method | Path | Token | What it does | Status |
|---|---|---|---|---|
| POST | `/runs` | yes | Queue an investigation on a prepared dataset | 202, 404, 409, 503 |
| GET | `/runs` | no | Every run, newest first, with a held-back summary where one applies | 200 |
| GET | `/runs/{run_id}` | no | One run: `run`, `claim`, `outcome`, `launch`, `table` and its `tests` | 200, 404 |
| GET | `/runs/{run_id}/tests` | no | The tests the run sent through the test interface, in order | 200, 404 |
| GET | `/runs/{run_id}/stages` | no | The stage files a pipeline run wrote, by file name | 200, 404 |
| GET | `/runs/{run_id}/activity` | no | Up to 200 transcript events as short text. `event=<n>` returns the window around event `n` | 200, 404 |
| GET | `/runs/{run_id}/transcript` | no | The full transcript as a JSON Lines download | 200, 404 |
| GET | `/runs/{run_id}/export` | no | The run record with its held-back status, as a JSON download | 200, 404 |

`POST /runs` takes a JSON body with exactly two fields.

| Field | Format | Meaning |
|---|---|---|
| `dataset_hash` | 64 lowercase hex characters | The dataset to investigate, from `POST /datasets` |
| `request_id` | 32 to 36 characters of lowercase hex and hyphens, such as a UUID | Your id for this request. Sending it again returns the same run |

The response is `{"run_id": "r-...", "existing": false}`. `existing` is `true` when the `request_id` was seen before.

| Status | Meaning |
|---|---|
| 202 | Queued, or already queued under this `request_id` |
| 404 | No dataset with that hash |
| 409 | The queue is full, the server's run limit is reached, the `request_id` belongs to another dataset, the prepared files are missing, or the held-back data of this counting group has been opened |
| 503 | Starting investigations is not enabled on this server |

A run succeeded when `run.status` is `done`. A run that ended without a result has `failed`, `timeout` or `interrupted`. `launch.state` shows the queue state: `queued`, `running`, `finished`, or `uncertain` when the worker stopped before the run completed. An interrupted run is never replayed, because its tests may already be counted.

## Held-back check

| Method | Path | Token | What it does | Status |
|---|---|---|---|---|
| GET | `/runs/{run_id}/holdout` | no | Whether the check can be opened, or its saved receipt | 200 |
| POST | `/runs/{run_id}/holdout` | yes | Freeze the run's claims and test them once on the held-back months | 200, 409, 503 |

`GET` returns a `state`:

| `state` | Meaning |
|---|---|
| `unavailable` | The check cannot be opened. `reason` says why |
| `available` | The run is finished, valid and has claims. The check has not been opened |
| `reserved` | The check was recorded as opened and has no result yet |
| `completed` | The receipt, with one entry per claim in `per_candidate`: `variable`, `direction`, `holdout_t`, `n_months`, `passes_holdout` |
| `failed` | The check failed after it was recorded. It is not retried |
| `family_closed` | Another run in the same counting group opened the held-back data. `run_id` names it |

`POST` returns the receipt. A second `POST` for the same run and the same claims returns the same receipt and computes nothing. `409` carries the reason in `detail`, for example when the check is disabled, the run has no valid claims, another investigation in the group is still active, or the group was frozen for another set of claims. `503` means the check could not be completed and will not retry by itself.

See [The held-back check](held-back-check.html).

## Ledger and search

| Method | Path | Token | What it does | Status |
|---|---|---|---|---|
| GET | `/log` | no | Counting groups with their tests, the running count and the bar, plus row counts per table | 200 |
| GET | `/ask` | no | Search the run transcripts for the passages nearest to a question | 200 |
| GET | `/ask/index` | no | What a search covers: runs and passages indexed, the store, the embedding model | 200 |
| POST | `/ingest` | yes | Embed the transcripts of run folders into the search index | 200 |

| Route | Parameter | Default | Meaning |
|---|---|---|---|
| `/log` | `groups` | 50 | How many counting groups to return, 1 to 500 |
| `/log` | `kind` | `all` | `all`, `research` (uploaded data) or `eval` (benchmark runs) |
| `/ask` | `q` | required | The question, at least 2 characters |
| `/ask` | `k` | 5 | How many passages to return, 1 to 50 |
| `/ask` | `run` | none | Limit the search to one run id |
| `/ask/index` | `run` | none | Also report whether this run is indexed |
| `/ingest` | body `{"runs": "<pattern>"}` | `r-*` | A file name pattern for run folders |

Each hit of `/ask` names its run and dataset, so a passage can be traced to its source. See [Search the log](search.html).

## Benchmark

| Method | Path | Token | What it does | Status |
|---|---|---|---|---|
| GET | `/benchmark` | no | How each setup and model did on each set of suites, per kind of dataset | 200 |
| GET | `/evaluation` | no | Benchmark runs grouped by comparability key, each with an `eval_id` and a scorecard | 200 |
| GET | `/evaluation/{eval_id}` | no | One group with its runs | 200, 404 |
| GET | `/comparisons` | no | Paired comparisons between two groups, one entry per pair | 200 |
| GET | `/suites` | no | Suite versions registered in the ledger with their benchmark datasets | 200 |
| GET | `/framings` | no | The brief framings by name, with the sentence each adds to the neutral brief | 200 |

These routes read run folders and the ledger.

## Pages

These routes return HTML or text.

| Path | Page |
|---|---|
| `/` | Landing page |
| `/workspace.html` | The workspace |
| `/console.html` | The console. `/console2.html` serves the same page |
| `/console-v1.html`, `/console-looks.html` | The first console and a gallery of its looks |
| `/results.html` | Benchmark results dashboard |
| `/log.html` | The ledger page |
| `/evaluation.html`, `/evaluation_run.html` | Benchmark runs and one group of them |
| `/run.html`, `/static/runs.html` | Earlier run pages |
| `/problem.html` | The problems the method addresses |
| `/docs/` | These docs. `/docs/{page}.md` returns a page as Markdown |
| `/llms.txt`, `/llms-full.txt` | An index of the docs for language models, and all pages in one file |
| `/api-reference` | The generated API reference |
| `/static/...` | Static files |

## Examples

Fetch the sample files and upload them. The response includes the `dataset_hash`.

```bash
curl -s -O http://127.0.0.1:18770/sample/panel.csv
curl -s -O http://127.0.0.1:18770/sample/dictionary.csv
curl -s -O http://127.0.0.1:18770/sample/hypotheses.yaml
curl -s -X POST http://127.0.0.1:18770/datasets \
  -F data=@panel.csv -F dictionary=@dictionary.csv -F hypotheses=@hypotheses.yaml
```

Start an investigation. Replace `<dataset_hash>` with the value from the upload.

```bash
curl -s -X POST http://127.0.0.1:18770/runs \
  -H "Content-Type: application/json" \
  -d "{\"dataset_hash\": \"<dataset_hash>\", \"request_id\": \"$(uuidgen | tr 'A-Z' 'a-z')\"}"
```

Read the investigation and the tests it counted.

```bash
curl -s http://127.0.0.1:18770/runs/<run_id>
curl -s http://127.0.0.1:18770/runs/<run_id>/tests
```

Ask the log.

```bash
curl -s "http://127.0.0.1:18770/ask?q=which+variables+cleared+the+bar&k=5"
```

On a server that sets `WRITE_ACCESS_TOKEN`, add the header to each `POST`.

```bash
curl -s -X POST https://<your-host>/datasets \
  -H "Authorization: Bearer $WRITE_ACCESS_TOKEN" -F data=@panel.csv
```

## Test interface

The test interface is a separate service on port 8001. It is the only route to a statistic on returns. The deployed Kubernetes stack does not expose it outside the cluster, and the `make ms4-up` stack does not publish its port. Only the development stack (`make up`) publishes port 8001 on the host.

| Method | Path | What it does | Status |
|---|---|---|---|
| POST | `/tests` | Run one test request: validate, count, compute, log, return | 200, 422, 503 |
| GET | `/cases` | The datasets the service can test, each with `case_id`, `candidates`, `controls`, `train_months` and `dataset_kind` | 200 |
| GET | `/families/{family_id}` | The state of one counting group: `looks_so_far`, `hurdle`, `holdout_looks_used`, `holdout_cap` | 200 |
| GET | `/health` | `ok`, `version`, the log backend, the number of datasets, whether MCP is served (`mcp`, `mcp_access`) and the counting settings | 200 |

The same service is also an MCP server at `/mcp` when a token is set or the service is declared private. With `TI_MCP_ONLY=1` the service drops `POST /tests`, `GET /cases` and `GET /families`. See [MCP tools](mcp-tools.html).

`POST /tests` takes a JSON body. The example below runs against the development stack.

| Field | Meaning |
|---|---|
| `run_id` | The run making the call, in the form `r-<hex>` |
| `case_id` | The dataset |
| `variables` | One to ten candidate names. Each one is a counted test |
| `direction` | `positive` or `negative` |
| `test` | `kind` is `decile_long_short`. Optional: `n_groups` (2 to 20, default 10), `start`, `end`, `net_of` (up to five other candidates) |

```bash
curl -s -X POST http://127.0.0.1:8001/tests \
  -H "Content-Type: application/json" \
  -d '{"run_id": "r-a1b2c3", "case_id": "<case_id>", "variables": ["V1"], "direction": "positive", "test": {"kind": "decile_long_short"}}'
```

| Status | Body | Meaning |
|---|---|---|
| 200 | `results`, `looks_this_call`, `looks_so_far`, `hurdle`, `repeat_of`, `spec_hash`, `family_id`, `test_index` | The test ran, or an identical earlier test was served again. A repeat has `looks_this_call` 0 and names the earlier row in `repeat_of` |
| 422 | `{"status": "rejected", "errors": [...], "counted": false}` | The request was refused and nothing was counted. `code` is `family_closed` when the held-back data of the group has been opened |
| 503 | `{"status": "error", "errors": [...], "counted": false}` | The service could not write the log row, so it returned no result |

Each entry of `results` has `variable`, `t_stat`, `signed_t`, `mean_ls_return`, `n_months` and `passes_hurdle`. See [Counting rules](counting-rules.html) for what is counted and [JSON schemas](schemas.html) for the full request and response.

## Next

- [MCP tools](mcp-tools.html)
- [JSON schemas](schemas.html)
- [Ledger tables](ledger.html)

# API

The research-mode ingress (MS2 spec section 12). A researcher uploads a dataset; the service stores it by content hash, prepares it with the generator's `prepare` in the same process (the generator is a path dependency, so the CLI and the API share one code path), registers the result in Postgres through the application role, and serves the research workspace. Retrieval over indexed transcripts and recorded scorer results are available. The controlled orchestrator remains separate backend work. See the [frontend guide](../../docs/frontend/README.md) for local preview and integration.

## Endpoints

- `POST /datasets`: multipart form with `data` (CSV, required), `dictionary` (CSV `variable, definition[, role]`, optional) and `hypotheses` (YAML or JSON list of `{variable, direction, rationale}`, optional). `data` may also be one zip, the standard bundle: `panel.csv` (required), `dictionary.csv` and `hypotheses.yaml` (optional), at the top of the zip or inside one folder. Other files in the zip are ignored, and a dictionary or hypotheses file sent beside the zip takes the place of the one inside it. The zip is read in memory and never unpacked to disk; a bundle of more than 50 files, with a password, or that unpacks to more than 256 MB is refused. Returns 201 with the upload manifest and the prepare manifest (`dataset_id`, `dataset_fingerprint`, `return_panel_id`, `family_id`), 200 when the CSV and its supporting inputs match an existing preparation, 409 with the existing `dataset_hash` when the CSV matches but the dictionary, hypotheses or column mapping differ, or 422 with `problems`: every reason the upload cannot be used, as the generator's validation lists them.
- `GET /datasets`: the `datasets` table.
- `GET /datasets/{dataset_hash}/history`: every counted look at that dataset's returns. Returns the counting family, the count so far, the bar now, the bar the next new test will face and the bar of a first look (1.96), the number of repeated and refused calls, and the runs that tested it in time order. Each run has the count before and after it, the looks it added, the bar after it, the variables it claimed, and whether it ran on this upload or on another upload of the same returns. A pipeline run appears under its run folder; the id it sent to the test interface is kept as `interface_run_id`. A dataset nobody has tested returns a count of 0; an unknown dataset returns 404.
- `GET /log?groups=50&kind=all|research|eval`: the counting groups with their tests. `kind=research` keeps the groups of uploaded data, `kind=eval` the benchmark runs. The filter is applied before the limit, so the data groups are found however many benchmark runs came after them.
- `GET /runs`: one row per run from `data/runs/<run_id>/run.json` (run_id, case_id, harness_level, brief_framing, model_id, status, wall_seconds, claim_valid, n_claims), merged with the `runs` table rows when present.
- `GET /runs/{run_id}`: `run.json`, `claim.json`, scorer outcome, the table row, and the `tests` rows for that run. A local launcher receipt is returned separately as `launch`; process errors do not overwrite the model report.
- `GET /cases`: the `cases` table.
- `GET /health`.
- `GET /`: the research workspace (plain HTML, CSS and JavaScript; no build step or CDN). `GET /static/runs.html` retains the earlier runs page.
- `GET /capabilities`: reports whether a launcher and sample dataset are configured.
- `POST /runs`: starts a prepared dataset through an injected launcher; accepts `dataset_hash` and `request_id`. Disabled with HTTP 503 unless a launcher is supplied. The local preview makes requests idempotent and serializes launches.
- `GET /runs/{run_id}/activity`: latest 200 rendered event excerpts, with original line numbers and readable-event count. `?event=N` retrieves a window around a source event; unreadable line counts and source line numbers are explicit.
- `GET /runs/{run_id}/transcript`: downloads the complete original JSONL transcript.
- `GET /runs/{run_id}/export`: downloads the saved run, claim, scorer outcome and registered tests as JSON.
- `GET /sample/{name}`: serves the three approved synthetic example files when configured.
- `GET /evaluation` and `GET /evaluation/{eval_id}`: runs grouped by suite build, model, harness level, brief, reasoning effort, prompt version and schema version. The `eval_id` is a hash of those seven fields, so ids issued before the two version fields were added no longer resolve.
- `GET /comparisons`: the scorer's comparison ledger (`data/runs/comparisons.jsonl`) joined with any result file saved as `data/runs/comparisons/<baseline_key_id>-vs-<variant_key_id>.json`, one entry per pair. Each entry carries `variant_index` and `variants_tried` for its baseline, and each metric carries `mcnemar_p_bonferroni_current`, the McNemar p adjusted for today's count of variants.
- `GET /runs/{run_id}/stages`: `{file name: parsed JSON}` for every `*.json` file in the run's `stages/` folder, in name order; `{}` when the run has none; 404 for an unknown run.

## What an upload does

1. The CSV is checked for a firm id column, a month column, `ret_next` and numeric predictors. The column names come from the optional form fields `firm_col`, `month_col`, `return_col`, else the defaults in `specs/prepare_v1.yaml` (`permno`, `month`, `ret_next`), else a common name (`firm`, `ticker`, `id`, ...), else the one non-numeric column left. This is what `generator prepare --firm-col` does on the command line.
2. The file is written to `data/uploads/<sha256>/data.csv` with `dictionary.csv`, `hypotheses.yaml` and `upload_manifest.json` (validated against `schemas/upload_manifest.schema.json`).
3. `generator.prepare` runs on that folder, exactly as `generator prepare --upload data/uploads/<sha256>` would, and writes `data/prepared/<sha256>/` (`cases/<u-id>/`, `holdout/<u-id>/`, `prepare_manifest.json`, `validation_report.md`). A dataset that fails validation returns 422 with the full list of problems and leaves nothing behind.
4. Three rows are written in one transaction: `cases` (the prepared case, `dataset_kind = 'user'`), `datasets` (the upload with both manifests), and `families` with `family_id = <return_panel_id>|<team_id>`, kind `research`. Matching uploads are idempotent. Changed research inputs for an already-prepared CSV are rejected without modifying the original preparation; multiple configurations require a separate versioning contract. The 50 percent overlap join from `docs/test-interface-proposal.md` is a TODO in `api/db.py`; at MS2 exact `return_panel_id` equality is the family rule.

## Running it

```bash
make up                                  # postgres + api (http://localhost:8000)
make api-smoke                           # upload the sample dataset with curl and print the response
cd src/api && uv run --frozen pytest -q  # unit tests (memory registry, no Docker)
TEST_DATABASE_URL=postgresql://app:...@localhost:5432/honest_alpha uv run --frozen pytest -q tests/test_postgres.py
```

Settings from the environment: `DATABASE_URL`, `DATA_DIR` (default `/data`; uploads under `$DATA_DIR/uploads`, prepared under `$DATA_DIR/prepared`, runs under `$DATA_DIR/runs`), `SPECS_DIR` (`/specs`), `SCHEMAS_DIR` (`/schemas`), `TEAM_ID`, `GIT_COMMIT`. The app is built by `create_app(settings, registry)` at start; the registry is injectable, and unit tests use `MemoryRegistry`.

## Data it reads and writes

Writes `data/uploads/<sha256>/` and `data/prepared/<sha256>/` (`docs/data-versions.md`). Reads `data/runs/*/run.json` and `claim.json` (written by the baseline), `specs/prepare_v1.yaml`, `specs/brief_template_user.md`, `schemas/upload_manifest.schema.json` and `schemas/claim.schema.json`, all mounted read-only except `data/`. Through the application role it inserts into `cases`, `datasets`, `families` and updates `datasets`; it does not write statistical `tests`. Governed validation inserts a reservation in `holdout_looks` and a terminal receipt in `holdout_results`; the application role cannot update or delete either table.

## Controlled workspace and reserved-data validation

`compose.ms4.yaml` enables the queue, controlled worker and frozen holdout action. Use `make ms4-up` from the repository root; it applies additive database upgrades before starting the API. See [workspace setup](../../docs/ms4/README.md) and [holdout policy](../../docs/holdout.md).

GET `/runs/{run_id}/holdout` returns eligibility or the saved receipt. POST freezes a valid nonempty claim and evaluates reserved months once. Export includes `holdout_validation` separately from benchmark `outcome`. PostgreSQL reservations and completion rows are authoritative; opening reserved data closes further queue and statistical-service research for that return-panel/team family.

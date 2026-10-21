# API

The research-mode ingress (MS2 spec section 12). A researcher uploads a dataset; the service stores it by content hash, prepares it with the generator's `prepare` in the same process (the generator is a path dependency, so the CLI and the API share one code path), registers the result in Postgres through the application role, and serves the runs page. The orchestrator, memos, scorecards and ask-the-log arrive in later milestones.

## Endpoints

- `POST /datasets`: multipart form with `data` (CSV, required), `dictionary` (CSV `variable, definition[, role]`, optional) and `hypotheses` (YAML or JSON list of `{variable, direction, rationale}`, optional). Returns 201 with the upload manifest and the prepare manifest (`dataset_id`, `dataset_fingerprint`, `return_panel_id`, `family_id`), 200 with the same body when the identical file was prepared before, or 422 with `problems`: every reason the upload cannot be used, as the generator's validation lists them.
- `GET /datasets`: the `datasets` table.
- `GET /runs`: one row per run from `data/runs/<run_id>/run.json` (run_id, case_id, harness_level, brief_framing, model_id, status, wall_seconds, claim_valid, n_claims), merged with the `runs` table rows when present.
- `GET /runs/{run_id}`: `run.json`, `claim.json`, the table row, and the `tests` rows for that run.
- `GET /cases`: the `cases` table.
- `GET /health`.
- `GET /` and `GET /static/runs.html`: the runs page (plain HTML and a little JS, no build step, no CDN): an upload form posting to `/datasets` and the runs table with a link per run.

## What an upload does

1. The CSV is checked for a firm id column, a month column, `ret_next` and numeric predictors. The column names come from the optional form fields `firm_col`, `month_col`, `return_col`, else the defaults in `specs/prepare_v1.yaml` (`permno`, `month`, `ret_next`), else a common name (`firm`, `ticker`, `id`, ...), else the one non-numeric column left. This is what `generator prepare --firm-col` does on the command line.
2. The file is written to `data/uploads/<sha256>/data.csv` with `dictionary.csv`, `hypotheses.yaml` and `upload_manifest.json` (validated against `schemas/upload_manifest.schema.json`).
3. `generator.prepare` runs on that folder, exactly as `generator prepare --upload data/uploads/<sha256>` would, and writes `data/prepared/<sha256>/` (`cases/<u-id>/`, `holdout/<u-id>/`, `prepare_manifest.json`, `validation_report.md`). A dataset that fails validation returns 422 with the full list of problems and leaves nothing behind.
4. Three rows are written in one transaction: `cases` (the prepared case, `dataset_kind = 'user'`), `datasets` (the upload with both manifests), and `families` with `family_id = <return_panel_id>|<team_id>`, kind `research`. Every insert is idempotent. The 50 percent overlap join from `docs/test-interface-proposal.md` is a TODO in `api/db.py`; at MS2 exact `return_panel_id` equality is the family rule.

## Running it

```bash
make up                                  # postgres + api (http://localhost:8000)
make api-smoke                           # upload the sample dataset with curl and print the response
cd src/api && uv run --frozen pytest -q  # unit tests (memory registry, no Docker)
TEST_DATABASE_URL=postgresql://app:...@localhost:5432/honest_alpha uv run --frozen pytest -q tests/test_postgres.py
```

Settings from the environment: `DATABASE_URL`, `DATA_DIR` (default `/data`; uploads under `$DATA_DIR/uploads`, prepared under `$DATA_DIR/prepared`, runs under `$DATA_DIR/runs`), `SPECS_DIR` (`/specs`), `SCHEMAS_DIR` (`/schemas`), `TEAM_ID`, `GIT_COMMIT`. The app is built by `create_app(settings, registry)` at start; the registry is injectable, and unit tests use `MemoryRegistry`.

## Data it reads and writes

Writes `data/uploads/<sha256>/` and `data/prepared/<sha256>/` (`docs/data-versions.md`). Reads `data/runs/*/run.json` and `claim.json` (written by the baseline), `specs/prepare_v1.yaml`, `specs/brief_template_user.md`, `schemas/upload_manifest.schema.json` and `schemas/claim.schema.json`, all mounted read-only except `data/`. Through the application role it inserts into `cases`, `datasets`, `families` and updates `datasets`; it never writes `tests`, `runs` or `holdout_looks`.

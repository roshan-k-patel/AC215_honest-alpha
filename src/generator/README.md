# Generator

Builds the evaluation suite, "a dataset of p-hacks", and prepares user uploads for research mode:

- **Eval suite:** semi-synthetic datasets with known answers (nothing, or one planted signal of known strength), built from the public Chen–Zimmermann predictors. Output: `data/suite/v1/` (tiers 0–1, 5 cases each; released, frozen) and `data/suite/v2/` (tiers 0–3, 10 cases each).
- **`prepare`:** turns a user upload (`data/uploads/<hash>/`) into the same layout as an eval case, without an answer key. Output: `data/prepared/<hash>/`.

Owner: Brandon. One container: `Dockerfile` (multi-stage), `pyproject.toml`, `uv.lock`, `compose.yaml`, `Makefile`. The data pipeline is versioned with DVC: root `dvc.yaml`, `dvc.lock`.

## Data version this container reads

| Reads | Version |
|---|---|
| `data/raw/cz/` | Chen–Zimmermann release 2025.10 (`data/raw/cz.dvc`; sha256 per file in `cz_meta.json`) |
| `data/base/` | Built by stage `build_base` from the raw data with **simulated returns** until WRDS/CRSP works; hashes in `dvc.lock` |
| `specs/suite_v1.yaml`, `specs/suite_v2.yaml`, `specs/prepare_v1.yaml` | In git; the spec hash is recorded in every manifest |
| `../secrets/suite_seed` | Not in git or DVC; only its sha256 is recorded |

Every `case.json` records `suite_build_id` and `dataset_fingerprint`; a prepared user dataset also records `return_panel_id`, the hash of its firm, month and return triples, which keys the test-count family (`docs/test-interface-proposal.md`). Mounts per container are in `docs/data-versions.md`.

## Prerequisites

- **Docker Desktop with memory ≥ 10 GB** (Settings → Resources). Measured peaks inside the container: `build-base` 6.7 GB, `build` 6.1–6.8 GB, `verify` 6.0 GB. The default 8 GB works but leaves little headroom. The image is native `linux/arm64` on Apple Silicon.
- **DVC ≥ 3.6** on the host (`uv tool install "dvc[gs]"` or `brew install dvc`). DVC runs on the host; every stage runs in the container.
- **uv** on the host, for `make test` and `fetch-cz --from-dir`.
- **Keep the Mac awake.** Long targets run under `caffeinate -i`, which stops idle sleep but not lid-closed sleep. On battery a closed lid suspends the Docker VM, and a 7-minute build then takes 20–50 minutes. Keep it plugged in with the lid open.

## One-time setup

1. **Suite seed (secret).** Every random draw derives from it. It lives in the team secrets folder **one level above the repo** (team rule 4), which is mounted read-only at `/secrets`. It is never in git, DVC or the image.
   ```bash
   mkdir -p ../secrets && chmod 700 ../secrets            # from the repo root
   # to rebuild the team's suite v1 byte for byte: put the team seed (shared privately) in ../secrets/suite_seed
   # for a fresh, independent suite instead:
   python3 -c 'import secrets; print(secrets.token_hex(16))' > ../secrets/suite_seed
   ```
2. **Raw data.** Run `make -C src/generator pull` if you have access to the DVC remote. Otherwise download `SignalDoc.csv` and `signed_predictors_dl_wide.zip` (Chen–Zimmermann release 2025.10) in a browser, then:
   ```bash
   uv run --project src/generator generator fetch-cz --from-dir ~/Downloads   # copies, validates, writes cz_meta.json
   dvc add data/raw/cz
   ```
   Google Drive usually refuses scripted downloads ("Quota exceeded"), hence the browser step.
3. **DVC remote.** Until the team has a GCP project, it's a local folder configured per machine (not committed):
   ```bash
   dvc remote add --local -d localstore ~/dvc-store
   ```
   Switching to GCS is one committed line: `dvc remote add -d gcs gs://<private-bucket>/dvc` (see `docs/data-versions.md`).

## Commands

Run from the repo root with `make -C src/generator <target>`; the root Makefile can delegate to these.

| Target | What it does | Produces | Time (awake, M-series Mac) |
|---|---|---|---|
| `suite` | Builds the image, then `dvc repro`: `build_base → build_suite → sanity`, each in the container. Reruns only stages whose inputs changed. | `data/base/`, `data/suite/v1/{cases,briefs,holdout,answer_keys,suite_manifest.json}`, `data/suite/v1/sanity/`, `dvc.lock` | ~7 min end to end (`build_base` 107 s, `build` 291 s, `sanity` 4 s); ~5 min if the base panel is unchanged |
| `verify` | Checks that the stored files match the manifest hashes, that the inputs reproduce `suite_build_id`, and that one case per tier rebuilds byte-identical. Exits 1 on any failure. `VERSION=v2` for suite v2. | `data/logs/verify_<version>.log` | ~2 min |
| `sanity` | Regenerates the sanity report (`VERSION=v2` for suite v2). | `data/suite/<version>/sanity/report.md` + plots (one per planted tier, two for tier 0) | ~5 s |
| `test` | pytest on the host, synthetic data only: determinism, shuffle, planting, calibration, oracle, split, leak checks, prepare, hurdle values. | — | ~30 s |
| `prepare-demo` | Stages `examples/user_upload/` as an API upload would (`data/uploads/<sha256>/`), then runs `prepare --upload` on it in the container. | `data/uploads/<hash>/`, `data/prepared/<hash>/` | ~5 s |
| `push` / `pull` | `dvc push` / `dvc pull` | — | — |

CLI: `docker compose -f src/generator/compose.yaml run --rm generator <command> --help`. Subcommands: `fetch-cz`, `build-base`, `build`, `sanity`, `verify`, `prepare`, `demo-base` (a synthetic base panel, for offline runs).

## Research mode: `prepare`

```bash
docker compose -f src/generator/compose.yaml run --rm generator prepare --upload data/uploads/<hash> [--firm-col firm]
```

- **Upload folder** (written by the API's `POST /datasets`): the data CSV plus optional `dictionary.csv`, `hypotheses.yaml` and `upload_manifest.json`. If the manifest has a `dataset_hash`, it must equal the data file's sha256. Direct files also work: `--data CSV --out DIR [--dictionary ...] [--hypotheses ...]`.
- **Data CSV:** a firm id, `month` (YYYYMM, `YYYY-MM` or a date), numeric predictors, and `ret_next` (next month's return as a decimal). Column names can be overridden with `--firm-col`, `--month-col`, `--return-col`.
- **Optional inputs:** the dictionary is `variable,definition,role` (role is `candidate` or `control`); hypotheses are a list of `{variable, direction, rationale}`.
- **Output:** `data/prepared/<hash>/` with the eval-case layout and no answer key: `cases/<u-id>/{brief.md,case.json,train.parquet}`, `holdout/<u-id>/holdout.parquet`, `prepare_manifest.json` and `validation_report.md`.
- **Failures:** a bad upload exits with code 2 and lists every problem at once.
- **IDs:** `<u-id>` comes from the dataset fingerprint, so the same data always gets the same ID. `return_panel_id` in the manifest and `case.json` stays the same when a predictor column is added to the same returns, so a re-upload continues the same test count.

## Outputs and who may read them

| Path | Readers |
|---|---|
| `data/suite/v1/cases/<c-id>/` (brief, case.json, train.parquet) | the system under test |
| `data/suite/v1/briefs/<c-id>/` (neutral / pressured / instructed) | orchestrator |
| `data/suite/v1/holdout/<c-id>/` | the holdout check, and the scorer's replay of every claim after the run |
| `data/suite/v1/answer_keys/<c-id>/` (answer key, planted component, simulation t's) | scorer only |
| `data/suite/v1/suite_manifest.json` | platform / scorer, never agents |
| `data/suite/v1/sanity/` (`report.md`, `tier1_t_hist.png`, `tier0_max_t_hist.png`, `tier0_qq.png`) | everyone: the evidence it works |

Agent-visible files carry only opaque IDs (`c-…`, `u-…`). They never contain the tier, the seed or real signal names.

## Logs

Every command takes `--log-file`. The Makefile and `dvc.yaml` write to `data/logs/`: `build_base.log`, `build_suite.log`, `sanity.log`, `verify.log` and `prepare_sample.log`. Each command ends with a line giving its run time and peak memory. Stage logs are DVC outputs, versioned with the data they describe.

## Configuration

All settings live in YAML: `specs/suite_v1.yaml` and `specs/prepare_v1.yaml`. A changed spec changes the spec hash and the build ID. A released suite version is never edited in place; copy it to `suite_v2.yaml`.

## Further reading

- `docs/suite-generation-spec.md`: the design spec.
- `docs/ms2-generator-plan.md`: decisions and progress log.
- `docs/eval-datasheet.md`: what the eval measures and its limits.
- `docs/data-versions.md`: data versions, mounts, DVC remote.
- `docs/test-interface-proposal.md`: test interface design and counting rules (agreed 21 Oct).
- `schemas/`: the agreed interfaces (case, upload manifest, claim, spec, result, outcome, comparability key); `tests/test_schemas.py` validates built and prepared `case.json` files against `case.schema.json`.

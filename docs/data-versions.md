# Data versions

Which data each container reads, where it comes from and how it is versioned. Data is never committed to git: DVC tracks it, and `dvc.lock` (in git) pins the exact version of every stage's inputs and outputs. CRSP-derived returns cannot be redistributed, so the DVC remote must stay private.

## Datasets

| Path | Produced by | Version / provenance | Contents |
|---|---|---|---|
| `data/raw/cz/` | `generator fetch-cz` (or browser download + `fetch-cz --from-dir`), tracked by `data/raw/cz.dvc` | Chen–Zimmermann Open Source Asset Pricing **release 2025.10**: `SignalDoc.csv`, `signed_predictors_dl_wide.zip`; sha256 in `cz_meta.json` | Public firm-month predictors (signed), signal documentation |
| `data/raw/crsp/` | *(pending WRDS)* | CRSP monthly stock file, delisting-adjusted | Returns, price, market equity, exchange code |
| `data/base/` | DVC stage `build_base` | `base_meta.json` records the returns source, window, simulation settings, raw-file hashes and the seed hash | `panel.parquet` (permno, month, ret_next, 209 predictors, float32), `signal_doc.csv` |
| `data/uploads/<hash>/` | API `POST /datasets` (Roshan); `make -C src/generator prepare-demo` stages the sample the same way | `upload_manifest.json` (`dataset_hash` = sha256 of the data file) | A user upload as stored |
| `data/prepared/<hash>/` | `generator prepare --upload data/uploads/<hash>` | `prepare_manifest.json`: input file sha256s, upload hash, `prepare_spec_hash`, `dataset_fingerprint` | User upload in the eval-case layout: `cases/<u-id>/`, `holdout/<u-id>/`, no answer key |
| `data/suite/v1/` | DVC stages `build_suite`, `sanity` | `suite_manifest.json`: `suite_build_id`, spec / base panel / signal doc / seed / code / template hashes, sha256 of every file | `cases/`, `briefs/`, `holdout/`, `answer_keys/`, `sanity/` |

Current base panel: **simulated returns** (`returns_source: simulated`), because WRDS access is not ready. Switching to CRSP is `returns_source: crsp` in the spec plus the CRSP extract; everything downstream is unchanged, and the spec hash and build id change, so the two versions can never be confused.

## Which container sees which version

The three-way split of a suite is enforced by mounts: each directory is mounted only into the containers allowed to see it.

| Container (owner) | Mounts | Must never see |
|---|---|---|
| generator (Brandon) | `data/` read-write; `specs/`, `schemas/` and `../secrets` (at `/secrets`) read-only | — |
| agent / baseline (Saul) | `data/suite/v1/cases/<id>/` read-only; the orchestrator mounts the chosen framing from `briefs/<id>/` as `brief.md` | `holdout/`, `answer_keys/`, `briefs/` (other framings), `suite_manifest.json`, `secrets/` |
| holdout evaluator (Brandon) | `data/suite/v1/holdout/` | `answer_keys/` |
| scorer (Brandon) | `data/suite/v1/answer_keys/`, `suite_manifest.json` | — (runs after the agent finishes) |
| orchestrator (Roshan) | `data/suite/v1/briefs/`, `suite_manifest.json` (case list, opaque IDs) | `answer_keys/` |

A container records the `suite_build_id` it ran against (it is in every eval `case.json`) and the `dataset_fingerprint` (every eval and user `case.json`), so every logged run can be traced to one exact data version. Prepared user datasets get the same mounts as eval cases, minus the scorer. Eval runs are comparable only when their comparability key matches (`schemas/comparability_key.schema.json`).

## Reproducing a version

```bash
git checkout <commit>      # code, spec, dvc.lock
dvc pull                   # the data that commit pins (needs remote access)
make -C src/generator verify                # stored files match manifest hashes; inputs give the same build id;
                           # one case per tier rebuilds byte-identical
```

`make -C src/generator suite` (= `dvc repro`, every stage in the generator container) rebuilds only stages whose inputs changed. Rebuilding needs the suite seed in `../secrets/suite_seed`, the team secrets folder one level above the repo, mounted read-only at `/secrets` (not in git, DVC or the image; shared privately, e.g. via a password manager). Byte-identical rebuilds are guaranteed inside the container image, not between macOS and Linux builds.

## DVC remote

For now the default remote is a local directory outside the repo, configured per machine (`.dvc/config.local`, not committed):

```bash
dvc remote add --local -d localstore ~/dvc-store
```

When the team has a GCP project, switch with one line (committed, so everyone shares it):

```bash
dvc remote add -d gcs gs://<private-bucket>/dvc && dvc remote remove --local localstore
```

Credentials come from `gcloud auth application-default login` or `GOOGLE_APPLICATION_CREDENTIALS`; never commit them. The bucket must be private (CRSP licence). Then run `dvc push`.

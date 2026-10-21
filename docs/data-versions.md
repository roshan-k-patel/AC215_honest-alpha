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
| `data/suite/v1/` | DVC stages `build_suite`, `sanity` (frozen: released) | `suite_manifest.json`: `suite_build_id`, spec / base panel / signal doc / seed / code / template hashes, sha256 of every file | `cases/`, `briefs/`, `holdout/`, `answer_keys/`, `sanity/` |
| `data/suite/v2/` | DVC stages `build_suite_v2`, `sanity_v2` | as v1 | as v1; 40 cases (tiers 0–3, 10 each) |

Current base panel: **simulated returns** (`returns_source: simulated`), because WRDS access is not ready. The canonical suite v1 is build `0c148ff0aa4ba0e4` (21 Oct, fresh team seed, raw files byte-identical to the committed pointer), adopted in place of the 20 Oct build `d3c5697f45f5fd04` whose objects were never pushed; the pilot runs and the evidence refer to it. Suite v2 is build `a6dd0b367345fa7f` (21 Oct, `specs/suite_v2.yaml`): the same base panel as v1 (rebuilt from the team seed, byte-identical to the locked `data/base`), tiers 0–3 with 10 cases each, every planted tier calibrated on the holdout t (2.9, 2.3, 1.9). Its draws use `seed_namespace: v2`, i.e. sha256(team seed : v2), so it shares no case with v1 although both use the team seed and the same case IDs. Both suites are in the bucket: `dvc pull` on a fresh clone fetches v1 and v2 and `dvc status -c` is clean (verified 21 Oct).

Switching to CRSP is `returns_source: crsp` in the spec plus the CRSP extract; everything downstream is unchanged, and the spec hash and build id change, so the two versions can never be confused.

## Which container sees which version

The three-way split of a suite is enforced by mounts: each directory is mounted only into the containers allowed to see it. `<v>` is `SUITE_VERSION` in `.env` (`v2` in `.env.example`), so a second suite build can sit beside the first.

| Container (owner) | Mounts | Must never see |
|---|---|---|
| generator (Brandon) | `data/` read-write; `specs/`, `schemas/` and `../secrets` (at `/secrets`) read-only | — |
| agent / baseline | `data/suite/<v>/cases/<id>/` read-only; the chosen framing from `briefs/<id>/` read-only; its own `data/runs/<run_id>/` read-write and nothing else under `runs/` (sibling run folders hold `outcome.json` with the planted flags) | `holdout/`, `answer_keys/`, `briefs/` (other framings), `suite_manifest.json`, other runs, `secrets/` |
| holdout evaluator (Brandon; milestone 3) | `data/suite/<v>/holdout/` | `answer_keys/` |
| scorer (Brandon) | `data/suite/<v>/answer_keys/`, `data/suite/<v>/holdout/` (to replay every claim on the sealed months), `suite_manifest.json`, the run folders | — (runs after the agent finishes) |
| orchestrator (Roshan) | `data/suite/<v>/briefs/`, `suite_manifest.json` (case list, opaque IDs) | `answer_keys/` |
| test interface (Roshan, statistics Brandon) | `data/suite/<v>/cases/` and `data/prepared/` read-only, `schemas/` read-only | `holdout/`, `answer_keys/` |
| api (Roshan) | `data/uploads/`, `data/prepared/` read-write; `data/runs/` read-only; `specs/`, `schemas/` read-only | `data/suite/` entirely, `secrets/` |
| scorer (Brandon) | `data/suite/<v>/cases/`, `data/suite/<v>/answer_keys/`, `data/suite/<v>/holdout/` read-only; `data/runs/` read-write for `outcome.json` | — (runs after the agent finishes) |

A container records the `suite_build_id` it ran against (it is in every eval `case.json`) and the `dataset_fingerprint` (every eval and user `case.json`), so every logged run can be traced to one exact data version. Prepared user datasets get the same mounts as eval cases, minus the scorer. Eval runs are comparable only when their comparability key matches (`schemas/comparability_key.schema.json`).

## Reproducing a version

```bash
git checkout <commit>      # code, spec, dvc.lock
dvc pull                   # the data that commit pins (needs remote access)
make -C src/generator verify                # stored files match manifest hashes; inputs give the same build id;
                           # one case per tier rebuilds byte-identical
```

`make -C src/generator suite` (= `dvc repro`, every stage in the generator container) rebuilds only stages whose inputs changed. Released suite versions (v1) are `frozen` in `dvc.yaml`, because the build id hashes the generator code: re-running a released version after any code change would replace it with a new build. **Run `dvc pull` before `dvc repro`.** DVC rewrites even a frozen stage's `dvc.lock` entry from whatever is in the working tree, so a repro with a stale local `data/suite/v1/` repoints v1 in the lock; check `git diff dvc.lock` before committing. Rebuilding needs the suite seed in `../secrets/suite_seed`, the team secrets folder one level above the repo, mounted read-only at `/secrets` (not in git, DVC or the image; shared privately, e.g. via a password manager). Byte-identical rebuilds are guaranteed inside the container image. A macOS build and a Linux build may differ.

## DVC remote

The shared remote is the private bucket `gs://honest-alpha-dvc` (GCP project `ac215-508515`, us-central1, uniform bucket-level access, public access prevention on), created 21 Oct. `.dvc/config` is committed with it as the default remote, so everyone shares it. Credentials come from `gcloud auth application-default login` or `GOOGLE_APPLICATION_CREDENTIALS`; never commit them. The bucket must stay private (CRSP licence). Each teammate needs the Storage Object Admin role on the bucket; the project owner grants it per Google account.

```bash
gcloud auth application-default login
dvc push            # after a build on your machine
dvc pull            # to get the version that the checked-out dvc.lock pins
```

A per-machine local remote is still possible for offline work: `dvc remote add --local localstore ~/dvc-store` (goes in `.dvc/config.local`, which is ignored).

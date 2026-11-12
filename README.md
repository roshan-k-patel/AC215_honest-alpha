# honest-alpha

Can software stop an LLM agent from p-hacking? An auditable alpha-research pipeline with a planted-signal evaluation.

A quant uploads a dataset (firm, month, predictors, next-month return) and gets back findings with the full record of how they were reached. The pipeline enforces research discipline in code: ideas are written before the data is seen, every test is specified before it runs and counted after, the significance threshold rises with the count, and the final claim is checked once on months no step has touched. A suite of semi-synthetic datasets with planted signals and known answers is the pipeline's evaluation: a regression test run whenever the pipeline, its prompts, its interfaces or its model change.

Design notes are in `docs/`. The state of the build is in "Status at milestone 2" below.

**Front end:** [the research workspace guide](docs/frontend/README.md) covers the upload, preparation, investigation and findings flow, the local preview, and backend integration. The workspace is served at `/`. Its optional local adapter runs the existing exploratory baseline. The controlled pipeline and its holdout evaluation are separate backend work.

**Milestone 3 review (10 November):** [course requirements and readiness gaps](docs/frontend/MILESTONE_REVIEW.md), with links to Canvas, the TF's feedback and course guidance.

## Branches

| Branch | Purpose | How changes arrive |
|---|---|---|
| `main` | The last accepted milestone. Protected: no direct pushes, no force-pushes, no deletion. | Pull request from the milestone branch at submission, then a tag (`ms2`, `ms3`, ...). |
| `milestone2` (then `milestone3`, ...) | Integration branch for the milestone in progress. Created from `main`. | Pull requests from work branches. |
| `feat/<thing>` | Short-lived work branches off the milestone branch, one per piece of work. | Opened by whoever does the work; deleted after merge. |

## Team rules

1. Every change reaches `main` and the milestone branch by pull request. Direct pushes go to work branches only.
2. Environment files have one owner. The root `compose.yaml`, `Makefile`, `.env.example`, `secrets.env.example`, `.gitignore`, and every `Dockerfile`, `pyproject.toml` and `uv.lock` are owned by Roshan. A dependency or image change for a service is proposed by PR and merged by the owner, so two people never add conflicting dependencies in parallel.
3. `pyproject.toml` and `uv.lock` are both committed, per service, so every machine gets the same environment. Install with `uv sync`.
4. No secrets in the repository: no key files, no tokens in Dockerfiles (`ENV` and `ARG` persist in the image). Settings come from `.env` (git-ignored, no secrets; template in `.env.example`). Every secret lives in the `secrets/` folder one level above the repo: `../secrets/honest-alpha.env` (passwords, API keys; template in `secrets.env.example`), `../secrets/suite_seed`, and cloud key files, mounted read-only at `/secrets` where a container needs them.
5. Data is never committed. The base panel and suite versions are tracked with DVC in a private GCS bucket (CRSP-derived returns cannot be redistributed); user uploads are stored by content hash. Each container's README states which data version it reads.
6. Every service has a `Dockerfile`, a `pyproject.toml`, a `README.md` and `tests/`, and runs from the root `compose.yaml`. Dockerfiles copy `pyproject.toml` and `uv.lock` before the code, use a multi-stage build onto a slim image, run as a non-root user, and have a `.dockerignore`.
7. `make check` is the gate: the compose file resolves, every service's unit tests pass, and the log grants hold (proven by trying to update and delete as the application role). A commit that fails it does not go in. The formatter, the linter, a coverage floor, the config lint and the CI workflow that runs the same command arrive at milestone 4 (lecture 9).
8. Every member can explain every component. Code that only its author understands is rewritten or documented before it is merged.

## Ownership

| Who | Owns |
|---|---|
| Roshan | Platform: repository, compose and Makefile, environment files, Postgres schema and grants, orchestrator and queue, API (uploads, runs, memos, scorecards, ask-the-log), CI/CD, deployment, retrieval index. |
| Brandon | Research core: suite specification and generator, test-interface statistics and the correction, holdout check, scorer and oracle power, auditor training data and the adapter. |
| Saul | Front end (current assignment), plus harness: role prompts and tool schemas, model client, the free agent's sandbox (OpenHands), model endpoint configuration and serving. |

## Generator (evaluation suite and `prepare`)

Builds the planted-signal evaluation suites (v1: tiers 0 and 1, five cases each; v2: tiers 0 to 3, ten each) from the public Chen–Zimmermann predictors, and prepares user uploads (`data/uploads/<hash>/`) in the same layout. Details, commands and data versions: [`src/generator/README.md`](src/generator/README.md).

```bash
make -C src/generator suite          # base panel -> suite v1 and v2 -> sanity reports (DVC, in Docker; ~7 min)
make -C src/generator verify         # hashes, build id, byte-identical rebuild of one case per tier
make -C src/generator test           # unit tests (synthetic data)
make -C src/generator prepare-demo   # research mode on the sample upload
```

Needs Docker Desktop with ≥ 10 GB memory and the suite seed in `../secrets/suite_seed`, the team secrets folder one level above the repo (shared privately through a password manager, never in git, DVC or an image). Without the team seed, `make -C src/generator suite` still builds a valid suite with a fresh seed; it gets a different `suite_build_id`, so `make verify` against the committed `dvc.lock` will report a mismatch, which is expected. The shared data lives in the private DVC remote `gs://honest-alpha-dvc` (`dvc pull` after `gcloud auth application-default login`; access is granted per Google account). Evidence: `data/suite/v1/sanity/report.md` and plots, copied under `evidence/` for readers without DVC access.

## Status at milestone 2

Built and working, with evidence in `evidence/`:

- Five containers from one compose file: generator, baseline (the free agent), test interface, API, scorer. `make check` runs their tests and proves the log grants.
- Suites v1 and v2 built from the team seed, tracked by DVC in the private bucket, pinned by `dvc.lock`.
- The free agent run on every v2 case under the neutral brief and on tier 0 under the pressured brief: 50 scored runs, scorecards with intervals (`evidence/v2/`). Every claim is scored twice: as claimed, and after a replay on the sealed holdout months, so the pipeline, which faces a holdout check, can be compared fairly at milestone 3.
- The test interface: the one door to the returns data, every call counted and logged before the result is returned; an append-only log role.
- The API and its three pages: upload and prepare a dataset, the test suite results, the log with retrieval over run transcripts.

Arrives at milestone 3 (12 November), and marked as such on the pages and in the docs:

- The pipeline itself: one harness container running four model roles (hypothesis, design, audit, robustness) in a fixed order set by the orchestrator, with every test as one call to the test interface; the job queue; the holdout evaluator with its isolation test. "Run the analysis" on the home page is the button for it.
- Every test of the pipeline routed through the test interface, so the log page fills with counted tests. Today the free agent has the data in its own folder and never calls it.
- The headline comparison: the pipeline against the free agent on identical cases, same model, same brief.

## Changes since milestone 1

The milestone 1 proposal made the benchmark the product: a leaderboard of agents on planted-signal datasets. On 17 October we proposed to our TF that the benchmark become the evaluation and the product return to the original use case: a researcher uploads a dataset, with or without hypotheses, and the pipeline finds what predicts returns with the discipline enforced in software. The TF called it a stronger direction and framed the suite as "a dataset of p-hacks". Three things followed from that decision:

- The eval case and the user upload share one prepared layout, so the same code serves both, and the suite can run as a regression test on any change to a prompt, a schema, the model or the harness. Runs are comparable only when their key (suite build, model, harness level, brief, reasoning effort) matches.
- Two harness levels remain, the free agent as the reference line and the pipeline as the product. The "do not data mine" instruction and the one-shot holdout were dropped as separate levels; the instruction survives as a brief framing.
- The log is central: every test is written through one interface before its result is returned, the count spans runs on the same returns, and retrieval over the log is a product feature for the researcher and the audit step.

## Milestone 2 deliverables, where to find them

| Course deliverable | Where |
|---|---|
| Environment setup and running instances | This README ("Running it"); `evidence/docker-compose-ps.txt` and the screenshot |
| Containerised pipeline: Dockerfiles, a uv `pyproject.toml` per container, compose, run instructions | `src/generator`, `src/baseline`, `src/test_interface`, `src/api`, `src/scorer`, root `compose.yaml` and `Makefile`, one README per service |
| Evidence it works end to end: logs plus a sample input and output | `evidence/` (v1 pilot) and `evidence/v2/` (v2 pilot): case input, the agent's claim, the scorer's verdict, transcript, make run log, grants log, scorecards; `evidence/README.md` explains each file |
| Data versioning and which data version each container uses | `dvc.yaml`, `dvc.lock`, the private bucket, `docs/data-versions.md` (mount table) |
| Retrieval flow (LLM teams): collection, chunking, vector store, one documented query | `src/api/api/retrieval.py`, pgvector in `db/01-schema.sql`, `docs/retrieval-flow.md`, `evidence/ask-the-log.json` |
| Application mock-up and working skeleton | `docs/wireframe.png`; the runs page served by `src/api` (`make up`, then http://127.0.0.1:8000/) |
| Milestone 2 deck | `docs/slides/ms2-slides.md` (text and notes), `docs/slides/figures/` (every image), the deck on claude.ai: https://claude.ai/artifact/XSoofGJEFqkFeK5u9KJZuw (PDF export committed as `docs/slides/ms2-deck.pdf` once downloaded) |
| Design documents and decisions | `docs/` (PDF notes, generator spec, datasheet, proposals with the 21 Oct decisions), `docs/slides/ms2-slides.md` |

## Design figures

- `docs/architecture.png`: the system, every container and what passes between them (from `docs/system-design.pdf`).
- `docs/wireframe.png`: the four screens of the application, in the order a researcher meets them. The MS2 skeleton is the first screen's upload form and the runs list, served by the `api` service.
- `docs/retrieval-flow.md`: retrieval over the run log ("ask the log"), the one documented flow at MS2: transcripts embedded into pgvector, a question, the retrieved steps.

## Running it

```bash
cp .env.example .env          # settings: model id, ports, team id (no secrets)
mkdir -p ../secrets && cp secrets.env.example ../secrets/honest-alpha.env   # passwords, API key: one level above the repo
make check                    # compose resolves, unit tests pass, the log grants hold
make db                       # postgres with the schema (db/01-schema.sql) and the append-only application role
make up                       # every long-running service; `make down` stops them
make baseline CASE=data/suite/v1/cases/<id>   # the free agent on one case (src/baseline/README.md)
make run SMOKE=1              # the MS2 chain end to end with a stub model, no key needed
make ingest RUNS='r-pilot-*'  # embed run transcripts into the log store (pgvector); then make ask Q="..."
# SUITE_VERSION in .env (v2 in .env.example) picks which data/suite/<v> the test interface and scorer mount
make run                      # the MS2 chain end to end: suite -> services up -> free agent on one case -> scorer [CASE=...]
make help                     # every target
```

The root `compose.yaml` includes each service's own compose file (`src/<service>/compose.yaml`), so an owner edits only their file. Compose loads `.env` from the repo and `../secrets/honest-alpha.env` from above it; make never reads either and no image sees them. The log tables `tests`, `holdout_looks` and `events` are append-only for the application role; `make db-check` proves it by trying to update and delete as that role. `make db-reset` destroys the local database volume.

## MS3 changes

MS3 adds what the experiment plan needs: start from a reasoned baseline, change one setting at a time (including "far away" variants), compare each variant with the baseline **on the same cases** by false positive rate and power, then confirm the winner once on a held-out suite. Experiments are tracked in Weights & Biases.

**Padding tier (generator, tier 4).** One planted signal at tier 1 strength (τ_holdout 2.9) plus one candidate deliberately correlated with it: a pool signal whose |rank correlation| with the planted one is in [0.5, 0.8] (`relative: {min_abs_rho, max_abs_rho}` on the tier). The planted signal is drawn uniformly from the pool signals that have such a relative, the relative uniformly from its relatives; the other eight candidates keep |ρ| < 0.5 with both. Nothing is planted on the relative, but its sort picks up part of the planted effect, so it tempts a run into a padded claim. The answer key records it under `relatives` (variable, signal, signed rank correlation, the band, realized train and holdout t, true-effect t); case files never mention it, and the sanity report has a padding section and a band check. Specs without a `relative` keep their spec hash, so v1 and v2 still verify. Tests: `src/generator/tests/test_padding.py`.

**Suite v3: a development suite and a held-out suite.** Each has its own `seed_namespace` (`v3-dev`, `v3-holdout`), so they share no case with each other or with v1/v2. Tiers 1–3 keep v2's holdout calibration.

| Suite | Spec | Tier 0 | Tiers 1–3 | Padding (4) | Cases | Status |
|---|---|---|---|---|---|---|
| v3_dev | `specs/suite_v3_dev.yaml` | 20 | 10 each | 10 | 60 | built: build id `826db1e439a43c0e` (commit `78bf3e7`), 935 s, peak 6.0 GB, 4.1 GB on disk; sanity 6/6 and verify 7/7 PASS; `dvc push` was pending when this row was written |
| v3_holdout | `specs/suite_v3_holdout.yaml` | 40 | 20 each | 20 | 120 | not built (DVC stage frozen); estimated ~31 min, ~6 GB peak, ~8.8 GB |

v3_dev realized oracle power (mean): tier 1 0.884, tier 2 0.727, tier 3 0.597, padding 0.896; tier 0 has 10 of 20 cases with some |t| > 1.96 (reshuffle null 41%). Padding relatives: mean |ρ| 0.604 (0.501–0.765), 9 of 10 with |train t| > 1.96. Build and sanity-check: `caffeinate -i dvc repro sanity_v3_dev`; verify: `make -C src/generator verify VERSION=v3_dev`. The holdout suite is built once, when the winner is confirmed: `dvc unfreeze build_suite_v3_holdout sanity_v3_holdout && dvc repro sanity_v3_holdout`. The v2 stages are now frozen like v1 (released; a generator code change would otherwise make `dvc repro` rebuild them under a new build id).

**Scorer → W&B.** `scorer scorecard --wandb` (or `--wandb-offline`) logs one W&B run per comparability key: the key and its `key_id` as config, the suite build id, per tier the false positive rate, power and relative power with 95% intervals, padded-run and relative-claim counts, and a per-case outcomes table keyed by opaque case id only. Planted variable names, real signal names, human case ids and anything else from an answer key are never logged; every payload is checked before it is sent. Project, entity and mode come from `.env` (`WANDB_PROJECT`, `WANDB_ENTITY`, `WANDB_MODE`, `WANDB_DIR`); the API key comes only from `WANDB_API_KEY` in `../secrets/honest-alpha.env`. Offline mode needs no key. `wandb` is an optional extra of the scorer (`uv sync --extra wandb`), so the image and the tests do not need it.

**Paired comparison.** `scorer compare --baseline <key_id> --variant <key_id>` pairs the two configurations on the cases both ran and reports, per tier, the difference in false positive rate and in power (variant minus baseline) with a Newcombe 95% interval for paired proportions, and the exact McNemar test on the discordant cases; `--wandb` logs it as its own run. Each comparison is appended to a ledger (`data/runs/comparisons.jsonl`), and every result reports how many distinct variants have been compared against that baseline so far, with a Bonferroni-adjusted McNemar p, so our own tuning counts as testing. Details: [`src/scorer/README.md`](src/scorer/README.md); tests: `src/scorer/tests/test_tracking.py` (W&B mocked) and `test_compare.py`.

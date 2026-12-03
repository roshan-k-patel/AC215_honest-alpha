# honest-alpha

Can software stop an LLM agent from p-hacking? An auditable alpha-research pipeline with a planted-signal evaluation.

A quant uploads a dataset (firm, month, predictors, next-month return) and gets back findings with the full record of how they were reached. The pipeline enforces research discipline in code: ideas are written before the data is seen, every test is specified before it runs and counted after, the significance threshold rises with the count, and the separate scorer can check the final claim on reserved months no discovery step has touched. A suite of semi-synthetic datasets with planted signals and known answers is the pipeline's evaluation: a regression test run whenever the pipeline, its prompts, its interfaces or its model change.

## Correlated-signal experiment

This branch adds an experimental ambiguity report and a [fresh real-model evaluation](docs/extensions/signal-groups-results.md). It does not change the baseline claim or promote a new default.

## Milestone 4

**Run the complete local workspace:** `make ms4-up`, then open **http://127.0.0.1:18770**. Docker/Compose is the only application prerequisite. The default is a clearly labeled deterministic demo with real statistical tests and a durable PostgreSQL ledger; it needs no API keys or manual configuration.

[Findings and decisions](docs/ms4/findings.md) · [Demo cases](docs/ms4/demo-cases.md) · [Q&A](docs/ms4/qa.md) · [MS4 guide](docs/ms4/README.md) · [Design and API contracts](docs/ms4/design.md) · [Testing and coverage](docs/ms4/testing.md) · [Evaluation](docs/ms4/evaluation.md) · [Real-model confirmation](docs/ms4/live-evaluation.md) · [Rubric evidence](docs/ms4/rubric.md) · [Presentation](docs/ms4/presentation.md)

The live-model overlay uses the same seven-stage pipeline, now executing statistical requests over MCP. A real OpenRouter browser workflow and a frozen study of 126 paid investigation attempts (including 90 confirmation runs) are recorded separately from the existing registered benchmark. The original audit remains the default: the wording variant did not improve claims on completed matched runs. Failure handling, candidate-level evidence and high-overlap attribution warnings are strengthened without changing the statistical thresholds. Findings in the local workflow have **not** automatically passed a holdout check; the UI reports this explicitly.

Historical milestone sections below document their submission state. The MS4 guide supersedes the older exploratory frontend-preview instructions for the current local product.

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

## Milestone 3

Milestone 3 adds the controlled pipeline (the harness), a front end, a cloud deployment and tracked experiments that compare design choices on the same cases. The sections below say what changed since milestone 2, what the experiments found, how to reproduce them, and where this submission differs from the general milestone page.

### What changed since milestone 2

| Area | Milestone 2 | Milestone 3 |
|---|---|---|
| Containers | Five of our own: generator, free agent, test interface, API, scorer | Six: the harness is new (`src/harness/`). Postgres is the seventh container. |
| Pipeline | Only the free agent, which holds the data and counts nothing | The harness: four model roles and three code stages in a fixed order, with every statistic obtained through the test interface |
| Information between steps | `spec`, `result` and `claim` schemas | Three more schemas (`hypotheses`, `audit`, `robustness`); every run keeps one JSON file per step in `stages/` |
| Test interface | Plain portfolio sort | Also a test of one candidate net of others (`net_of`), counted like any other look |
| Suite | v2: 40 cases, tiers 0 to 3 | v3: a 60-case development suite and a 120-case held-out suite, with a padding tier |
| Experiments | One scored pilot | Each configuration is a tracked run in Weights & Biases; variants are compared with a baseline on the same cases |
| Front end | Three plain pages | A research workspace at `/`: upload, investigations, the pipeline's files per run, test ledger, evaluation, experiments |
| Deployment | Local only | The API and front end on Cloud Run, public |
| Running a whole suite | A shell loop | `make suite-run`: one configuration over every case, several at a time, resumable |

### The pipeline and what passes between its steps

```
brief + candidate definitions (no returns)
  1 hypothesis   model   -> stages/01_hypotheses.json    variable, direction, reason
  2 design       model   -> stages/02_design.json        one test request per hypothesis, hashed and frozen
  3 execution    code    -> stages/03_results.json       the test interface's responses: statistic, looks so far, bar
  4 audit        model   -> stages/04_audit.json         keep or reject per variable; code applies the bar
  5 robustness   model picks, code runs -> stages/05_robustness.json
  6 conditional  code    -> stages/06_conditional.json   each surviving claim net of the others; the final bar
  7 claim        code    -> claim.json                   statistics copied from logged results
```

The harness container mounts `case.json`, the brief and its own run folder. It mounts no data and reaches a statistic only through the test interface, which logs each test before returning it. The model can reject a result; it cannot keep one that fails the bar. Details, guarantees and the reasoning for every baseline parameter: [`src/harness/README.md`](src/harness/README.md).

Every prompt, schema and parameter is hashed into the run's comparability key (`prompt_version`, `schema_version`), with the model, the reasoning effort, the brief and the code commit. Changing any of them makes a new variant.

### Experiments

The plan agreed with our TF: start from a reasoned baseline, change one thing at a time, rerun the suite, and compare with the baseline on the same cases by false positive rate and power, including some distant variants. That work was done on the 60 cases of suite v3_dev. The design it produced was then frozen by a git tag (`ms3-design-frozen`) and tested once on 280 fresh cases under a plan registered beforehand ([`docs/ms3-confirmation-plan.md`](docs/ms3-confirmation-plan.md)).

#### The confirmation on fresh cases

**The primary claim was not confirmed.** The plan's one primary test asked whether the frozen design makes fewer false claims than the free agent on padding cases, with Claude Opus 5.5. It made 7 of 40 against 11 of 40; exact McNemar p = 0.125. The table is copied from the analysis the registered script wrote, [`evidence/ms3/confirm/analysis.md`](evidence/ms3/confirm/analysis.md), which is committed unedited.

| Opus 5.5, 280 fresh cases | Free agent | Free agent given the rules in its brief | Frozen design |
|---|---|---|---|
| Padding cases with a false claim, of 40 | 11 (27.5%) | 1 (2.5%) | 7 (17.5%) |
| No-signal cases with a false claim, of 120 | 7 (5.8%) | 10 (8.3%) | 9 (7.5%) |
| Planted cases, tiers 1 to 3, every signal found, of 120 | 111 | 89 | 94 |
| Cases with a false claim left after the holdout replay, of 280 | 6 | 1 | 2 |
| Cost per case | $0.098 | $0.110 | $0.068 |

![The confirmation on fresh cases: false claims and detection for three arms on two models](evidence/ms3/confirm/confirmation.png)

- **By the plan's own rules the result counts against the design:** the primary test failed, and the frozen design's no-signal rate is above the free agent's. Its no-signal rate is compatible with the 5% its bar allows (one-sided exact p = 0.147).
- **Rules written in the brief did at least as well as the pipeline on Opus.** A free agent told to state hypotheses first, count every test and correct for the count made 1 padding false claim of 40 against the pipeline's 7 (p = 0.031), with similar detection. What the software adds over prose rules is unproven by these runs.
- **Both forms of discipline cost detection.** The frozen design finds every planted signal on 14 points fewer tier 1 to 3 cases than the free agent (p < 0.001).
- **The conditional check has its own evidence.** Against the same pipeline with counting only, padding false claims fall from 14 to 7 of 40 (p = 0.039).
- **On Haiku 5.5 the primary test passes** (6 of 40 against 15, p = 0.004), and the pipeline loses 27.5 points of detection there.
- **The development suite overstated the pipeline.** On its 10 padding cases the score was 1 false claim against 8. Settings chosen on 60 cases fitted those cases, which is the effect the product is about. A check of the suites run before any arm predicted the fresh-case result: about 20% on padding for a rule of this kind.

#### Exploration after the confirmation

Two further experiments ran after the tag. They are outside the registered analysis and change nothing in the frozen design; details are in the log under "Exploration".

- **A screen of seven settings** (32 arms on Haiku 5.5, 1,920 runs on the development cases; `evidence/ms3/factorial/screen.json`). The number of hypotheses the pipeline may write is the largest lever: ten against five finds 33.5 points more of the planted signals (adjusted p < 0.001) with no measurable change in false claims. The conditional check is the only setting that lowers false claims. Reasoning effort and what the audit sees made no measurable difference.
- **A tier with two real, correlated signals per case** (20 cases, Opus 5.5; `evidence/ms3/twin/twin.md`). The frozen design finds both signals in 13 of 20 cases, the free agent in 20 (p = 0.016), and the frozen design makes no false claim against the free agent's 2. This is the cost side of the conditional check. The tier is new, its owner has not reviewed it, and its sanity report fails one check on a label collision described in the log.

- **Flat-bar replay, transcript audit and the trade in counts** are in the log under "Exploration". With a fixed bar of 1.96 the pipeline's false claims on cases with nothing to find would have been 47 of 120 against 9. A scan of all 1,120 free agent transcripts found no run reading outside its folder and found that the Opus agent with written rules followed them.

The application has a results dashboard at `/results.html` (linked from the workspace sidebar): filter these results by experiment, model, kind of case and approach, combine models, and download the table. Its data file is rebuilt with `python3 scripts/build_dashboard_data.py`.

A second interface is at `/console.html` (linked from the sidebar as "Console (new)"): the same data as the workspace, laid out as one screen inside a device frame with a fixed menu, driven by the arrow keys, Enter and Esc or by the mouse, with a command line at the bottom. Run groups lead to runs, and a run has tabs for its overview, pipeline steps, activity, score and files. Uploading a dataset, the test ledger and the log search are menu items. The classic workspace at `/` is unchanged. The console has several looks, shown side by side at `/console-looks.html`; the layout, keys and commands are the same in each. `/console.html` now opens the second version of the console in the Glass Console look: a Home menu, a Benchmark screen with bars by model and approach, one Runs screen (benchmark runs by suite run or case by case, the settings sweep, and runs on uploaded data), Your data, Test counts, Search transcripts and Help. Its benchmark numbers come from `GET /benchmark`, which counts the first run of each case. The first version stays at `/console-v1.html`.

#### Development runs

Every arm below is 60 runs on suite v3_dev with Claude Opus 5.5 unless stated, and each is one tracked run in W&B. Read these as the record of how the design was chosen. The confirmation above is the test of it.

| Arm | Key id | Tier 0 false positives | Padding tier false claims | Power, tiers 1 / 2 / 3 / padding | Cost per case |
|---|---|---|---|---|---|
| Free agent, Opus 5.5 | `19c62ced71a7` | 10% | 80% | 100 / 90 / 100 / 100% | $0.099 |
| Free agent, gpt-6.1-sol | `0e6f751396d8` | 5% | 80% | 100 / 90 / 100 / 100% | $0.075 |
| Harness baseline | `d9e298550e88` | 0% | 60% | 90 / 70 / 90 / 90% | $0.070 |
| Harness, two-sided direction rule | `754f79077fb8` | 0% | 50% | 90 / 70 / 90 / 100% | $0.071 |
| Harness, conditional check | `36284acdee9c` | 0% | 10% | 80 / 70 / 90 / 90% | $0.068 |
| Harness baseline, run again | `ce9340f5055f` | 0% | 50% | 80 / 70 / 90 / 90% | $0.070 |
| Harness, both changes (the design we keep) | `42a15d082f7e` | 0% | 10% | 90 / 70 / 90 / 90% | $0.071 |

Rates are as claimed, before the scorer's replay on the holdout months. After the replay the padding tier's false claims are 30% for the free agent and for the harness baseline, and 0% for the two arms with the conditional check. The first three harness arms ran at commit `970c742`; the last two at `6723b8b`, after an independent review of the conditional check. The tier 0 rate of the conditional-check arm is over 19 valid runs: one run stopped closed on a failed model call.

What the development runs showed (the first two points did not hold at this size on fresh cases):

- **Padding is the free agent's failure, and on these 10 cases the conditional check removed it.** On a padding case the free agent finds the planted signal and, in 8 of 10 cases, also claims something false, usually the correlated copy. Counting looks and raising the bar does not help much (60% and 50% for the harness baseline): the copy carries a real effect second-hand and clears the bar. Testing each surviving claim net of the others does (10%). Free agent against the kept design: 7 of 10 cases change, all in the same direction; difference −70 points, 95% interval −87 to −27; exact McNemar p = 0.016, and 0.06 after adjusting for the four variants compared with that baseline.
- **The harness made no false claim on a development no-signal case** (0 of 20, against 2 of 20 and 1 of 20 for the free agent). Two cases cannot settle this. On the 120 fresh no-signal cases the frozen design made 9 false claims and the free agent 7.
- **Discipline costs power.** The harness finds 90 / 70 / 90% of the planted signals in tiers 1 to 3 against 100 / 90 / 100%. Of the six signals the baseline missed, four had an effect with the opposite sign to the one the model predicted before the data, and two were below the bar of 2.81.
- **A two-sided rule recovers one of them.** The bar is already two-sided, so a result can count in either direction for the same look. The audit role then rejected most opposite-sign results, because its prompt calls a sign mismatch a reason for doubt. Before that sentence existed the audit rejected nothing in 59 runs. What the audit is told is a parameter with a visible effect.
- **The model matters less than the process.** Opus 5.5 and gpt-6.1-sol as the free agent differ by one case in any tier.
- **The first real runs found defects that no unit test had.** The design role dropped one hypothesis per case, once the planted one, so the design step must now plan every hypothesis. Two independent reviews of the harness found eleven defects, including a refused test that counted as passed; each is fixed with a test.

Limits. A tier has 10 or 20 cases, so only large differences can be told apart; an exact McNemar test needs six cases changing one way and none the other to reach p below 0.05. The comparison ledger (`data/runs/comparisons.jsonl`) counts every variant tried against a baseline and reports an adjusted p. Two arms with the same settings differ by chance alone: the harness baseline run twice disagreed on 2 of 60 cases, one detection and one false claim, so a one-case difference in a tier is noise.

The full record of every arm, comparison, observation, defect, decision and next step is in [`docs/ms3-experiment-log.md`](docs/ms3-experiment-log.md); per-arm counts are in `evidence/ms3/results.json` and the figure is `evidence/ms3/evolution.png`.

W&B project: https://forge.coreweave.com/wandb/rpatel9/honest-alpha. It holds one scorecard run per arm above and one run per comparison. The confirmation is run [rklblvip](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/rklblvip) and the screen is run [4bpube9e](https://forge.coreweave.com/wandb/rpatel9/honest-alpha/runs/4bpube9e). Two scorecards were logged twice; the duplicates are identical.

### Reproducing it

```bash
dvc pull                                         # suites v1, v2 and v3_dev from the team bucket
# .env: SUITE_VERSION=v3_dev ; ../secrets/honest-alpha.env: LLM_API_KEY, ANTHROPIC_API_KEY, WANDB_API_KEY
make check                                       # compose resolves, unit tests pass, the log grants hold
make up                                          # postgres, test interface, API with the front end (http://127.0.0.1:8000)
make harness CASE=data/suite/v3_dev/cases/<id> SMOKE=1          # the pipeline on one case with a stub model, no key
LLM_MODEL=anthropic/claude-opus-5-5 make suite-run SUITE=data/suite/v3_dev ARM=baseline TAG=opus55    # free agent, 60 cases
LLM_MODEL=anthropic/claude-opus-5-5 make suite-run SUITE=data/suite/v3_dev ARM=harness TAG=opus55base # harness baseline
HARNESS_DIRECTION_RULE=two_sided HARNESS_NET_OF_CLAIMS=1 LLM_MODEL=anthropic/claude-opus-5-5 \
  make suite-run SUITE=data/suite/v3_dev ARM=harness TAG=opus55final                                  # a variant
make score RUNS='data/runs/r-v3dev-*'            # outcome.json per run against the sealed answer keys
make track RUNS='data/runs/r-v3dev-*'            # scorecards per configuration, one W&B run each; prints the key ids
make compare BASELINE=<key id> VARIANT=<key id> RUNS='data/runs/r-v3dev-*'   # paired comparison, logged to W&B
```

The confirmation, from the frozen tag:

```bash
git checkout ms3-design-frozen                   # the design, the plan and the analysis script as registered
dvc pull                                         # adds suites v3_holdout, v3_null and v3_signal
# .env: SUITE_VERSION=v3_all (a folder holding the cases of every v3 suite); make up
scripts/run_confirmation_phases.sh               # lists the phases; run each one, e.g. opus-frozen-primary
make score RUNS='data/runs/r-v3null-*'           # then r-v3holdout-* and r-v3signal-*, once every arm has finished
uv run --project src/scorer --frozen python scripts/confirm_analysis.py --arms evidence/ms3/confirm/arms.json \
  --primary-model anthropic/claude-opus-5-5 --reference evidence/ms3/confirm/validity.json   # results.json, analysis.md
uv run --project src/scorer --frozen --with matplotlib python docs/figures/ms3_confirmation.py   # the figure
```

The runner script and the arms file were added after the tag (commits `063a724` to `1c8a73b`), so take those two from `milestone3`. The 2,320 confirmation runs cost about $109.

An `anthropic/` model uses `ANTHROPIC_API_KEY`; any other model uses `LLM_API_KEY`. `make suite-run` skips cases that already finished and records one code commit per arm. `make track WANDB=--wandb-offline` needs no W&B key.

### Deployment

The API and the front end run on Cloud Run: https://honest-alpha-api-3ihzh7kaia-uc.a.run.app

```bash
curl https://honest-alpha-api-3ihzh7kaia-uc.a.run.app/health
curl https://honest-alpha-api-3ihzh7kaia-uc.a.run.app/runs
curl "https://honest-alpha-api-3ihzh7kaia-uc.a.run.app/ask?q=which+runs+claimed+V10"
```

How it is built, deployed and redeployed, how to read its logs in Cloud Logging, and what it deliberately does not do: [`docs/deployment.md`](docs/deployment.md). The key for search embeddings reaches the service from Secret Manager; no image contains a secret. Starting a run is switched off in the cloud copy: an agent has a shell and a key in its environment and reads uploaded text, so a public endpoint that starts one could be used to leak the key. Runs execute on a developer machine.

### Differences from the general milestone 3 page

Our TF named two themes for this milestone: running in the cloud, and model experiments tracked in Weights & Biases. He approved the experiment plan above and said that experiments on an agent's design count as model experimentation. Where the general page asks for something else, this is what we have.

| Page item | What we have |
|---|---|
| Experiment tracking in W&B | Every configuration and every comparison is a W&B run (`make track`, `make compare`). |
| Serverless training on Vertex AI | No model is trained. The equivalent is a tracked evaluation arm: one configuration run over the suite and scored. It runs on a developer machine. |
| Serverless deployment | The API and front end on Cloud Run, public. |
| An automated pipeline (Vertex AI Pipelines or equivalent) | `make suite-run`, `make score`, `make track` and `make compare` chain preprocessing output, evaluation and tracking; DVC stages build the suites. No Vertex AI pipeline. |
| Monitoring | Cloud Logging for the deployed service; locally the append-only Postgres log of every test and the per-run transcripts. |
| A working, documented, tested API | `src/api/README.md` lists the endpoints; examples above; API unit tests run in `make check`. |

Not built: the job queue and orchestrator service (the harness runs as a job per case), a holdout stage inside the harness (the scorer replays every claim on the holdout months), the new suite tiers proposed at milestone 2 (signals that drop in and out, renamed variables), and a fine-tuned auditor.

### Suite v3, tracking and comparison in detail

**Padding tier (generator, tier 4).** One planted signal at tier 1 strength (τ_holdout 2.9) plus one candidate deliberately correlated with it: a pool signal whose |rank correlation| with the planted one is in [0.5, 0.8] (`relative: {min_abs_rho, max_abs_rho}` on the tier). The planted signal is drawn uniformly from the pool signals that have such a relative, the relative uniformly from its relatives; the other eight candidates keep |ρ| < 0.5 with both. Nothing is planted on the relative, but its sort picks up part of the planted effect, so it tempts a run into a padded claim. The answer key records it under `relatives` (variable, signal, signed rank correlation, the band, realized train and holdout t, true-effect t); case files never mention it, and the sanity report has a padding section and a band check. Specs without a `relative` keep their spec hash, so v1 and v2 still verify. Tests: `src/generator/tests/test_padding.py`.

**Suite v3: a development suite and a held-out suite.** Each has its own `seed_namespace` (`v3-dev`, `v3-holdout`), so they share no case with each other or with v1/v2. Tiers 1–3 keep v2's holdout calibration.

| Suite | Spec | Tier 0 | Tiers 1–3 | Padding (4) | Cases | Status |
|---|---|---|---|---|---|---|
| v3_dev | `specs/suite_v3_dev.yaml` | 20 | 10 each | 10 | 60 | built: build id `826db1e439a43c0e` (commit `78bf3e7`), 935 s, peak 6.0 GB, 4.1 GB on disk; sanity 6/6 and verify 7/7 PASS; pushed to the team bucket |
| v3_holdout | `specs/suite_v3_holdout.yaml` | 40 | 20 each | 20 | 120 | not built (DVC stage frozen); estimated ~31 min, ~6 GB peak, ~8.8 GB |

v3_dev realized oracle power (mean): tier 1 0.884, tier 2 0.727, tier 3 0.597, padding 0.896; tier 0 has 10 of 20 cases with some |t| > 1.96 (reshuffle null 41%). Padding relatives: mean |ρ| 0.604 (0.501–0.765), 9 of 10 with |train t| > 1.96. Build and sanity-check: `caffeinate -i dvc repro sanity_v3_dev`; verify: `make -C src/generator verify VERSION=v3_dev`. The holdout suite is built once, when the winner is confirmed: `dvc unfreeze build_suite_v3_holdout sanity_v3_holdout && dvc repro sanity_v3_holdout`. The v2 stages are now frozen like v1 (released; a generator code change would otherwise make `dvc repro` rebuild them under a new build id).

**Scorer → W&B.** `scorer scorecard --wandb` (or `--wandb-offline`) logs one W&B run per comparability key: the key and its `key_id` as config, the suite build id, per tier the false positive rate, power and relative power with 95% intervals, padded-run and relative-claim counts, and a per-case outcomes table keyed by opaque case id only. Planted variable names, real signal names, human case ids and anything else from an answer key are never logged; every payload is checked before it is sent. Project, entity and mode come from `.env` (`WANDB_PROJECT`, `WANDB_ENTITY`, `WANDB_MODE`, `WANDB_DIR`); the API key comes only from `WANDB_API_KEY` in `../secrets/honest-alpha.env`. Offline mode needs no key. `wandb` is an optional extra of the scorer (`uv sync --extra wandb`), so the image and the tests do not need it.

**Paired comparison.** `scorer compare --baseline <key_id> --variant <key_id>` pairs the two configurations on the cases both ran and reports, per tier, the difference in false positive rate and in power (variant minus baseline) with a Newcombe 95% interval for paired proportions, and the exact McNemar test on the discordant cases; `--wandb` logs it as its own run. Each comparison is appended to a ledger (`data/runs/comparisons.jsonl`), and every result reports how many distinct variants have been compared against that baseline so far, with a Bonferroni-adjusted McNemar p, so our own tuning counts as testing. Details: [`src/scorer/README.md`](src/scorer/README.md); tests: `src/scorer/tests/test_tracking.py` (W&B mocked) and `test_compare.py`.

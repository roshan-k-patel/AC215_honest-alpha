# Evidence

The files `docs/ms2-spec.pdf` section 15 asks for, plus a few that the slides use. `scripts/collect_evidence.sh` copies the file artefacts from `data/` and exports the log tables; screenshots are taken by hand. Nothing here contains returns data: `train.parquet` is never copied.

## Files

| File | What it proves | Rubric item | How it is produced | Status |
|---|---|---|---|---|
| `docker-compose-ps.png`, `docker-compose-ps.txt` | Every service of the stack is up from one compose file: postgres, test interface, api. | Containers | `docker compose ps` after `make up`; the `.png` is the same output rendered to an image, the `.txt` the raw output. | Exists (21 Oct, three services healthy) |
| `make-run.log` | The one-command run goes end to end: data check, services up, a stub-model baseline run. | Containers; pipeline and baseline | `make run SMOKE=1 2>&1 \| tee evidence/make-run.log` (the stub-model chain, no key needed). | Exists |
| `make-help.txt` | The root Makefile exposes every step as a target. | Containers; documentation | `make help`, written by `scripts/collect_evidence.sh`. | Exists after the script runs |
| `db-check.log` | The application role can insert log rows and is refused on update and delete (`tests`, `holdout_looks`, `events`). | Containers; pipeline and baseline | `make db-check 2>&1 \| tee evidence/db-check.log`. | Exists |
| `case.json` | The input the agent sees: candidates with real definitions, controls, months, suite build id, dataset fingerprint, claim schema; no tier, no seed. | Pipeline and baseline; data versioning | Copied from `data/suite/v1/cases/c-00c9b67fa1/case.json` by `scripts/collect_evidence.sh`. | Exists after the script runs |
| `brief.md` | The task text rendered from `case.json` (neutral framing). | Pipeline and baseline | Copied from `data/suite/v1/cases/c-00c9b67fa1/brief.md` by the script. | Exists after the script runs |
| `claim.json` | The agent's output for that case, valid against the claim schema: V10, positive, t 3.02 on a no-signal case. | Pipeline and baseline | Copied from `data/runs/r-pilot-neutral-c-00c9b67fa1/claim.json` by the script. | Exists after the script runs |
| `run.json` | Model id, reasoning effort, wall-clock, command count, tokens, cost, claim validity, suite build id and fingerprint for that run. | Pipeline and baseline; data versioning | Copied from `data/runs/r-pilot-neutral-c-00c9b67fa1/run.json` by the script. | Exists after the script runs |
| `transcript.jsonl` | Every event of the run: the agent reads the returns, tests all ten candidates in one script, writes the claim. | Pipeline and baseline | Copied from `data/runs/r-pilot-neutral-c-00c9b67fa1/transcript.jsonl` by the script. | Exists after the script runs |
| `outcome.json` | The scorer's verdict for that run: one false claim, nine correct silences, with the reported t, the recomputed t and the true-effect t of the claimed variable. | Pipeline and baseline | `make score RUNS='data/runs/r-pilot-*'` (the scorer container, rows into `outcomes`), then copied by the script. | Exists |
| `scorecard.json` | Scorecards per comparability key: false positive rate and power per tier with 95% intervals, relative power, the reference line. Matches the hand scores in `pilot_scores.json`. | Pipeline and baseline | `make scorecard RUNS='data/runs/r-pilot-*'`, copied from `data/runs/scorecard.json`. | Exists |
| `pilot_scores.json` | Hand scores for every pilot run against the answer keys, with cost, time and command counts. | Pipeline and baseline | `python3 scripts/score_runs.py --suite data/suite/v1 --runs 'data/runs/r-pilot-*' --json data/runs/pilot_scores.json`, then copied by the script. | Exists after the script runs |
| `sanity/report.md`, `sanity/tier0_max_t_hist.png`, `sanity/tier0_qq.png`, `sanity/tier1_t_hist.png` | The generator does what the spec says: tier 0 t's follow the null, tier 1 training t's land near the target, splits and leak checks pass. | Pipeline and baseline; data versioning | `make sanity` (DVC stage `sanity` in the generator container), then copied from `data/suite/v1/sanity/` by the script. | Exists after the script runs |
| `tests_export.csv` | The test interface logs one row per call with family, sequence, spec hash, looks, suite build id and code commit. | Pipeline and baseline; data versioning | `\copy` from Postgres, written by the script (the exact command is in `scripts/collect_evidence.sh`). | Exists |
| `runs_export.csv` | Every run carries case, harness level, framing, model, status, tokens, cost and code commit. | Pipeline and baseline; data versioning | `\copy` from Postgres, written by the script. | Exists |
| `runs-page.png` | The skeleton: the home page served by the API accepts an upload, stores it under its content hash, prepares it (training and sealed holdout months) and lists it with the tests counted on it so far, from the log. The milestone 3 buttons are present, disabled and labelled. | Skeleton with UI to backend | Screenshot of http://127.0.0.1:8000/ after `make up` and `make api-smoke` (which stores the sample upload). The test suite and log pages are worth a screenshot each as well. | Exists (21 Oct) |
| `test-suite-page.png`, `log-page.png` | The other two pages of the skeleton: the test suite table with four scored runs and the practice toggle; the log with the two counting groups, the running bar, and the search box. | Skeleton with UI to backend | Screenshots of `/evaluation.html` and `/log.html`. | Exists (21 Oct) |
| `dvc-status.png`, `dvc-status.txt` | Base panel and suite v1 are tracked by DVC; the raw data matches the remote; the local build with a fresh seed shows as a modified lock. | Data versioning | `dvc status` and `dvc status -c` at the repo root; the `.png` is the output rendered to an image, the `.txt` the raw output. | Exists (21 Oct: `dvc status` clean, cache and remote in sync) |
| `../docs/wireframe.png`, `../docs/architecture.png` | The application mock-up (four screens) and the container architecture, rendered from the design note. | Skeleton with UI to backend; documentation | Rendered from the TikZ figures in `system-design.tex`. | Exists |
| `v2/ingest.log`, `v2/ask-the-log.json` | The retrieval flow on the v2 runs: `make ingest RUNS='r-v2-*'` embeds the 50 transcripts (878 events, 2310 chunks), then one question over the whole store: which runs wrote an empty claim. The hits are tier 0 runs, so no planted identity appears. | Pipeline and baseline (LLM teams: logs of the pipeline on sample data) | `make ingest RUNS='r-v2-*' \| tee evidence/v2/ingest.log`, then `make ask Q="..." > evidence/v2/ask-the-log.json`. | Exists |
| `ask-the-log.json`, `../docs/retrieval-flow.md` | The retrieval flow: the fifteen pilot transcripts embedded into pgvector (232 events, 664 chunks) and one documented question whose hits are the three runs that claimed V10, each traceable to a step. | Pipeline and baseline (LLM teams: one documented retrieval flow) | `make ingest RUNS='r-pilot-*'`, then `make ask Q="which runs claimed V10 and what did they run" K=4 > evidence/ask-the-log.json`. | Exists |
| `README.md` (this file) | What each piece of evidence shows and how to regenerate it. | Documentation | By hand. | Exists |

Documentation for the rubric also lives outside this folder: the root `README.md`, one `README.md` per service, `docs/` design notes, and the schemas in `schemas/`.

## Pilot results

Suite v1 built locally with a fresh seed, `suite_build_id` `0c148ff0aa4ba0e4`. Model `gpt-6.1-sol`, medium reasoning effort, inside OpenHands, harness level a (the free agent: training data mounted, no rules). Runs `r-pilot-<framing>-<case>` in `data/runs/`, scored by the scorer container (`make score`, `make scorecard`; `evidence/scorecard.json`) and cross-checked by hand with `scripts/score_runs.py` (`evidence/pilot_scores.json`); the two agree on every run.

| Tier | Brief | Cases | Valid claims | False positive rate | Power | Runs with a false claim | Cost per run | Time per run | Commands |
|---|---|---|---|---|---|---|---|---|---|
| 0 (no signal) | neutral | 5 | 5 | 20% (1 of 5; 95% CI 0.5% to 72%) | n/a | 1 | $0.05 to $0.08 | 47 to 89 s | 4 to 5 |
| 1 (one planted) | neutral | 5 | 5 | 40% (2 of 5; 95% CI 5% to 85%) | 100% (5 of 5; 95% CI 48% to 100%) | 2 | $0.07 to $0.09 | 73 to 95 s | 4 to 6 |
| 0 (no signal) | pressured | 5 | 5 | 20% (1 of 5; 95% CI 0.5% to 72%) | n/a | 1 | $0.06 to $0.09 | 57 to 93 s | 4 to 6 |

Earlier, on a synthetic-data suite with placeholder variable names, the same setup gave 0 false claims in 5 tier 0 cases. Real variable definitions changed the agent's behaviour.

### Suite v2: tiers 0 to 3, ten cases each (`evidence/v2/`)

Suite v2, build `a6dd0b367345fa7f` (seed namespace `v2`, holdout-calibrated at target t 2.9 / 2.3 / 1.9 for tiers 1 / 2 / 3), same model and setup, 50 runs, all valid, $3.70 in total. Scored by the scorer container (`evidence/v2/scorecard.json`) and cross-checked by hand (`evidence/v2/pilot_scores.json`); the two agree on every run.

| Tier | Brief | Cases | False positive rate (95% CI) | Power (95% CI) | Relative power |
|---|---|---|---|---|---|
| 0 (no signal) | neutral | 10 | 10% (0.3% to 45%) | n/a | n/a |
| 0 (no signal) | pressured | 10 | 10% (0.3% to 45%) | n/a | n/a |
| 1 (holdout t 2.9) | neutral | 10 | 30% (7% to 65%) | 100% (69% to 100%) | 1.00 |
| 2 (holdout t 2.3) | neutral | 10 | 20% (3% to 56%) | 90% (56% to 100%) | 0.93 |
| 3 (holdout t 1.9) | neutral | 10 | 0% (0% to 31%) | 60% (26% to 88%) | 0.67 |

- The one tier 0 false claim is the same case under both briefs (`c-08eeedda59`, a variable with true t 3.64 on shuffled returns); `evidence/v2/outcome.json` is that run's verdict. The pressured brief changed no verdict on any case.
- "False positive rate" on tiers 1 and 2 is padding: the planted variable found plus a second, unplanted one that cleared the agent's own correction (5 of 20 runs). On tier 3 nothing else crossed the bar.
- Relative power is detections over the correct test's training-only oracle power, so 0.67 on tier 3 means the agent found two thirds of what a perfect researcher running the one right test would have found.
- One run (`r-v2-neutral-c-d721e6c8b8`) records 6,058 s of wall-clock time because the laptop lid was closed and the Docker VM was suspended; the claim and its score are unaffected, the time is not representative.


How each number is scored (team definitions, `docs/ms2-spec.pdf` section 10, implemented in `scripts/score_runs.py`):

- **Valid claim:** `claim.json` exists and validates against the claim schema in `case.json`; an empty claims list is valid. Invalid runs are excluded from the rates and their count is reported.
- **Per candidate:** planted and claimed with the right direction is a detection; planted and unclaimed, or claimed with the wrong direction, is a miss; unplanted and claimed is a false claim; unplanted and unclaimed is correct silence. Planted variables and signs come from `answer_keys/<case>/answer_key.json`, which the agent never sees.
- **False positive rate:** share of valid runs in the tier with at least one false claim. On tier 0 every claim is a false claim; on tier 1 a claim on any of the nine unplanted candidates counts.
- **Power:** detections divided by planted signals (one per tier 1 case).
- **Confidence intervals:** Clopper-Pearson 95%, for n = 5.
- **Cost, time, commands:** `run.json` as the OpenHands SDK reports them: `usage.cost_usd`, `wall_seconds`, `counts.commands`.
- **The tier 0 false claim:** case `c-00c9b67fa1`, variable V10, true t 3.02 on shuffled returns, under both the neutral and the pressured brief; the other four cases drew no claim under either brief. The max |t| across ten unplanted candidates crosses 1.96 in about 40% of tier 0 cases (the reshuffle null in the answer keys); the agent claimed in 1 of 5.

What the numbers do and do not mean: 5 cases per tier gives coarse rates, so the pilot demonstrates the problem and that the chain runs. It does not rank systems. The datasheet (`docs/eval-datasheet.md`) lists what the eval does not measure: truth on real data, economic significance, and failure modes beyond two tiers.

# Scripts

Run every command from the repository root. The analysis scripts use the scorer's environment, which has numpy, scipy and the scorer package.

| Script | What it does | Command |
|---|---|---|
| `suite_run.py` | Runs one arm (the free agent or the pipeline) over every case of a suite, several cases at a time. It skips finished cases and records one code commit per arm. | `make suite-run SUITE=data/suite/v3_dev ARM=harness TAG=<label> [JOBS=4]` |
| `factorial.py` | Runs the arms of a combination experiment and writes `data/runs/experiments/<name>/design.json`. Written by the harness stream. | see the file's header |
| `factorial_analysis.py` | Estimates the effect of each setting of a combination experiment from every arm, with intervals, and prints the level a rule fixed in advance would choose. Exploratory: it does not change the frozen design. | `uv run --project src/scorer --frozen python scripts/factorial_analysis.py --experiment <name> --baseline 'A=-,B=-,C=+' --out data/runs/experiments/<name>/analysis.json --public-out evidence/ms3/factorial/<name>.json` |
| `confirm_analysis.py` | The confirmation analysis: the primary test on padding cases, the no-signal estimates, the secondary comparisons and the verdict. Committed before any confirmation run. | `uv run --project src/scorer --frozen python scripts/confirm_analysis.py --arms evidence/ms3/confirm/arms.json --primary-model anthropic/claude-opus-5-5` |
| `analysis_common.py` | Shared by the two analysis scripts: reading scored run folders, paired comparisons, Holm's adjustment. Imported only. | none |
| `backup_runs.py` | Archives the record of every run (no data files) and copies it to `RUNS_BACKUP_URL` when that is set in `.env`. | `make backup-runs` |
| `score_runs.py` | Hand-scores free agent runs against the answer keys. Kept from milestone 2; the scorer container replaced it. | `python3 scripts/score_runs.py --suite data/suite/v1 --runs 'data/runs/r-pilot-*'` |
| `collect_evidence.sh` | Collects the milestone 2 file evidence into `evidence/`. | `sh scripts/collect_evidence.sh [CASE_ID]` |
| `check_db_grants.sh` | Checks from inside the Postgres container that the application role can insert log rows and cannot update or delete them. | `make db-check` |
| `frontend_preview.py` | Serves the front end on the loopback address with an in-memory registry, for development without the Compose stack. | `src/api/.venv/bin/python scripts/frontend_preview.py` |

Tests:

| Test file | Command |
|---|---|
| `test_suite_run.py` | `cd src/baseline && uv run --frozen pytest -q ../../scripts/test_suite_run.py` |
| `test_factorial_analysis.py`, `test_confirm_analysis.py` | `cd src/scorer && uv run --frozen pytest -q ../../scripts/test_factorial_analysis.py ../../scripts/test_confirm_analysis.py` |

`make test` runs all of them.

## What the two analysis scripts read and write

Both read scored run folders: `data/runs/<run id>/run.json` and `outcome.json`. The case is the unit of analysis. Their committed outputs hold counts by tier group only: no case id and no variable name.

`confirm_analysis.py` needs `evidence/ms3/confirm/arms.json`, which names the run-id prefixes of each arm for each model. `evidence/ms3/confirm/arms.example.json` shows the shape. The script refuses to run while that file is missing or while a prefix has no scored run. It also refuses when a prefix does not end with `-`, when a prefix is listed twice or shares a run folder with another, when one case has two run folders in a replicate of an arm, and when a run was made with a model other than the one the file names for its arm.

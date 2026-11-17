# Honest Alpha research workspace

The workspace at `/` implements upload → preparation → investigation → findings. It uses the existing FastAPI service, generator, baseline results and scorer schema. It has no JavaScript dependencies, external assets or frontend build step.

The [course and product fit review](MILESTONE_REVIEW.md) maps this frontend to the current milestone guidance, the TF's feedback, and remaining integration work. MS3 is the team's integration/deployment deadline; the full frontend/CI deliverable is MS4.

## What works

- CSV upload, optional dictionary/hypotheses, custom column mappings, actionable validation errors and duplicate-upload recovery. Changed research inputs for an existing CSV produce a conflict with a link to the saved dataset; they are never silently ignored.
- Prepared dataset summary: row count, candidate names, hypotheses and research/embargo/holdout split.
- Optional fresh exploratory runs, actual persisted progress, recoverable URLs, saved findings and usage.
- Findings distinguish agent-reported statistics from scorer-recomputed statistics and holdout verdicts. Missing validation, a failed check and a passed check remain different states.
- Searchable investigation history, recorded transcript excerpts, full transcript download, JSON export, local search with links to exact source events, and benchmark evaluation summaries. Open events and keyboard focus survive polling and completion; unreadable transcript lines are explicitly reported.
- A Test ledger using the existing counting-group API: shared counts and hurdles, repeats and rejected calls, separate interface self-tests, and links from run details. Missing ledger entries do not mean the exploratory agent performed no tests.
- Evaluation shows FPR/padding and power before and after holdout, with numerators/denominators, invalid and unscored coverage, distinct-case counts, suite/configuration and source investigations. Groups are split by prompt version and schema version as well as suite build, model, harness, brief and reasoning effort, so a changed prompt or claim format is its own group.
- Experiments: one card per paired comparison from `scorer compare`. Each card shows the settings of the baseline and the variant with the changed ones marked, the shared cases, and per tier the false positive rate and detection rate of each arm, the difference with its 95% interval, the McNemar p, and the p adjusted for the number of variants tried against that baseline. It reads the ledger `data/runs/comparisons.jsonl` and result files saved as `data/runs/comparisons/<baseline_key_id>-vs-<variant_key_id>.json` (the `--out` option of `scorer compare`).
- Pipeline tab on an investigation: for a run that saved `stages/*.json`, each step in order with what it is, the prompt it was given and the JSON it produced. The tab is hidden for runs with no stage files, which includes every exploratory run.
- Links in the sidebar to the earlier pages (test suite scorecards, log and search, New job), each of which links back to the workspace.
- Responsive layouts, visible keyboard focus, arrow-key tabs and reduced-motion support.

The initial example is the preserved result in `evidence/v2`, clearly marked as recorded: a benchmark false claim that failed holdout. A second example, a proposed earnings-yield finding, is seeded only when `docs/demo/recorded/rehearsal-2026-10-21` is present (it lives on the demo branch). A completed exploratory run is not a scientifically validated predictor.

## Run locally

Use the repository's existing API Python environment, which includes the generator. From the repository root:

```bash
src/api/.venv/bin/python scripts/frontend_preview.py
```

Open `http://127.0.0.1:18770`. Uploads and recorded results work without credentials; Start investigation is visibly unavailable. To enable fresh runs using an already configured baseline environment:

```bash
src/api/.venv/bin/python scripts/frontend_preview.py \
  --agent-python "$PWD/src/baseline/.venv/bin/python" \
  --config .env \
  --secrets-file ../secrets/honest-alpha.env
```

For an isolated worktree, these interpreter/config paths may point to the original checkout's existing environments. The code executed is still this checkout's code. No environment or dependency files are changed by this frontend.

Model settings come from the existing config; the API key comes from `LLM_API_KEY`, `OPENAI_API_KEY`, or the specified private secrets file. Keys stay out of browser responses and saved frontend configuration. Each fresh run uses the existing baseline's tools and model, with an eight-minute cap and 40 iterations. Its usage is shown in Run details.

Preview storage defaults to ignored `data/frontend-preview/`; override with `--data-dir`. `--empty` omits recorded examples. The preview restores prepared datasets from manifests and indexes completed transcripts with local word-overlap embeddings on restart. Fresh completed runs are also indexed. Dataset display names are browser-local conveniences; the content hash and case ID remain the server identifiers.

The preview is one process bound to loopback. Its Host and Origin checks reject requests from unrelated browser sites. It launches a trusted local agent with shell access; it is not a sandbox, a cloud worker, or a production queue. A lock serializes launches, and durable `launch.json` receipts deduplicate request IDs. If the server is interrupted while a child might still run, new launches are refused until that process and receipt are investigated. Stopping the web server does not cancel its child automatically. Launcher errors are saved in `launch.json`, separately from the model’s original `run.json`. The UI and list use the launcher error for execution status while export retains both producers’ records.

## Backend integration

The ordinary `create_app()` still supports uploads and viewing existing records. An optional `launcher` supplied to `create_app(..., launcher=...)` enables `POST /runs`; the local adapter implements it using the existing `baseline.run_case` CLI. The frontend sends only a registered `dataset_hash` and stable `request_id`, then reads `/runs/{id}` and `/runs/{id}/activity` until completion. See [API endpoints](../../src/api/README.md).

The controlled pipeline needs its real queue/launcher, stage status and final records connected here. Preparing several hypothesis/dictionary configurations of the same CSV also needs dataset versioning; the current CSV-hash contract rejects those conflicts and preserves the existing preparation. Before enabling a controlled mode, update the capability metadata and stage presentation to reflect that implementation. Hypothesis, design, audit and robustness stages are not simulated by this frontend. Counted-test enforcement, automatic user-dataset holdout evaluation, cloud deployment and multi-user authentication remain outside this local adapter.

## Focused verification, 10 November 2026

Chrome Work-profile walkthrough used the real generator and one fresh model run:

1. Selected the committed synthetic sample with its dictionary and hypotheses. Preparation accepted 14,400 rows, five candidates, three hypotheses and the 66/1/29-month split.
2. Started `r-e866ba0bbab1` through the button. Actual progress and agent activity appeared. It completed in 113.4 seconds, recorded cost $0.1053054, one schema-valid V3 claim, reported t = 4.6866719023. No holdout outcome was written; the UI shows “Not holdout-validated.” This establishes the product flow. It says nothing about predictive validity.
3. Uploaded an invalid CSV and observed the missing-column error. Replacing it with the sample reopened the existing dataset. Restarting the preview restored the same prepared dataset and completed run.
4. Downloaded the result through Export record and compared its run and claim to the saved original JSON; they matched, and outcome remained null. The full transcript download also matched the original JSONL bytes.
5. Searched for earnings yield and retrieved the fresh run’s source events; checked the benchmark’s evaluation-to-investigation link and failed-holdout display. A nonexistent history search showed the empty state, and clearing it restored the records. Arrow-key tabs selected the research record.
6. Inspected desktop findings and 390 × 844 mobile upload/findings views. Document width equaled viewport width, with no horizontal page overflow. The final browser console had no errors or warnings.

Local evidence is under `data/frontend-preview/runs/r-e866ba0bbab1/`; browser verification artifacts are under `data/frontend-preview/verification/`. These paths are ignored and are not part of the committed source.

The three focused cases in `src/api/tests/test_workspace.py` cover unavailable/unknown launch rejection, duplicate requests and ambiguous restart recovery, and activity/export fidelity including missing versus failed holdout validation. The launch test defers only the model thread so it can check the real API and durable receipt without a second paid run. The API environment emits an existing Starlette/httpx deprecation warning.

```bash
PYTHONPATH=src/api:src/generator src/api/.venv/bin/python -m pytest -q src/api/tests/test_workspace.py
node --check src/api/api/static/workspace.js
```

Verification is scoped to the local preview and new contract. The broad `make check` integration gate, Docker/Postgres, cloud operation and controlled-pipeline research quality were not exercised by this frontend pass.

## Adversarial review, 10 November 2026

Established defects and fixes:

- The same CSV uploaded with zero hypotheses returned the original three-hypothesis preparation (HTTP 200). The API now compares supporting inputs and resolved column roles, returns HTTP 409 for conflicts, and keeps every original file unchanged. Dictionary comparison is byte-exact; hypotheses compare as parsed lists. The browser offers “Review existing dataset.”
- Replacing the sample CSV retained hidden sample attachments. Replacement now clears supporting files and mappings with an explanation. Sample loading installs all three files together, and forms are disabled during submission.
- An asynchronous upload read its name from whichever form existed when the response arrived; sample-loading callbacks could also affect a later page. Inputs are now captured before the request, and responses act only on the originating view. Browser checks used a separate fixture server with four-second response delays: a new form kept its name and empty selection, and a completed upload appeared under its captured name without pulling the user away from Research records.
- Polling replaced event content and collapsed the event being read. Activity now updates existing event elements. A synthetic two-event run verified expanded state and keyboard focus through new activity and the running-to-done transition. This fixture performed no model calls.
- A nonzero process exit after a final report overwrote usage, duration and report validity. The original report now stays byte-for-byte intact, and process failure is recorded separately. A focused injected-process check verified the exported original report and the failed execution status together.
- A damaged completed transcript prevented preview startup, and activity silently skipped malformed lines. Startup now retains readable records, activity reports unreadable lines, and raw downloads preserve all bytes. A 205-event fixture verified the 200-event window and a direct link back to event 1, plus three damaged lines.
- An arbitrary recorded benchmark was labelled “no planted signal” based on its case-ID shape. Titles now use the scorer’s tier when available and use a neutral title otherwise.

New focused checks: `src/api/tests/test_workspace_failures.py` (changed research inputs, failure-after-report, corrupted records and unrelated browser-origin/Host rejection). The affected existing activity/export and duplicate-launch checks also passed. Browser verification used Chrome Work; fixtures and screenshots stay under ignored `data/frontend-preview/verification/` and `data/frontend-adversarial/`. No additional paid model run or broad regression campaign was needed.

## Course-fit verification, 10 November 2026

The [course review](MILESTONE_REVIEW.md) led to the Test ledger, expanded Evaluation, clearer user/value copy, and corrected ownership/status documentation. Only frontend presentation and documentation changed in this pass; existing API grouping and statistics remain unchanged.

Chrome Work checks used the actual saved failed-holdout example plus a separate fixture server backed by the real `/evaluation` and `/log` handlers. Five synthetic runs on three distinct cases established that repeated runs retain their weight, one unscored run stays outside the rates, one invalid report is shown separately, and power can fall from 50% (1/2) to 0% (0/2). The ledger displayed four calls as three counted tests, with repeats/rejections adding nothing and the final hurdle at 2.394. A separate self-test with missing statistics showed an unavailable hurdle check. A rejected-request string containing `<script>` displayed as literal text.

Source investigation navigation and the run-details → filtered-ledger empty state worked on the actual saved example. At 390 × 844, both pages kept document width at 390 pixels; wide tables scroll within their own focusable regions. The viewport was restored, browser consoles had no warnings/errors, and the fixture server was stopped. JavaScript syntax and diff whitespace checks passed. No additional model call, deployment or broad regression run was needed.

Ignored evidence: `data/frontend-preview/verification/course_fit_server.py`, `course-fit-ledger-fixture.jpg`, `course-fit-evaluation-mobile.jpg`, and `course-fit-evaluation-desktop.jpg`. The desktop evaluation screenshot shows one recorded case only. The project's full evaluation history is larger.

# Quickstart

This page takes you from a checkout of the repository to a finished investigation on the local stack. The stack needs no API keys, because a deterministic stub stands in for the language model.

## Before you start

You need Docker with Compose v2, `make` and a checkout of the repository. You do not need a `.env` file, a model key or a data download.

The stub gives fixed answers. It proposes the first candidates as hypotheses, plans the default test for each, keeps every result the audit asks about and requests the two half-sample checks. Data preparation, the statistical tests, the MCP calls and the ledger are real. A run on this stack shows how the system behaves. It is no evidence of how well a model performs. To use a live model, see the overlay in [Run it locally](run-locally.html).

## 1. Start the stack

```bash
make ms4-up
```

This applies the database upgrade in `db/04-holdout-results.sql`, then builds and starts the services in `compose.ms4.yaml`. The command returns when they are healthy.

| Service | What it does | Address on your machine |
|---|---|---|
| `postgres` | Holds the ledger and the registry | `127.0.0.1:15432` |
| `api` | Serves the web app and the HTTP API | `http://127.0.0.1:18770` |
| `test-interface` | Runs and counts every test | None. Other containers reach it on the compose network. |
| `worker` | Runs the pipeline with the stub | None |

Set `MS4_PORT` or `MS4_DB_PORT` to change the two ports.

## 2. Open the workspace

Open `http://127.0.0.1:18770/workspace.html`. You see the heading "Evidence before conviction." The root address `http://127.0.0.1:18770` shows the landing page, which links to the workspace.

This stack sets no `WRITE_ACCESS_TOKEN`, so the workspace does not ask for an access code.

## 3. Get the sample dataset

The stack serves a synthetic sample: 150 firms over 96 months, with five candidate predictors, one control and the next-month return `ret_next`. The files are `panel.csv`, `dictionary.csv` and `hypotheses.yaml`, from `src/generator/examples/user_upload/` in the repository.

In the workspace, select **New investigation**, then **Use synthetic data**. The form loads all three files and shows "Synthetic sample selected with its dictionary and hypotheses."

To download the files instead:

```bash
curl -O http://127.0.0.1:18770/sample/panel.csv
curl -O http://127.0.0.1:18770/sample/dictionary.csv
curl -O http://127.0.0.1:18770/sample/hypotheses.yaml
```

## 4. Upload it

Select **Prepare dataset**. The server checks the panel, splits the months and opens the dataset page. Under "Data preparation" you see the number of observations, candidate predictors and supplied hypotheses. The bar under "Research and reserved months" shows the research months, the gap and the held-back months. "Predictor dictionary" lists the identifier each predictor gets, such as `V1`.

You can also upload from the command line:

```bash
curl -sS -X POST http://127.0.0.1:18770/datasets \
  -F data=@panel.csv \
  -F dictionary=@dictionary.csv \
  -F hypotheses=@hypotheses.yaml
```

The reply includes the `dataset_hash`. The dataset then appears under **Datasets** in the workspace.

## 5. Start an investigation

On the dataset page, the panel "Investigate this dataset" shows the method "Controlled pipeline" and the model "Deterministic demo (no LLM)". Select **Start investigation**. The address changes to `#run/<run_id>`.

## 6. Watch the stages

While the worker runs, the page shows "Investigation in progress" and refreshes every three seconds. You can leave and return. The status badge reads "Investigating" and then "Completed".

- **Activity** lists the recorded events as the run writes them.
- **Evidence trail** appears once the run has saved stage files. It shows "What happened to each candidate", then one entry per saved file: Run parameters, Prompts, Hypothesis, Design, Results, Audit, Robustness, Conditional and Evidence summary. Open an entry to read the prompt it was given and the JSON it produced.

## 7. Read the findings

The **Findings** tab lists the retained candidates. Select one to see its direction, the "Research rationale", the "Reported research t" and the test specification. The badge reads "Holdout not confirmed" until you run the held-back check.

On the right, "Account for the search" gives the number of counted tests in the counting group and the bar that was applied, labelled "Research hurdle". **Inspect the test ledger** opens every recorded call. **Export record** downloads the whole record as JSON.

## 8. Run the held-back check

The held-back check needs `ENABLE_HOLDOUT` set to `1` on the `api` service. `compose.ms4.yaml` sets it. Without it, the panel reads "Holdout status unavailable".

In the panel "Ready for an independent check", select **Freeze findings and evaluate holdout** and confirm. The panel changes to "Validation complete". Open "Inspect reserved-data results and frozen receipt" to see each finding's t-statistic on the held-back months and its result: Passed, Did not pass or Inconclusive.

The check runs once and cannot be undone. It closes the counting group, so this stack will refuse any new investigation on the sample, including a re-upload of the same returns. Read [The held-back check](held-back-check.html) before you run it on your own data.

## 9. Stop the stack

```bash
make ms4-down
```

This stops the services and keeps your uploads, investigations and ledger in Docker volumes. `make ms4-up` brings them back. To delete the volumes and start empty, run `docker compose -f compose.ms4.yaml down -v`.

## Next

- [How it works](how-it-works.html)
- [Run it locally](run-locally.html)
- [Prepare your data](data.html)

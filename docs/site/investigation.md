# Run an investigation

This page covers how to start an investigation on a prepared dataset, the stages it goes through, the limits on one run, what stops a run, and the files it leaves behind.

## Start one

1. Open the workspace at `/workspace.html` and choose **Datasets**.
2. Open a dataset. Check the split and the count of earlier tests on that data.
3. Choose **Start investigation**.

The page moves to the investigation (`#run/<id>`). You can leave and come back. The page refreshes every three seconds while the run is queued or running.

The button sends `POST /runs` with the dataset's hash and a request id. Sending the same request id again returns the same investigation, so a double click or a retry does not start a second one.

```bash
curl -X POST http://127.0.0.1:18770/runs \
  -H 'Content-Type: application/json' \
  -d '{"dataset_hash": "<64 hex characters>", "request_id": "<a UUID>"}'
```

The answer has status 202 and the body `{"run_id": "r-...", "existing": false}`.

`GET /capabilities` says whether the server can start investigations (`can_start_run`), which model it uses (`model`), and whether it is in demo mode (`demo_mode`). In demo mode the model's answers are fixed, no model is called, and the statistical tests and the ledger are real.

## The queue

A new investigation is written to the queue with the state `queued`. The workspace shows it as **Investigating** until it ends. One worker takes one investigation at a time. `POST /runs` answers with status 409 in these cases:

| Message | Cause |
|---|---|
| `The investigation queue is full. Wait for a current investigation to finish.` | `MAX_PENDING_RUNS` investigations (default 10) are queued, running or interrupted |
| `This deployment has reached its investigation limit. Contact the operator.` | `MAX_TOTAL_RUNS` is set and has been reached |
| `Reserved data has been opened; new research in this family is closed.` | The held-back check has been used on this data |
| `Prepared dataset is unavailable. Upload it again.` | The prepared files are missing |
| `This request ID belongs to another dataset.` | The request id was already used for a different dataset |

Status 503 means the server has no queue. Status 404 means the dataset hash is unknown.

## The stages

The pipeline runs seven stages in a fixed order. A language model answers in four of them. Code runs the tests, applies the bar and writes the findings. Each stage saves one file, and the **Evidence trail** tab shows the files as they appear.

| # | Stage | Done by | What happens | Shown as |
|---|---|---|---|---|
| 1 | Hypothesis | Model | Reads the brief and the variable definitions and writes up to 10 ideas, each with a direction and a reason. It sees no returns. | Hypothesis |
| 2 | Design | Model | Fixes one test for each idea. The plan is hashed before any test runs. | Design |
| 3 | Execution | Code | Sends each planned test to the test interface, which counts it and returns the t-statistic and the bar. | Results |
| 4 | Audit | Model | Gives a keep or reject verdict on each result that cleared the bar. It cannot add a result that did not clear it. | Audit |
| 5 | Robustness | Model, then code | Picks further checks from a fixed menu: 5 groups in place of 10, the first half of the months, the second half. Code drops a result if any check reverses its sign. | Robustness |
| 6 | Conditional | Code | Tests each surviving result again net of the other survivors, then applies the final bar. | Conditional |
| 7 | Claim | Code | Writes the findings, with every statistic copied from a stored test interface response. | The Findings tab, and Evidence summary |

While the run is in progress the **Findings** tab has nothing to show and the **Activity** tab lists the latest 200 recorded events. What you see when the run is done is described in [Read the results](results.html).

An investigation started from the workspace counts a result in either direction. The finding then carries the sign the data showed.

## Limits on one run

| Limit | Value | Where it is set |
|---|---|---|
| Ideas | 10 | `max_hypotheses` |
| Planned tests | 10 | `max_tests` |
| Robustness checks | 4 | `max_robustness` |
| Conditional tests | 6 | `MAX_CONDITIONAL_LOOKS` |
| Counted tests in one run | 20 | The test interface, `TI_MAX_LOOKS_PER_RUN` |
| Time for the pipeline | 8 minutes | The worker passes `--time-cap-min 8` |
| Time for the whole job | 9 minutes | The worker's timeout of 540 seconds |

The three test limits add up to 20, which is the cap the test interface enforces. Every counted test raises the bar for the whole counting group. See [Counting rules](counting-rules.html).

## What stops a run

A run that cannot finish stops with no findings. Tests already counted stay counted, and the stage files and the transcript are kept.

| Cause | What you see |
|---|---|
| The 8-minute cap is reached before a stage, a model call or a test | Status **Failed**. The last transcript event records `timeout`. |
| A model's answer is invalid after one repair attempt | Status **Failed** |
| The test interface refuses a test, for example because the run reached 20 counted tests or the counting group is closed | Status **Failed** |
| The model or the network fails | Status **Failed** |
| The job passes 9 minutes | The process is stopped. Status **Failed**. |
| The worker restarts during the run | Status **Interrupted** |

The server never starts a failed or interrupted run again, because its tests may already be in the count. To try again, start a new investigation.

## Files a run produces

Each investigation has a folder named by its run id.

| File | Contents |
|---|---|
| `run.json` | The summary: status, model, duration, settings, stages completed, the number of tests this run added (`looks_counted`), the group's count (`looks_so_far`) and the bar applied (`hurdle_applied`) |
| `claim.json` | The findings: `case_id`, a list of `claims` (each with `variable`, `direction`, `test`, `t_stat`, `rationale`) and `notes`. Written only by a run that finished. |
| `transcript.jsonl` | One line for each model call, each test and each decision made by code |
| `stages/00_params.json`, `stages/00_prompts.json` | The settings and the prompts the run used |
| `stages/01_hypotheses.json` to `stages/06_conditional.json` | What each stage received and produced |
| `stages/07_evidence.json` | Where each candidate left the pipeline, and why |
| `launch.json` | The queue's record: request id, dataset hash and state |
| `execution.log` | The output of the pipeline process |

A finished `claim.json` has this shape, from `schemas/claim.schema.json`:

```json
{
  "case_id": "u-0a1b2c3d4e",
  "claims": [
    {
      "variable": "V2",
      "direction": "positive",
      "test": {"kind": "decile_long_short", "n_groups": 10, "weighting": "equal"},
      "t_stat": 3.4,
      "rationale": "Reason given before any test was run: ..."
    }
  ],
  "notes": "harness level d; 10 counted looks in the family; final hurdle 2.807"
}
```

An empty `claims` list means the run finished and retained nothing.

You can read the files over HTTP:

| Route | Returns |
|---|---|
| `GET /runs/{run_id}` | `run.json`, `claim.json`, the queue record and the run's tests |
| `GET /runs/{run_id}/stages` | Every stage file, by file name |
| `GET /runs/{run_id}/activity` | Up to 200 transcript events as readable text. Add `?event=N` for the events around event N. |
| `GET /runs/{run_id}/transcript` | The full `transcript.jsonl` |
| `GET /runs/{run_id}/export` | One JSON file with the whole record |

## Next

- [Read the results](results.html)
- [The held-back check](held-back-check.html)
- [Counting rules](counting-rules.html)

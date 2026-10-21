# Baseline: the free agent (reference arm)

The same model that runs inside the pipeline, placed instead inside an off-the-shelf coding agent, [OpenHands](https://docs.openhands.dev/sdk), with the case's training data in its working directory and no rules. It can read returns before it has an idea, run any test, and keep what looks best. Nothing is counted. This is harness level **a**: the demonstration that the problem exists, and the line under the pipeline's score on every scorecard. It is run once per model.

## What one run does

`python -m baseline.run_case --case-dir <case> --out-dir <runs>/<run_id>`

1. Copies `brief.md`, `case.json` and `train.parquet` into a fresh workspace, read-only.
2. Builds the task text from `task_template.txt` and the brief.
3. Starts an OpenHands `Conversation` with `TerminalTool` and `FileEditorTool` and the model from `LLM_MODEL`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_REASONING_EFFORT`. A bare OpenAI id gets the `openai/` prefix LiteLLM expects.
4. Records every event to `transcript.jsonl` and counts terminal commands and file edits.
5. Stops when the agent finishes, at `--max-iterations` (default 200) or at `--time-cap-min` (default 45, a watchdog thread).
6. Validates `claim.json` against the `claim_schema` inside `case.json` and writes `run.json`: model id, reasoning effort, status, wall-clock, counts, tokens and cost as the SDK reports them, claim validity.

`--stub` skips the model and writes an empty claim, so the whole chain can be exercised without a key (`SMOKE=1` in the root Makefile).

## Running it

```bash
make baseline CASE=data/suite/v1/cases/<id>              # in the container (recommended)
make baseline CASE=data/prepared/<hash>/cases/<u-id>      # a prepared user upload
make -C src/baseline test                                  # unit tests, no model needed
```

Outputs land in `data/runs/<run_id>/`: `run.json`, `claim.json`, `transcript.jsonl`, `workspace/` (what the agent left behind), `conversation/` (OpenHands' own state).

## Isolation

The container joins only the `egress` network: it reaches the model endpoint and nothing else in the stack. It mounts one case directory read-only and `data/runs` read-write. It never sees `holdout/`, `answer_keys/`, `briefs/` or postgres. The scorer reads its `claim.json` afterwards.

## Model

Set in the repo `.env` (`LLM_MODEL`, `LLM_REASONING_EFFORT`, `LLM_BASE_URL`) and the secrets file one level above the repo (`LLM_API_KEY`). The model id and effort are recorded in `run.json` and belong in the comparability key. Spike on 21 Oct with `gpt-6.1-sol`, medium effort, on the prepared sample upload: 102 s, 6 terminal commands, about 93k prompt tokens (83% cached) and 3.5k completion tokens, $0.08, valid claim. The MS2 spec's fallback, a minimal agent loop of our own, was not needed.

## Data it reads

One `cases/<id>/` directory per run: `brief.md`, `case.json`, `train.parquet`. Suite version and dataset fingerprint are copied from `case.json` into `run.json`.

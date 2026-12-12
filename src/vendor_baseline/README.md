# Vendor-harness baselines: Claude Code and Codex CLI

A second and a third reference arm beside the free agent (`src/baseline`, OpenHands). Each runs a
vendor's own agent harness on one case with no rules of ours. The question they answer: does the
free agent's behaviour depend on OpenHands, or does a vendor's own harness behave the same way?

Each vendor harness runs only its own vendor's models: Claude Code with Claude Opus 5.5 and Claude
Haiku 5.5, Codex CLI with gpt-6.1-sol.

## What one run does

`run_case.py` follows the free agent's contract step for step:

1. Copies `brief.md`, `case.json` and `train.parquet` into a fresh workspace, read-only.
2. Builds the task text from the free agent's own `task_template.txt` and the brief. The text is
   identical to the one OpenHands was given.
3. Starts the agent without a person at the keyboard, with its terminal and file tools only.
4. Writes every event of the agent's own stream to `transcript.jsonl`.
5. Validates `claim.json` against the schema in `case.json` and writes `run.json`.

Switched off, so the arm matches what OpenHands had: web search, memory from earlier sessions,
project instruction files, user settings, plugins and MCP servers. The agent gets an empty home.

`run.json` records `agent`, `agent_version` and a `prompt_version` that starts with the agent's
name, so a vendor-harness arm never shares a comparability key with an OpenHands arm.

## Isolation

The image is built on the free agent's image, so the Python data libraries are the same. The
container mounts one case read-only and its own run folder, and joins the `egress` network only.
It never sees the holdout, the answer keys, the briefs folder, Postgres or another run. Only the
one sign-in the agent needs is passed in.

## Sign-in

- **Claude Code:** `CLAUDE_CODE_OAUTH_TOKEN` in `../secrets/honest-alpha.env` (made with
  `claude setup-token`), or `ANTHROPIC_API_KEY`.
- **Codex CLI:** the sign-in file from `codex login`, mounted read-only and copied into a private
  folder inside the container.

On a subscription Codex reports tokens and no cost, so `usage.cost_usd` is empty for those runs.

## Running it

```bash
docker build -t honest-alpha-vendor:latest src/vendor_baseline      # needs honest-alpha-baseline:latest
L='src/vendor_baseline/launch.sh {arm} {case} {run_id} {framing} {commit}'
LLM_MODEL=gpt-6.1-sol python3 scripts/suite_run.py --suite data/suite/v3_dev --arm codex --tag gpt61 --launcher "$L"
LLM_MODEL=anthropic/claude-opus-5-5 python3 scripts/suite_run.py --suite data/suite/v3_dev --arm claudecode --tag opus55 --launcher "$L"
# the rules in the prompt: add --framing disciplined
cd src/baseline && uv run --frozen pytest -q ../vendor_baseline/tests
```

Score the runs with `make score` as for any other arm.

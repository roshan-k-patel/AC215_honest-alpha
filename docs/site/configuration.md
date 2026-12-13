# Configuration

Every setting is an environment variable read by one service at start. This page lists them by service, with the default each one has in the code.

## Where settings are set

| Stack | Where the values come from |
|---|---|
| No-keys stack (`make ms4-up`) | Written in `compose.ms4.yaml`. Only the two host ports and `GIT_COMMIT` are read from your shell. |
| Development stack (`make up`) | `.env` in the repository for settings, `../secrets/honest-alpha.env` for secrets. |
| Kubernetes | Written into the manifests by `deploy/kubernetes/render.py`. Secrets come from Kubernetes Secrets. |

A default in the tables below is the value the service uses when the variable is unset. A stack can set a different value. The [Deploy](deploy.html) page lists the queue limits and the mode the Kubernetes manifests set. `deploy/kubernetes/render.py` holds the full list.

## API

Read in `src/api/api/config.py`.

| Setting | What it does | Default |
|---|---|---|
| `DATABASE_URL` | Postgres URL for the application role. When unset, the registry lives in memory, which is meant for tests. | unset |
| `DATA_DIR` | Folder that holds `uploads/`, `prepared/` and `runs/`. | `/data` |
| `RUNS_DIR` | Folder to read and write run folders in place of `DATA_DIR/runs`. | unset |
| `SPECS_DIR` | Folder with the preparation spec and brief template. | `/specs` |
| `SCHEMAS_DIR` | Folder with the JSON schemas. | `/schemas` |
| `SAMPLE_DIR` | Folder with the sample dataset the workspace offers. | unset (no sample) |
| `TEAM_ID` | Part of the counting group id for uploaded datasets. | `team-honest-alpha` |
| `GIT_COMMIT` | Code commit shown by `/health` and recorded with each held-back check. | unset |
| `ENABLE_RUN_QUEUE` | `1` lets `POST /runs` queue investigations for the worker. | off |
| `ENABLE_HOLDOUT` | `1` turns on the held-back check. | off |
| `HARNESS_DEMO` | `1` queues investigations with the stub model. Any other value queues them with `LLM_MODEL`. | `1` |
| `LLM_MODEL` | Model id pinned to each queued investigation when demo mode is off. The queue refuses to start without it in that case. | unset |
| `LLM_REASONING_EFFORT` | Shown by `/health`. | unset |
| `MAX_PENDING_RUNS` | Most investigations that may be pending at once. Runs in state `queued`, `running` or `uncertain` count as pending. | `10` |
| `MAX_TOTAL_RUNS` | Most investigations the install accepts over its lifetime. `0` means no limit. | `0` |
| `WRITE_ACCESS_TOKEN` | When set, every request that is not GET, HEAD or OPTIONS needs `Authorization: Bearer <token>`. | unset (writes are open) |
| `LLM_API_KEY`, `LLM_BASE_URL` | Key and base URL for the embedding model used by log search. Without a key, search uses a built-in hash-based embedding. | unset |
| `EMBED_MODEL` | Embedding model for log search. | `text-embedding-3-small` |
| `PORT` | Port the API listens on. | `8000` |

Four more settings apply only when the API runs without a database.

| Setting | What it does | Default |
|---|---|---|
| `RESTORE_FROM_DISK` | `1`, `true` or `yes` rebuilds the registry and the search index from the files under `DATA_DIR` at start. | off |
| `SEED_RUNS_DIR` | Recorded runs copied into the runs folder once, when that folder is empty. | unset |
| `RESTORE_REFRESH_SECONDS` | How often a dataset listing rescans the disk. | `15` |
| `RESTORE_INDEX_DIR` | Index only the runs under this folder at start. | unset (every run) |

## Test interface

Read in `src/test_interface/test_interface/config.py` and `mcp_server.py`. The service listens on port 8001.

| Setting | What it does | Default |
|---|---|---|
| `DATABASE_URL` | Postgres URL for the application role. When unset, the ledger lives in memory, which is meant for tests. | unset |
| `CASE_ROOTS` | Folders searched for datasets, separated by colons. | `/cases:/prepared` |
| `SCHEMAS_DIR` | Folder with the JSON schemas. | `/schemas` |
| `TEAM_ID` | Part of the counting group id for uploaded datasets. Must match the API's value. | `team-honest-alpha` |
| `GIT_COMMIT` | Code commit recorded in each ledger row. | unset |
| `TI_ALPHA` | Error rate the bar protects across a counting group. | `0.05` |
| `TI_MAX_LOOKS_PER_RUN` | Most counted tests one run may make. A request that would pass the cap is rejected and is not counted. | `20` |
| `TI_HOLDOUT_CAP` | Limit reported by `/health` and by the counting group status as `holdout_cap`. | `3` |
| `TI_MCP_TOKEN` | Token every `/mcp` request must carry. At least 24 characters. | unset |
| `TI_MCP_OPEN` | `1` serves `/mcp` with no token. For a service only a private network can reach. | off |
| `TI_MCP_ONLY` | `1` serves `/mcp` and `/health` and nothing else. Needs `TI_MCP_TOKEN`. | off |
| `TI_MCP_RUN_ID`, `TI_MCP_CASE_ID` | Fix the run id or dataset id for every MCP call. A fixed field leaves the tool's input schema. | unset |
| `TI_MCP_ALLOWED_HOSTS` | Extra `Host` header values the MCP endpoint accepts, separated by commas. | unset |

Four counting parameters are fixed in the code and have no environment variable: the bar is two-sided, `n_groups` must be between 2 and 20, and a t-statistic needs at least 2 months.

## The pipeline

Read in `src/harness/harness/config.py` and `run_case.py`.

| Setting | What it does | Default |
|---|---|---|
| `HARNESS_MAX_HYPOTHESES` | Most ideas the model may propose in one run. | `10` |
| `HARNESS_MAX_TESTS` | Most first-round tests in one run. | `10` |
| `HARNESS_MAX_ROBUSTNESS` | Most robustness tests in one run. | `4` |
| `HARNESS_NET_OF_CLAIMS` | `1` adds a stage that tests each surviving result net of the others. It may add up to 6 counted tests. | off |
| `HARNESS_DIRECTION_RULE` | `pre_registered`: a result counts only in the direction the idea stated. `two_sided`: it counts in either direction. | `pre_registered` |
| `HARNESS_AUDIT_VIEW` | `full`: the audit step sees every test of the run. `count`: it sees the survivors and the count. | `full` |
| `HARNESS_HYPOTHESIS_REASON` | `0` removes the `reason` field from each idea. | on |
| `HARNESS_MAX_OUTPUT_TOKENS` | Output token limit per model call. | unset (provider default) |
| `HARNESS_TIME_CAP_MIN` | Time limit for one run, in minutes. | `20` |
| `HARNESS_PROMPTS_DIR` | Folder with the role prompts. | the built-in prompts |
| `SCHEMAS_DIR` | Folder with the JSON schemas. | the repository's `schemas/` |
| `TEST_INTERFACE_URL` | Address of the test interface. | `http://test_interface:8001` |
| `TEST_INTERFACE_TRANSPORT` | `rest` or `mcp`. | `rest` |
| `TI_MCP_TOKEN` | Token the pipeline sends when the transport is `mcp`. | unset |
| `GIT_COMMIT` | Code commit recorded in `run.json`. | unset |

The pipeline refuses to start when `HARNESS_MAX_TESTS` plus `HARNESS_MAX_ROBUSTNESS`, plus 6 when `HARNESS_NET_OF_CLAIMS` is on, is more than 20.

### Model access

| Setting | What it does | Default |
|---|---|---|
| `LLM_MODEL` | Model id. Required unless the stub is used. An id with no provider prefix is treated as an OpenAI model. | unset |
| `LLM_API_KEY` | Key for every model that is not an `anthropic/` model. | unset |
| `LLM_BASE_URL` | Base URL for an OpenAI-compatible provider. | unset (provider default) |
| `ANTHROPIC_API_KEY` | Key used when `LLM_MODEL` starts with `anthropic/`. | unset |
| `LLM_REASONING_EFFORT` | Reasoning effort, for models that take one. Recorded with the model id. | unset |
| `HARNESS_DROP_REASONING_EFFORT` | Any value stops the pipeline from sending a reasoning effort. | unset |

## The worker

The worker (`src/harness/harness/worker.py`) runs queued investigations one at a time. It reads one setting of its own and passes its environment to the pipeline.

| Setting | What it does | Default |
|---|---|---|
| `RUNS_DIR` | Folder it watches for queued investigations. | `/runs` |

The worker starts every queued run with fixed options that override the pipeline settings above: a time cap of 8 minutes, the net-of-claims stage on, and the `two_sided` direction rule. It stops a run after 540 seconds. In demo mode it uses the stub. Otherwise it uses the model id recorded when the run was queued. `HARNESS_NET_OF_CLAIMS`, `HARNESS_DIRECTION_RULE` and `HARNESS_TIME_CAP_MIN` therefore have no effect on queued runs.

## Database and ports

These are read by Compose.

| Setting | Stack | What it does | Default |
|---|---|---|---|
| `POSTGRES_USER` | Development | Database superuser name. | `honest` |
| `POSTGRES_DB` | Development | Database name. | `honest_alpha` |
| `POSTGRES_PASSWORD` | Development | Superuser password. Secret, required. | none |
| `APP_DB_USER` | Development | Application role name. | `app` |
| `APP_DB_PASSWORD` | Development | Application role password. Secret, required. | none |
| `POSTGRES_PORT` | Development | Host port for Postgres. | `5432` |
| `API_PORT` | Development | Host port for the API. | `8000` |
| `TI_PORT` | Development | Host port for the test interface. | `8001` |
| `SUITE_VERSION` | Development | Which benchmark suite folder under `data/suite/` the test interface mounts. | `v1` (`.env.example` sets `v3_dev`) |
| `MS4_PORT` | No-keys | Host port for the API. | `18770` |
| `MS4_DB_PORT` | No-keys | Host port for Postgres. | `15432` |

The role name and password are applied when the database volume is first created. Changing them later in the settings does not change an existing database.

## Settings that change what the count means

Whether a result passes depends on the bar, and the bar depends on the count. The settings below change one or the other, so two results are comparable only when these settings match.

| Setting | Effect |
|---|---|
| `TI_ALPHA` | The bar for `k` counted tests is the normal quantile at `1 - alpha / (2k)`. At the default it is 1.96 for one test, 2.81 for 10 and 3.02 for 20. A larger alpha lowers the bar. |
| `TI_MAX_LOOKS_PER_RUN` | Limits how many counted tests one run can add. The pipeline checks its own caps against a fixed limit of 20 in its code and does not read this setting. If you change it, the two no longer agree. |
| `HARNESS_MAX_TESTS`, `HARNESS_MAX_ROBUSTNESS`, `HARNESS_NET_OF_CLAIMS` | Set how many counted tests a run may use. More tests raise the count and the bar for the whole counting group. |
| `HARNESS_DIRECTION_RULE` | Changes which results count as passing at a given bar. |
| `TEAM_ID` | For an uploaded dataset the counting group id is the return panel id joined with `TEAM_ID`. A new `TEAM_ID` starts the same data at a count of zero. |

Record these settings with every result you report. The pipeline does part of this for you: each `run.json` holds the pipeline parameters in `harness_params` and the test interface's settings in `test_interface`. The test interface also returns its settings from `GET /health`. Keep `run.json` with the result. Do not change these settings on an install that already holds results unless you intend to start a new, separate record.

## Next

- [Run it locally](run-locally.html)
- [Counting rules](counting-rules.html)
- [Security and isolation](security.html)

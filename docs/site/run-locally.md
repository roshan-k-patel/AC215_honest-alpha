# Run it locally

There are three ways to run Honest Alpha on one machine. This page says what each one starts, what it needs and when to use it.

## Prerequisites

| Tool | Needed for |
|---|---|
| Docker with Compose v2 | All three stacks. `compose.yaml` uses `include`, which needs Compose 2.20 or later. |
| `make` | Every target on this page. |
| `uv` | `make ms4-check` and `make test`. |
| Node.js and npm | `make ms4-check` (a syntax check of the front-end files) and `make ms4-e2e` (the browser tests). CI uses Node 22. |
| Python 3 and `curl` | Helper targets such as `make mcp-token` and `make api-smoke`. |

The application itself needs only Docker. The other tools are for tests and helper targets.

## Which stack to use

| Stack | Command | Use it when |
|---|---|---|
| No-keys stack | `make ms4-up` | You want the whole application with no setup. The model is a stub. |
| Live-model overlay | `docker compose -f compose.ms4.yaml -f compose.ms4.live.yaml up ...` | You want the same application with a real model. |
| Development stack | `make up` | You work on the services, run the pipeline as a job, or need the test interface on a host port. |

## The no-keys stack

```bash
make ms4-up
```

Open `http://127.0.0.1:18770`. The front end and the API share that address.

The stack is defined in `compose.ms4.yaml`. It needs no `.env` file, no model key and no data download. The database credentials in that file are fixtures for local use only.

| Service | What it does | Host address |
|---|---|---|
| `postgres` | The ledger database, with the schema and grants from `db/` applied on first start | `127.0.0.1:15432` (`MS4_DB_PORT`) |
| `api` | Uploads, the workspace pages, the run queue and the held-back check | `127.0.0.1:18770` (`MS4_PORT`) |
| `test-interface` | Runs and counts every statistical test | none |
| `worker` | Takes queued investigations one at a time and runs the pipeline | none |
| `volumes-init` | Runs once to set ownership of the data volumes | none |

The model in this stack is a deterministic stub. It returns fixed responses for each step of the pipeline. Data preparation, the statistical tests, the count, the bar and the ledger are real. The interface labels this mode. Use it to see how the application behaves. It says nothing about how well a model finds signals.

The test interface has no host port in this stack. The worker and the API reach it on a private Compose network.

### Related targets

| Target | What it does |
|---|---|
| `make ms4-up` | Runs `ms4-migrate`, then builds and starts every service and waits for the health checks. |
| `make ms4-migrate` | Starts Postgres and applies `db/04-holdout-results.sql`. The change is additive and keeps the recorded history. |
| `make ms4-down` | Stops the services. The database, prepared data and run folders stay in their volumes. |
| `make ms4-check` | Runs `scripts/check_ms4.sh`: a JavaScript syntax check, a lint pass and the backend tests with a 70% coverage floor on five service packages and on the total. |
| `make ms4-e2e` | Installs the npm dependencies and Chromium, then runs the Playwright browser tests against the running stack. |

Set `TEST_DATABASE_URL` to the application role's connection URL before `make ms4-check` to include the tests that use a real Postgres ledger. The fixture credentials are in `compose.ms4.yaml`.

The browser tests upload a rescaled copy of the sample and run the held-back check on it. The copy has its own counting group, so the sample stays open. The tests add datasets, runs and ledger rows. Run them in a separate Compose project so your own history is untouched:

```bash
export COMPOSE_PROJECT_NAME=honest-alpha-check
export MS4_PORT=18774
export MS4_DB_PORT=15436
export MS4_BASE_URL=http://127.0.0.1:18774
make ms4-up
make ms4-e2e
make ms4-down
```

## The live-model overlay

`compose.ms4.live.yaml` is an overlay on the no-keys stack. It turns demo mode off on the API (`HARNESS_DEMO` set to `0`) and passes model settings to the worker.

| Setting | Required | What it is for |
|---|---|---|
| `LLM_MODEL` | Yes | The model id. Compose refuses to start without it. |
| `LLM_API_KEY` | For most providers | The key for an OpenAI-compatible provider. |
| `LLM_BASE_URL` | No | The provider's base URL. Leave it empty for the provider default. |
| `ANTHROPIC_API_KEY` | For `anthropic/` models | Used when `LLM_MODEL` starts with `anthropic/`. |

Set these in your shell or in a private file outside the repository. Then start the stack:

```bash
make ms4-migrate
docker compose -f compose.ms4.yaml -f compose.ms4.live.yaml up -d --build --wait
```

Only the worker receives the keys. The API receives the model name. Each queued investigation records the model id it was queued with, and the worker runs it with that model.

`make ms4-up` returns the stack to the stub and keeps the history. Wait for running investigations to finish before you switch. A run cut off by a worker restart is marked interrupted and is not replayed, because its tests may already be counted.

## The development stack

The development stack is defined in `compose.yaml`, which includes one compose file per service under `src/`. It reads settings from `.env` in the repository and secrets from a file one level above the repository.

```bash
cp .env.example .env
mkdir -p ../secrets
cp secrets.env.example ../secrets/honest-alpha.env
chmod 600 ../secrets/honest-alpha.env
```

Fill in `POSTGRES_PASSWORD` and `APP_DB_PASSWORD` in `../secrets/honest-alpha.env`. Then start the services:

```bash
make up
```

`make up` first runs `env-check`. It stops if either file is missing, if one of the two passwords is empty, or if a secret has been put in `.env`.

| Service | Host address | Port setting |
|---|---|---|
| API | `127.0.0.1:8000` | `API_PORT` |
| Test interface | `127.0.0.1:8001` | `TI_PORT` |
| Postgres | `127.0.0.1:5432` | `POSTGRES_PORT` |

All three ports are bound to the loopback address.

This is the only stack that publishes the test interface on the host. Its routes and its MCP endpoint at `/mcp` are reachable at `http://127.0.0.1:8001`. By default the MCP endpoint is open without a token here. `make mcp-token` writes a `TI_MCP_TOKEN` into the secrets file, and `make up` applies it.

The API in this stack does not enable the run queue, so the workspace cannot start an investigation. Run the pipeline as a job on a dataset folder that holds `case.json` and `brief.md`:

```bash
make harness CASE=<dataset folder> SMOKE=1
```

The test interface must serve that dataset: it belongs to the suite named by `SUITE_VERSION`, or it is a prepared upload. `SMOKE=1` uses the stub model. Without it, the target needs `LLM_MODEL` in `.env` and the matching key in the secrets file. `make api-smoke` uploads the sample dataset to the running API.

Other useful targets: `make down` stops the services and keeps the volumes, `make logs` follows the logs, `make db-check` checks the database grants, and `make help` lists the development-stack targets. It omits the `ms4-*` targets.

## Next

- [Quickstart](quickstart.html)
- [Configuration](configuration.html)
- [Security and isolation](security.html)

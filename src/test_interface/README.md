# Test interface

The only path by which a statistic that involves returns can be computed, so every look at the outcome is counted. The pipeline's execution step, and at MS3 every harness role, reaches the data only through this service. It never sees `holdout/` or `answer_keys/`. The statistic is the generator's `stats.long_short`, imported as a path dependency, so a test call and the answer key's oracle agree exactly. Design and decisions: `docs/test-interface-proposal.md`.

## Endpoints

- `POST /tests` with a request matching `schemas/spec.schema.json`; returns `schemas/result.schema.json` (200), a rejection (422, logged, uncounted) or an error (503, nothing returned because nothing was logged).
- `GET /cases`: case ids with candidates, controls and training months.
- `GET /families/{family_id}`: the family's running look count, current hurdle, holdout looks used.
- `GET /health`.
- `/mcp`: the same service as an MCP server (next section).

## The same service over MCP

The service is also an MCP server, so an agent that speaks the Model Context Protocol can use it
with no custom code. It is a second way to make the same call: both paths run the same
`TestService`, on the same log, so a test costs the same either way and the two share one count.

| Tool | What it does | Counted |
|---|---|---|
| `run_test` | One test request. Its input schema is `schemas/spec.schema.json`, and its result is the body `POST /tests` returns. | yes |
| `list_datasets` | The datasets this service can test on: for each, its id, the variables that may be tested and the months a test may use. No data, file path or answer. | no |
| `get_test_count` | The tests counted so far for one dataset, and the pass mark at that count. | no |

The replies use the service's own field names, the same ones `POST /tests` returns:
`case_id` is a dataset's id, `looks_so_far` is the tests counted so far, `hurdle` is the pass mark
at that count, and `looks_this_call` is how many tests this call added.

A request the service rejects comes back as a tool error with the same body as the 422, is written
to the log, and is not counted.

Two ways to reach it:

- **HTTP, on the running service:** `http://127.0.0.1:8001/mcp` (from another container on
  `testnet`: `http://test_interface:8001/mcp`). Each request stands alone and gets a JSON reply.
  The `Host` header is checked against a list: this machine, the service's name on the compose
  network, and anything in `TI_MCP_ALLOWED_HOSTS` (comma-separated).
- **stdio, as its own process:** `test-interface-mcp`, for an agent that starts its tools itself.
  It reads the same environment as the service (`CASE_ROOTS`, `SCHEMAS_DIR`, `DATABASE_URL`).

**Sign-in.** `/mcp` is off unless the service is told how to guard it.

| Setting | Effect |
|---|---|
| `TI_MCP_TOKEN` | One secret token for the whole service. Every request to `/mcp` must carry `Authorization: Bearer <token>`. A request without it, or with a wrong one, gets a 401 and never reaches the service. |
| `TI_MCP_OPEN=1` | Serves `/mcp` with no token. For a service that only this machine and the private network can reach. The local compose stack sets it. |
| neither | `/mcp` is not served. This is what a deployment that sets nothing gets. |
| `TI_MCP_ONLY=1` | Serves `/mcp` and `/health` and nothing else. It needs a token. Use it for an instance that outside agents can reach. |

`make mcp-token` creates a token and writes it to `../secrets/honest-alpha.env` without printing
it. `make up` then starts the service with it. A token shorter than 24 characters is refused at
start. `GET /health` reports `"mcp_access"` as `token`, `open` or `off`.

Two things the token does not do. It guards `/mcp` alone: `POST /tests` stays open to whatever can
reach the port, which the harness relies on, so a port that outside agents can reach should run
with `TI_MCP_ONLY=1`. And it is one token for the service. It says nothing about who is calling or
which run it is. A token per run is the next step. The stdio command takes no token, because
whoever can start it already has the data.

A browser is never asked for the token. `/mcp` is an address for agents: the token sits in the
agent's settings and goes out as a header on every request.

**Pinning the run.** An evaluation dataset's count is kept per run and dataset, so an agent that
chose its own run id could start a fresh count. `TI_MCP_RUN_ID` fixes the run id and
`TI_MCP_CASE_ID` fixes the dataset. A pinned field leaves the tool's input schema, the server
fills it in over whatever the caller sent, and `list_datasets` shows the pinned dataset alone. Set
both whenever the caller is an agent under test.

For Claude Code, in the project's `.mcp.json`:

```json
{"mcpServers": {"honest-alpha-tests": {"type": "http", "url": "http://127.0.0.1:8001/mcp"}}}
```

With a token, the same entry carries the header, read from the environment so the token stays out
of the file:

```json
{"mcpServers": {"honest-alpha-tests": {"type": "http", "url": "http://127.0.0.1:8001/mcp",
                                       "headers": {"Authorization": "Bearer ${TI_MCP_TOKEN}"}}}}
```

A client in Python, with the official `mcp` package:

```python
from mcp import Client

async with Client("http://127.0.0.1:8001/mcp") as client:
    out = await client.call_tool("run_test", {
        "run_id": "r-0c0a", "case_id": "u-05296cf059", "variables": ["V3"],
        "direction": "positive", "test": {"kind": "decile_long_short"}})
    print(out.structured_content["looks_so_far"], out.structured_content["hurdle"])
```

What this does not do yet: the harness still calls `POST /tests`, and no agent has been run on the
benchmark through the MCP path. The sign-in is one shared token and is not deployed anywhere. Giving
OpenHands or Claude Code this server as their only way to run a test, with the data kept away from
them, is the experiment it makes possible.

Code: `test_interface/mcp_server.py`. Tests: `tests/test_mcp.py`. `GET /health` reports
`"mcp": true` when the server is mounted.

## The counting rule

- One look per candidate variable in the request. Controls count nothing. Several candidates in one request count one each.
- An identical specification in the same family (same `spec_hash`, which excludes `run_id`) is served from the stored result, logged with `repeat_of`, and counts zero.
- A rejected request is logged with `status: rejected` and counts zero. Rejections: a variable outside the case's candidate list, months outside the training split, `n_groups` outside 2 to 20, value weighting (no size column until CRSP), any non-empty control set (controls are not applied to the sort at MS2, so they would repeat the uncontrolled test under a new count), a variable with fewer than 2 months of long-short spreads in the window (no t-statistic; the whole request is rejected), the per-run cap of 20 counted looks.
- The family is `<return_panel_id>|<team_id>` for a prepared user dataset, across runs and re-uploads, and `<run_id>|<case_id>` for an eval case.
- The hurdle is two-sided Bonferroni at 5 percent on the family's count after the call: 1.96 at one look, 2.81 at ten, 3.02 at twenty. `signed_t` is the t in the pre-specified direction; `passes_hurdle` is `signed_t > hurdle`.

## Testing a candidate net of another (`net_of`)

A variable that is correlated with a real predictor carries part of its effect second-hand. A plain sort on it is significant, and counting looks does not remove it. The `net_of` field of the test object names up to five other candidates of the same case to control for.

- **What it computes.** Within each month, over the firms that have every named variable, each variable is turned into a normal score: `u = (rank - 0.5) / n`, then `s = Phi^-1(u)`. This is the generator's ranking convention and the transform planting uses. The tested variable's score is regressed on the other scores and an intercept, one regression per month. The sort then runs on the residual exactly as it would on the variable. The code is `test_interface/conditional.py`.
- **Missing values.** A firm with any of the variables missing has no residual and is left out of the sort for that month. A month with too few firms for the regression is left out whole.
- **Counting.** It is a different test from the plain one: its own `spec_hash`, one counted look per tested variable, logged before the result is returned. The result carries `net_of`, so a reader of the log sees what the statistics are net of. The same request again is a repeat and counts zero.
- **Refusals** (422, logged, uncounted): a name outside the case's candidate list, a variable net of itself, more than five names, a repeated name, and the two data rules below.
- **Too few distinct values: refused.** The residual of a variable with a handful of levels is the control's score, negated, inside each level. A sort on it is a sort on the control, and it gave statistics of 11 to 16 for a variable with nothing of its own. A request is refused when the tested variable or any control has fewer than `max(n_groups, 20)` distinct values in the median month of the common sample. Twenty is the suite pool's own rule for a candidate.
- **A control with no variation: refused.** A control that is constant in some month explains nothing there, and the result would be the plain statistic under another name.
- **Fully explained: zero.** When the controls explain the tested variable almost completely (median monthly R squared above 0.999, for example the same ranks or the mirror image), the residual is rounding error. The result is a counted look with `t_stat` 0 and `net_of_note: "fully explained by the net_of variables"` on the variable's row. Zero is the truthful statistic for a variable with nothing left.
- **Coverage: reported.** Each row carries `net_of_coverage`, the share of the plain test's firm-months that also have every control. A control that is present for a third of the firms changes the sample as well as the question: in one check it cut a statistic from 9.5 to 4.4. The request is answered and the reader is told.
- **Old requests keep their hash.** A request with no `net_of`, or an empty one, has the same `spec_hash` as before the field existed.
- **`controls` is unchanged** and still refused when non-empty. It is meant for the case's fixed characteristics (size, book-to-market, momentum); `net_of` is for the candidates themselves.

The harness uses this in its conditional stage (`src/harness/README.md`): each surviving claim is tested net of all the other surviving claims together, and the weakest failing claim is dropped until the rest stand on their own.

## The log

One row per call in Postgres `tests`, written inside the same transaction as the family lock, before the response. The application role can insert and select and can never update or delete (`db/02-grants.sql`). A failed write returns 503 and no result. Unit tests use an in-memory log; `tests/test_postgres.py` runs against the real database when `TEST_DATABASE_URL` is set.

## Running it

```bash
make up                                  # postgres + test_interface (http://localhost:8001)
make ti-smoke                            # POST the correct test on one case and print the result
make ti-smoke-upload                     # two runs on the prepared sample upload share one counting group: count 3, bar 2.39
make -C src/test_interface test          # unit tests (memory log)
make ti-test-db                          # the Postgres test against the running stack
```

Settings from the environment: `DATABASE_URL`, `CASE_ROOTS` (default `/cases:/prepared`), `SCHEMAS_DIR`, `TEAM_ID`, `TI_ALPHA`, `TI_HOLDOUT_CAP`, `TI_MAX_LOOKS_PER_RUN`, `GIT_COMMIT`.

## Data it reads

`data/suite/v1/cases/<id>/{case.json,train.parquet}` and `data/prepared/<hash>/cases/<u-id>/{case.json,train.parquet}`, read-only. Suite version, build id, dataset fingerprint and return panel id are copied from `case.json` into every log row.

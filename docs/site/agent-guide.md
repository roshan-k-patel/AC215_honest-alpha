# Agent guide

This page shows how to connect an agent to the test interface over the Model Context Protocol (MCP) and how the agent should use it. The agent gets four tools and no data files.

## Where the endpoint is reachable

| Stack | MCP endpoint |
|---|---|
| Development stack (`make up`) | `http://127.0.0.1:8001/mcp`. Port 8001 is published on the host and bound to `127.0.0.1`. |
| Local demo stack (`make ms4-up`) | No host port. The test interface is reachable only on the stack's own compose networks. |
| Deployed (Kubernetes) stack | Not exposed outside the cluster. There is no public MCP endpoint. |

An outside agent needs an instance that an operator runs for it, with `TI_MCP_TOKEN` and `TI_MCP_ONLY=1`. The repo ships no such deployment.

## Two transports

| Transport | How to reach it | Sign-in |
|---|---|---|
| Streamable HTTP | `POST /mcp` on the running service, port 8001 | Set by the access settings below |
| stdio | The command `test-interface-mcp`, started by the agent's client | None |

Each HTTP request stands alone and gets a JSON reply. Both transports run the same code as `POST /tests`, so a test costs the same on every path.

The stdio command reads the same environment as the service: `CASE_ROOTS`, `SCHEMAS_DIR` and `DATABASE_URL`. It takes no token, because whoever can start it can already read the data. Without `DATABASE_URL` the log is kept in memory and the count is lost when the process exits.

## Access settings

| Setting | Effect |
|---|---|
| `TI_MCP_TOKEN` | One secret token for the whole service. Every request to `/mcp` must carry `Authorization: Bearer <token>`. Any other request gets a 401. A token shorter than 24 characters stops the service at start. |
| `TI_MCP_OPEN=1` | Serves `/mcp` with no token. For a service that only this machine and a private network can reach. |
| `TI_MCP_ONLY=1` | Serves `/mcp`, `/health` and the generated FastAPI pages (`/docs`, `/redoc`, `/openapi.json`). `POST /tests`, `GET /cases` and `GET /families` are not served. The service refuses to start unless `TI_MCP_TOKEN` is also set. |
| `TI_MCP_ALLOWED_HOSTS` | Comma-separated extra values accepted in the `Host` header. An entry matches exactly, or on any port when it ends in `:*`. Built in: `127.0.0.1`, `localhost`, `[::1]`, `test_interface` and `test-interface`, on any port. |

With none of these set, `/mcp` is not served. A request gets a 404 and `GET /health` reports `"mcp_access": "off"`. A token, when set, applies even with `TI_MCP_OPEN=1`.

The token guards `/mcp` only. `POST /tests` stays open to anything that can reach the port, unless `TI_MCP_ONLY=1` is set.

The development compose file passes only `TI_MCP_TOKEN` and `TI_MCP_OPEN` to the container, with `TI_MCP_OPEN` set to `1` by default. Add any other setting to the service's environment.

## Create a token

```bash
make mcp-token
make up
```

`make mcp-token` writes a `TI_MCP_TOKEN` line to the secrets file `../secrets/honest-alpha.env` and does not print it. It leaves an existing token alone. `make up` then starts the service with the token.

## Pin the run and the dataset

| Setting | Effect |
|---|---|
| `TI_MCP_RUN_ID` | Fixes `run_id` for every call. |
| `TI_MCP_CASE_ID` | Fixes `case_id` for every call. `list_datasets` then shows that dataset alone. |

A pinned field leaves the input schema of `run_test` and `get_test_count`. The server fills it in over any value the caller sends.

Pin both whenever the caller is an agent under test. A benchmark dataset keeps its count per run and dataset, so an agent that chose a new `run_id` would start again from zero. The per-run cap is keyed on `run_id` too.

## Configure a client

For Claude Code, in the project's `.mcp.json`:

```json
{"mcpServers": {"honest-alpha-tests": {"type": "http", "url": "http://127.0.0.1:8001/mcp"}}}
```

With a token, add the header. The value comes from the environment, so the token stays out of the file:

```json
{"mcpServers": {"honest-alpha-tests": {
  "type": "http", "url": "http://127.0.0.1:8001/mcp",
  "headers": {"Authorization": "Bearer ${TI_MCP_TOKEN}"}}}}
```

## Python client

This uses the official `mcp` package, version 2.3 or later.

```python
import asyncio
import os

import httpx
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

URL = "http://127.0.0.1:8001/mcp"


async def main():
    token = os.environ.get("TI_MCP_TOKEN")
    headers = {"Authorization": "Bearer " + token} if token else {}
    async with httpx.AsyncClient(timeout=120, headers=headers) as http:
        async with Client(streamable_http_client(URL, http_client=http)) as client:
            datasets = (await client.call_tool("list_datasets")).structured_content["datasets"]
            case_id = datasets[0]["case_id"]
            out = await client.call_tool("run_test", {
                "run_id": "r-0c0a", "case_id": case_id, "variables": ["V1"],
                "direction": "positive", "test": {"kind": "decile_long_short"}})
            body = out.structured_content
            print(out.is_error, body.get("looks_so_far"), body.get("hurdle"))


asyncio.run(main())
```

## A worked session

These replies come from the synthetic dataset that the unit tests build. Hashes are shortened and some fields are left out.

**1. List the datasets.** Call `list_datasets` with no arguments.

```json
{"datasets": [{"case_id": "u-0000000001", "candidates": ["V1", "V2", "V3"], "controls": ["size_ctl"],
               "train_months": {"start": 200001, "end": 200312, "n": 48}, "dataset_kind": "user"}]}
```

**2. Check the count.** Call `get_test_count` with `{"run_id": "r-0c0a", "case_id": "u-0000000001"}`.

```json
{"looks_so_far": 0, "hurdle": 1.96, "holdout_looks_used": 0, "holdout_cap": 3}
```

**3. Run a test.** Call `run_test`:

```json
{"run_id": "r-0c0a", "case_id": "u-0000000001", "variables": ["V1"],
 "direction": "positive", "test": {"kind": "decile_long_short"}}
```

**4. Read the result.**

```json
{"test_index": 1, "spec_hash": "sha256:b6da7c93...",
 "results": [{"variable": "V1", "t_stat": -0.6389641397169162, "signed_t": -0.6389641397169162,
              "mean_ls_return": -0.004952175891995492, "n_months": 48, "passes_hurdle": false}],
 "looks_this_call": 1, "looks_so_far": 1, "hurdle": 1.96, "repeat_of": null}
```

The count is 1 and the bar is 1.96. `signed_t` is below the bar, so `passes_hurdle` is false.

**5. Send the same request again.** The stored result comes back and the count stays at 1.

```json
{"test_index": 2, "looks_this_call": 0, "looks_so_far": 1, "hurdle": 1.96, "repeat_of": "1"}
```

**6. See a refusal.** Request `V9`, which is outside the candidate list. The call returns a tool error:

```json
{"status": "rejected", "errors": ["not in the case's candidate list: ['V9']"], "counted": false}
```

The refusal is logged and counts zero.

## How to behave well

- **Check the count before a test.** Call `get_test_count`. Your next request adds one for each variable in it, and the bar is set at the new count.
- **Plan before testing.** Fix the variables and the direction of each before the first call. A different direction, group count or month range is a new counted test.
- **Budget for the cap.** A run gets 20 counted tests by default (`max_looks_per_run`).
- **Do not retry a refusal with small changes.** Refusals are logged with the request and the reason. Read `errors` and change the plan. A non-empty `controls` list and `"weighting": "value"` are always refused.
- **After a lost reply, check the count.** The test may already be logged. You can send the identical request again, because one request is never counted twice in a counting group.

## Next

- [Counting rules](counting-rules.html)
- [MCP tools](mcp-tools.html)
- [Security and isolation](security.html)

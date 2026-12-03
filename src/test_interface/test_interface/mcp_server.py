"""The test service as an MCP server: the same service behind a standard interface.

Four tools, all thin wrappers over the `TestService` that POST /tests uses:

  run_test        one test request. Its input schema is schemas/spec.schema.json, and its result
                  is the body POST /tests returns. Validation, counting, the log write before the
                  answer and the pass mark are the service's own code, so a test costs the same
                  either way.
  list_datasets   the datasets this service can test on: for each, its id, the variables that may
                  be tested and the months a test may use. No data, file path or answer.
  get_test_count  the tests counted so far for one dataset, and the pass mark at that count.

Two ways to reach it:

  * HTTP, on the running service: POST http://<host>:8001/mcp (mounted by app.py).
  * stdio, as its own process: `test-interface-mcp` (for an agent that starts its tools itself).

Sign-in. /mcp is off unless the service is told how to guard it. `TI_MCP_TOKEN` sets one secret
token for the whole service, and every request must then carry `Authorization: Bearer <token>`.
`TI_MCP_OPEN=1` serves it with no token, for a service that only this machine and the private
network can reach. The token guards /mcp alone: POST /tests stays as it was, so an instance that
outside agents can reach should also set `TI_MCP_ONLY=1`, which serves /mcp and /health and
nothing else. The stdio command needs no token, because whoever can start it already has the data.

Pinning. An evaluation dataset's count is kept per run and dataset, so an agent that could choose
its own run id could start a fresh count. `TI_MCP_RUN_ID` fixes the run id and `TI_MCP_CASE_ID`
fixes the dataset: a pinned field leaves the tool's input schema, and the server fills it in over
whatever the caller sent.
"""

from __future__ import annotations

import copy
import hmac
import json
import logging
import os

from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.transport_security import TransportSecuritySettings

from . import INTERFACE_VERSION
from .service import TestService, family_for

log = logging.getLogger("test_interface.mcp")

RUN_TEST = "run_test"
LIST_DATASETS = "list_datasets"
GET_TEST_COUNT = "get_test_count"
GET_INTERFACE_SETTINGS = "get_interface_settings"

INSTRUCTIONS = (
    "The only way to compute a statistic on returns. Every call to run_test is counted and written to a log "
    "before its result is returned, and the pass mark a result must clear rises with the count. A repeated "
    "request returns the stored result and is not counted again. A rejected request is not counted."
)


def pins_from_env(env: dict | None = None) -> dict:
    env = os.environ if env is None else env
    return {k: v for k, v in (("run_id", env.get("TI_MCP_RUN_ID")), ("case_id", env.get("TI_MCP_CASE_ID"))) if v}


def run_test_schema(spec_schema: dict, pins: dict) -> dict:
    """spec.schema.json as the tool's input schema, without the fields the server fills in."""
    s = copy.deepcopy(spec_schema)
    for k in ("$id", "title"):
        s.pop(k, None)
    for field in pins:
        s["properties"].pop(field, None)
        s["required"] = [r for r in s["required"] if r != field]
    return s


def _result(body: dict, is_error: bool = False) -> types.CallToolResult:
    return types.CallToolResult(content=[types.TextContent(type="text", text=json.dumps(body))],
                                structured_content=body, is_error=is_error)


def build_server(service: TestService, pins: dict | None = None) -> Server:
    pins = dict(pins or {})
    run_schema = run_test_schema(service.spec_schema, pins)
    count_props = {k: v for k, v in (("run_id", {"type": "string", "description": "The run asking."}),
                                     ("case_id", {"type": "string", "description": "The dataset's id."})) if k not in pins}
    tools = [
        types.Tool(
            name=GET_INTERFACE_SETTINGS, title="Counting policy and version",
            description="Read the service version, error-rate policy, counted-look limit and holdout limit. No data or credentials.",
            input_schema={"type": "object", "properties": {}, "additionalProperties": False},
            annotations=types.ToolAnnotations(read_only_hint=True, open_world_hint=False),
        ),
        types.Tool(
            name=RUN_TEST, title="Run one counted test",
            description=("Run one test of whether a variable predicts next month's return. One test is counted for each "
                         "variable in the request, and the count is written to the log before the result comes back. "
                         "The reply gives each statistic (t_stat), the tests counted by this call (looks_this_call), the "
                         "tests counted so far for the dataset (looks_so_far), the pass mark at that count (hurdle) and "
                         "whether each result clears it (passes_hurdle). A request that repeats an earlier one returns "
                         "the stored result and is not counted again. case_id is the dataset's id from list_datasets."),
            input_schema=run_schema,
            annotations=types.ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False),
        ),
        types.Tool(
            name=LIST_DATASETS, title="List the datasets",
            description=("The datasets this service can test on. For each one: case_id (the dataset's id, which run_test "
                         "takes), candidates (the variables that may be tested), controls, train_months (the first and "
                         "last month a test may use, and how many months that is) and dataset_kind (eval for a benchmark "
                         "dataset, user for an uploaded one). It returns no data, no file path and no answer. Calling it "
                         "is not counted."),
            input_schema={"type": "object", "properties": {}, "additionalProperties": False},
            annotations=types.ToolAnnotations(read_only_hint=True, open_world_hint=False),
        ),
        types.Tool(
            name=GET_TEST_COUNT, title="Tests counted so far",
            description=("How many tests have been counted so far for one dataset (looks_so_far) and the pass mark a "
                         "result must clear at that count (hurdle). A test is counted once for each variable in each new "
                         "run_test request. Repeats and rejected requests are not counted. Also returns how many looks at "
                         "the months kept back have been used (holdout_looks_used) out of those allowed (holdout_cap). "
                         "Calling it is not counted."),
            input_schema={"type": "object", "properties": count_props, "required": sorted(count_props), "additionalProperties": False},
            annotations=types.ToolAnnotations(read_only_hint=True, open_world_hint=False),
        ),
    ]

    async def on_list_tools(ctx, params) -> types.ListToolsResult:
        return types.ListToolsResult(tools=tools)

    async def on_call_tool(ctx, params: types.CallToolRequestParams) -> types.CallToolResult:
        args = {**(params.arguments or {}), **pins}        # a pinned field wins over what the caller sent
        if params.name == GET_INTERFACE_SETTINGS:
            return _result({"version": INTERFACE_VERSION, "team_id": service.s.team_id, "alpha": service.s.alpha,
                            "two_sided": service.s.two_sided, "max_looks_per_run": service.s.max_looks_per_run,
                            "holdout_cap": service.s.holdout_cap})
        if params.name == RUN_TEST:
            try:
                # called as POST /tests calls it, so the two paths cannot disagree on a count
                out = service.run(args)
            except Exception as e:  # noqa: BLE001  fail closed: no result without a log row
                log.exception("test call failed")
                return _result({"status": "error", "errors": [f"{type(e).__name__}: {e}"], "counted": False}, is_error=True)
            return _result(out.body, is_error=out.status_code != 200)
        if params.name == LIST_DATASETS:
            datasets = service.store.list()
            if "case_id" in pins:
                datasets = [c for c in datasets if c.get("case_id") == pins["case_id"]]
            return _result({"datasets": datasets})
        if params.name == GET_TEST_COUNT:
            case = service.store.get(str(args.get("case_id", "")))
            if case is None:
                return _result({"status": "rejected", "errors": [f"unknown case {args.get('case_id')}"]}, is_error=True)
            fam = family_for(case, str(args.get("run_id", "r-unknown")), service.s.team_id)
            return _result(service.family_status(fam.family_id))
        return _result({"status": "rejected", "errors": [f"unknown tool {params.name}"]}, is_error=True)

    return Server("honest-alpha-test-service", version=INTERFACE_VERSION, title="Honest Alpha test service",
                  instructions=INSTRUCTIONS, on_list_tools=on_list_tools, on_call_tool=on_call_tool)


MIN_TOKEN_CHARS = 24


class TokenGate:
    """Lets a request through to the MCP app only if it carries the service's token as
    `Authorization: Bearer <token>`. One token for the whole service. The comparison takes the
    same time whether the token is nearly right or wholly wrong, and the token is never logged."""

    def __init__(self, app, token: str):
        if len(token) < MIN_TOKEN_CHARS:
            raise RuntimeError(f"TI_MCP_TOKEN is too short: use at least {MIN_TOKEN_CHARS} characters (make mcp-token)")
        self.app, self._want = app, f"Bearer {token}".encode()

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http":
            got = dict(scope.get("headers") or []).get(b"authorization", b"")
            if not hmac.compare_digest(got, self._want):
                body = json.dumps({"error": "unauthorized", "detail": "send the header Authorization: Bearer <token>"}).encode()
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"), (b"www-authenticate", b"Bearer"),
                                        (b"content-length", str(len(body)).encode())]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


def http_routes(server: Server, token: str | None, env: dict | None = None) -> list:
    """The /mcp route for app.py to add: behind the token gate when a token is set."""
    from starlette.routing import Route

    routes = http_app(server, env).routes
    if not token:
        return routes
    return [Route(r.path, endpoint=TokenGate(r.app, token)) for r in routes]


def http_app(server: Server, env: dict | None = None):
    """The Starlette app that serves the server at /mcp. Each request stands alone and gets a JSON
    reply, so the service keeps no MCP session state. The Host header is checked against a list:
    this machine, the service's name on the compose network, and TI_MCP_ALLOWED_HOSTS."""
    env = os.environ if env is None else env
    extra = [h.strip() for h in (env.get("TI_MCP_ALLOWED_HOSTS") or "").split(",") if h.strip()]
    hosts = ["127.0.0.1:*", "localhost:*", "[::1]:*", "test_interface:*", "test-interface:*", "testserver", *extra]
    origins = ["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"]
    return server.streamable_http_app(
        streamable_http_path="/mcp", json_response=True, stateless_http=True, host="0.0.0.0",
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=hosts, allowed_origins=origins))


def main() -> None:
    """stdio entrypoint: one agent, one process. Logs go to stderr, because stdout carries the protocol."""
    import sys

    import anyio
    from mcp.server.stdio import stdio_server

    from .cases import CaseStore
    from .config import Settings
    from .log import make_log

    logging.basicConfig(stream=sys.stderr, level=logging.INFO)
    s = Settings.from_env()
    service = TestService(s, CaseStore(s.case_roots), make_log(s.database_url))
    server = build_server(service, pins_from_env())

    async def serve() -> None:
        async with stdio_server() as (read, write):
            await server.run(read, write, server.create_initialization_options())

    anyio.run(serve)

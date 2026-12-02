"""The MCP surface (mcp_server.py) against the same in-memory log and synthetic cases as
test_service.py. The point of every test: a call through MCP is the same call as POST /tests."""

import anyio
import pytest
from fastapi.testclient import TestClient
from mcp import Client

from test_interface.app import create_app
from test_interface.config import Settings
from test_interface.log import MemoryLog
from test_interface.mcp_server import build_server

from .test_service import REPO, _case, _spec


def _settings(root, **kw):
    return Settings(case_roots=(root,), schemas_dir=REPO / "schemas", database_url=None, team_id="team-t", **kw)


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "cases"
    _case(r, "c-0000000001")
    _case(r, "u-0000000001", kind="user", seed=5, return_panel_id="rp1:" + "b" * 64)
    return r


def _call(server, name, args=None):
    async def go():
        async with Client(server) as client:
            return await client.call_tool(name, args or {})
    return anyio.run(go)


def test_tools_and_the_request_schema(root):
    app = create_app(_settings(root), MemoryLog())

    async def go():
        async with Client(app.state.mcp) as client:
            return (await client.list_tools()).tools
    tools = {t.name: t for t in anyio.run(go)}
    assert set(tools) == {"run_test", "list_datasets", "get_test_count", "get_interface_settings"}
    spec = app.state.service.spec_schema
    schema = tools["run_test"].input_schema
    assert schema["required"] == spec["required"]
    assert schema["properties"] == spec["properties"]          # the tool takes exactly what POST /tests takes
    assert schema["additionalProperties"] is False


def test_same_result_as_http(root):
    http = TestClient(create_app(_settings(root), MemoryLog()))
    over_http = http.post("/tests", json=_spec(variables=["V1", "V2"])).json()
    app = create_app(_settings(root), MemoryLog())             # a fresh log, so both calls are the first
    res = _call(app.state.mcp, "run_test", _spec(variables=["V1", "V2"]))
    assert res.is_error is False
    assert res.structured_content == over_http
    assert over_http["looks_so_far"] == 2


def test_http_and_mcp_share_one_count(root):
    mem = MemoryLog()
    app = create_app(_settings(root), mem)
    first = TestClient(app).post("/tests", json=_spec(variables=["V1"])).json()
    second = _call(app.state.mcp, "run_test", _spec(variables=["V2"])).structured_content
    assert (first["looks_so_far"], second["looks_so_far"]) == (1, 2)
    assert second["hurdle"] > first["hurdle"]                  # the pass mark rose with the count
    again = _call(app.state.mcp, "run_test", _spec(variables=["V1"])).structured_content
    assert again["looks_this_call"] == 0 and again["looks_so_far"] == 2 and again["repeat_of"]   # the HTTP test, not counted again
    status = _call(app.state.mcp, "get_test_count", {"run_id": "r-aaaa", "case_id": "c-0000000001"}).structured_content
    assert status["looks_so_far"] == 2
    assert [r.looks for r in mem.rows if r.status == "ok"] == [1, 1, 0]


def test_a_rejected_request_is_an_error_logged_and_not_counted(root):
    mem = MemoryLog()
    app = create_app(_settings(root), mem)
    res = _call(app.state.mcp, "run_test", _spec(variables=["V9"]))
    assert res.is_error is True
    assert res.structured_content["status"] == "rejected" and res.structured_content["counted"] is False
    assert [(r.status, r.looks) for r in mem.rows] == [("rejected", 0)]
    months = _call(app.state.mcp, "run_test", _spec(start=200401, end=200412))       # months the service does not hold
    assert months.is_error is True and "outside the training months" in months.structured_content["errors"][0]
    assert _call(app.state.mcp, "get_test_count", {"run_id": "r-aaaa", "case_id": "c-0000000001"}).structured_content["looks_so_far"] == 0


def test_the_cap_per_run_holds(root):
    app = create_app(_settings(root, max_looks_per_run=2), MemoryLog())
    assert _call(app.state.mcp, "run_test", _spec(variables=["V1", "V2"])).is_error is False
    over = _call(app.state.mcp, "run_test", _spec(variables=["V3"]))
    assert over.is_error is True and "cap of 2" in over.structured_content["errors"][0]


def test_failed_log_write_returns_no_result(root, monkeypatch):
    mem = MemoryLog()
    app = create_app(_settings(root), mem)

    def boom(row):
        raise RuntimeError("log is down")
    monkeypatch.setattr(mem, "insert", boom)
    res = _call(app.state.mcp, "run_test", _spec())
    assert res.is_error is True
    assert res.structured_content["status"] == "error" and "results" not in res.structured_content


def test_a_pinned_run_cannot_be_changed_by_the_caller(root):
    mem = MemoryLog()
    service = create_app(_settings(root), mem).state.service
    server = build_server(service, {"run_id": "r-beef", "case_id": "c-0000000001"})

    async def go():
        async with Client(server) as client:
            tools = {t.name: t for t in (await client.list_tools()).tools}
            a = await client.call_tool("run_test", {"variables": ["V1"], "direction": "positive", "test": {"kind": "decile_long_short"}})
            # an agent that tries a new run id to get a fresh count lands on the same count
            b = await client.call_tool("run_test", {"run_id": "r-0000", "case_id": "u-0000000001", "variables": ["V2"],
                                                    "direction": "positive", "test": {"kind": "decile_long_short"}})
            cases = await client.call_tool("list_datasets")
            return tools, a.structured_content, b.structured_content, cases.structured_content
    tools, a, b, cases = anyio.run(go)
    assert "run_id" not in tools["run_test"].input_schema["properties"]
    assert tools["run_test"].input_schema["required"] == ["variables", "direction", "test"]
    assert a["family_id"] == b["family_id"] == "r-beef|c-0000000001"
    assert (a["looks_so_far"], b["looks_so_far"]) == (1, 2)
    assert [c["case_id"] for c in cases["datasets"]] == ["c-0000000001"]


def test_the_mounted_http_route_answers(root):
    """Over real HTTP, as an agent would reach it: POST /mcp on the running service."""
    app = create_app(_settings(root, mcp_open=True), MemoryLog())

    async def go():
        import httpx
        from mcp.client.streamable_http import streamable_http_client
        async with app.router.lifespan_context(app):           # what uvicorn runs at start: the MCP session manager
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as raw:
                health = (await raw.get("/health")).json()
                refused = await raw.post("/mcp", json={}, headers={"host": "evil.example"})
                async with Client(streamable_http_client("http://testserver/mcp", http_client=raw)) as client:
                    names = sorted(t.name for t in (await client.list_tools()).tools)
                    out = await client.call_tool("run_test", _spec())
                    return health, refused.status_code, names, out
    health, refused, names, out = anyio.run(go)
    assert health["ok"] is True
    assert refused in (403, 421)                               # a Host header that is not on the list
    assert names == ["get_interface_settings", "get_test_count", "list_datasets", "run_test"]
    assert out.is_error is False and out.structured_content["looks_so_far"] == 1
    assert health["mcp_access"] == "open"


TOKEN = "t0ken-for-tests-only-0123456789abcdef"


def _over_http(app, headers=None, call=True, wrong=()):
    """One start of the app (its session manager runs once). Returns the health reply, a bare POST
    to /mcp with the given headers, the status of a bare POST for each wrong Authorization value,
    and (if asked) the result of a real MCP call with the given headers."""
    async def go():
        import httpx
        from mcp.client.streamable_http import streamable_http_client
        transport = httpx.ASGITransport(app=app)
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as plain:
                refused = [(await plain.post("/mcp", json={}, headers={"Authorization": w})).status_code for w in wrong]
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver", headers=headers or {}) as raw:
                health = (await raw.get("/health")).json()
                bare = await raw.post("/mcp", json={})
                out = None
                if call:
                    async with Client(streamable_http_client("http://testserver/mcp", http_client=raw)) as client:
                        out = await client.call_tool("run_test", _spec())
                return health, bare, refused, out
    return anyio.run(go)


def test_mcp_is_off_unless_it_is_guarded_or_declared_private(root):
    app = create_app(_settings(root), MemoryLog())             # neither a token nor mcp_open
    health, bare, _, _ = _over_http(app, call=False)
    assert health["mcp"] is False and health["mcp_access"] == "off"
    assert bare.status_code == 404
    assert TestClient(app).post("/tests", json=_spec()).status_code == 200      # the harness's path is untouched


def test_with_a_token_every_request_must_carry_it(root):
    wrong = ["Bearer " + TOKEN[:-1] + "x", "Bearer", TOKEN, "Basic " + TOKEN, "bearer " + TOKEN, "Bearer " + TOKEN + "0"]
    # no token at all, and each wrong one: refused before anything reaches the service
    mem = MemoryLog()
    app = create_app(_settings(root, mcp_token=TOKEN), mem)
    health, none, refused, _ = _over_http(app, call=False, wrong=wrong)
    assert health["mcp_access"] == "token"
    assert TOKEN not in str(health) and TOKEN not in repr(app.state.service.s)   # the token is never shown
    assert none.status_code == 401 and none.headers["www-authenticate"] == "Bearer"
    assert refused == [401] * len(wrong)
    assert mem.rows == []
    # the right token: a normal session
    app = create_app(_settings(root, mcp_token=TOKEN), MemoryLog())
    _, _, _, out = _over_http(app, headers={"Authorization": "Bearer " + TOKEN})
    assert out.is_error is False and out.structured_content["looks_so_far"] == 1


def test_a_short_token_is_refused_at_start(root):
    with pytest.raises(RuntimeError, match="too short"):
        create_app(_settings(root, mcp_token="short"), MemoryLog())


def test_an_instance_for_outside_agents_serves_mcp_and_health_only(root):
    with pytest.raises(RuntimeError, match="needs TI_MCP_TOKEN"):
        create_app(_settings(root, mcp_only=True, mcp_open=True), MemoryLog())
    app = create_app(_settings(root, mcp_only=True, mcp_token=TOKEN), MemoryLog())
    http = TestClient(app)
    assert http.get("/health").json()["mcp_access"] == "token"
    assert http.post("/tests", json=_spec()).status_code == 404
    assert http.get("/cases").status_code == 404
    _, _, _, out = _over_http(app, headers={"Authorization": "Bearer " + TOKEN})
    assert out.is_error is False and out.structured_content["looks_so_far"] == 1

"""FastAPI surface. POST /tests, GET /cases, GET /families/{id}, GET /health, and the same
service as an MCP server at /mcp (mcp_server.py).
Run: test-interface  (uvicorn with the create_app factory, port 8001)"""

from __future__ import annotations

import contextlib
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from . import INTERFACE_VERSION
from .cases import CaseStore
from .config import Settings
from .log import make_log
from .service import TestService

try:
    from .mcp_server import build_server, http_routes, pins_from_env
except ModuleNotFoundError as e:
    # Other packages import this app from source to test against it (the harness's tests), and their
    # environments do not carry the MCP library. They get the service without /mcp. The container
    # entrypoint below refuses to start that way.
    if e.name != "mcp":
        raise
    build_server = None

log = logging.getLogger("test_interface")


def create_app(settings: Settings | None = None, log_backend=None) -> FastAPI:
    s = settings or Settings.from_env()
    service = TestService(s, CaseStore(s.case_roots), log_backend or make_log(s.database_url))
    # the MCP surface: a second way to make the same call, on the same service and the same log
    mcp = build_server(service, pins_from_env()) if build_server else None
    # /mcp is served only when it is guarded by a token, or the service is declared private
    access = "off" if mcp is None else "token" if s.mcp_token else "open" if s.mcp_open else "off"
    mcp_routes = http_routes(mcp, s.mcp_token) if access != "off" else []
    if s.mcp_only and access != "token":
        raise RuntimeError("TI_MCP_ONLY needs TI_MCP_TOKEN: an instance for outside agents must ask for a token")

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        if not mcp_routes:
            yield
            return
        async with mcp.session_manager.run():
            yield

    app = FastAPI(title="Honest Alpha test interface", version=INTERFACE_VERSION, lifespan=lifespan)
    app.state.service = service
    app.state.mcp = mcp
    app.router.routes.extend(mcp_routes)

    @app.get("/health")
    def health():
        # the settings behind every bar and count this service returns, so a run can record them
        return {"ok": True, "version": INTERFACE_VERSION, "log": type(service.log).__name__, "cases": len(service.store.list()),
                "mcp": access != "off", "mcp_access": access,
                "settings": {"team_id": s.team_id, "alpha": s.alpha, "two_sided": s.two_sided, "max_looks_per_run": s.max_looks_per_run,
                             "holdout_cap": s.holdout_cap}}

    if s.mcp_only:
        return app      # an instance for outside agents: the counted test over MCP, behind the token, and nothing else

    @app.get("/cases")
    def cases():
        return service.store.list()

    @app.get("/families/{family_id:path}")
    def family(family_id: str):
        return service.family_status(family_id)

    @app.post("/tests")
    async def tests(request: Request):
        try:
            spec = await request.json()
        except Exception:  # noqa: BLE001
            return JSONResponse({"status": "rejected", "errors": ["body is not JSON"], "counted": False}, status_code=422)
        if not isinstance(spec, dict):
            return JSONResponse({"status": "rejected", "errors": ["body must be an object"], "counted": False}, status_code=422)
        try:
            out = service.run(spec)
        except Exception as e:  # noqa: BLE001  fail closed: no result without a log row
            log.exception("test call failed")
            return JSONResponse({"status": "error", "errors": [f"{type(e).__name__}: {e}"], "counted": False}, status_code=503)
        return JSONResponse(out.body, status_code=out.status_code)

    return app


def main() -> None:
    """Container entrypoint: the app is built from the environment at start, never at import."""
    import uvicorn

    if build_server is None:
        raise SystemExit("the mcp package is not installed: the service would start without /mcp (uv sync in src/test_interface)")
    uvicorn.run("test_interface.app:create_app", factory=True, host="0.0.0.0", port=8001)

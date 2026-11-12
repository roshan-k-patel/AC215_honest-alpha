"""FastAPI surface. POST /tests, GET /cases, GET /families/{id}, GET /health.
Run: test-interface  (uvicorn with the create_app factory, port 8001)"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from . import INTERFACE_VERSION
from .cases import CaseStore
from .config import Settings
from .log import make_log
from .service import TestService

log = logging.getLogger("test_interface")


def create_app(settings: Settings | None = None, log_backend=None) -> FastAPI:
    s = settings or Settings.from_env()
    service = TestService(s, CaseStore(s.case_roots), log_backend or make_log(s.database_url))
    app = FastAPI(title="Honest Alpha test interface", version=INTERFACE_VERSION)
    app.state.service = service

    @app.get("/health")
    def health():
        # the settings behind every bar and count this service returns, so a run can record them
        return {"ok": True, "version": INTERFACE_VERSION, "log": type(service.log).__name__, "cases": len(service.store.list()),
                "settings": {"alpha": s.alpha, "two_sided": s.two_sided, "max_looks_per_run": s.max_looks_per_run,
                             "holdout_cap": s.holdout_cap}}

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

    uvicorn.run("test_interface.app:create_app", factory=True, host="0.0.0.0", port=8001)

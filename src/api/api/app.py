"""FastAPI surface. POST /datasets, GET /datasets, GET /runs, GET /runs/{id}, GET /cases,
GET /health, and the runs page at / (static/runs.html).
Run: api  (uvicorn with the create_app factory, port 8000)"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from . import API_VERSION
from .config import Settings
from .db import make_registry
from .runs import get_run, list_runs
from .uploads import Upload, UploadError, UploadService

log = logging.getLogger("api")
STATIC_DIR = Path(__file__).parent / "static"


def create_app(settings: Settings | None = None, registry=None) -> FastAPI:
    s = settings or Settings.from_env()
    db = registry or make_registry(s.database_url)
    uploads = UploadService(s, db)
    app = FastAPI(title="Honest Alpha API", version=API_VERSION)
    app.state.settings, app.state.db, app.state.uploads = s, db, uploads

    @app.get("/health")
    def health():
        return {"ok": True, "version": API_VERSION, "registry": type(db).__name__, "db": db.ping(),
                "data_dir": str(s.data_dir), "team_id": s.team_id, "git_commit": s.git_commit}

    @app.get("/")
    @app.get("/static/runs.html")
    def runs_page():
        return FileResponse(STATIC_DIR / "runs.html", media_type="text/html")

    @app.post("/datasets", status_code=201)
    async def post_dataset(data: UploadFile = File(...), dictionary: UploadFile | None = File(None),
                           hypotheses: UploadFile | None = File(None), uploaded_by: str | None = Form(None),
                           firm_col: str | None = Form(None), month_col: str | None = Form(None),
                           return_col: str | None = Form(None)):
        up = Upload(data=await data.read(), uploaded_by=uploaded_by or None,
                    firm_col=firm_col or None, month_col=month_col or None, return_col=return_col or None)
        if dictionary is not None and dictionary.filename:
            up.dictionary = await dictionary.read() or None
        if hypotheses is not None and hypotheses.filename:
            up.hypotheses = await hypotheses.read() or None
        try:
            out = uploads.ingest(up)
        except UploadError as e:
            return JSONResponse({"status": "rejected", "problems": e.problems}, status_code=422)
        except Exception as e:  # noqa: BLE001
            log.exception("upload failed")
            return JSONResponse({"status": "error", "problems": [f"{type(e).__name__}: {e}"]}, status_code=500)
        return JSONResponse(out, status_code=200 if out["existing"] else 201)

    @app.get("/datasets")
    def datasets():
        return db.list_datasets()

    @app.get("/cases")
    def cases():
        return db.list_cases()

    @app.get("/runs")
    def runs():
        return list_runs(s.runs_dir, db)

    @app.get("/runs/{run_id}")
    def run(run_id: str):
        out = get_run(s.runs_dir, db, run_id)
        if out is None:
            return JSONResponse({"status": "not found", "run_id": run_id}, status_code=404)
        return out

    return app


def main() -> None:
    """Container entrypoint: the app is built from the environment at start, never at import."""
    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    uvicorn.run("api.app:create_app", factory=True, host="0.0.0.0", port=8000)

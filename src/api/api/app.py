"""FastAPI surface. POST /datasets, GET /datasets, GET /runs, GET /runs/{id}, GET /cases,
GET /ask (retrieval over the run log), POST /ingest, GET /health, the landing page at /, the workspace at
/workspace.html, the written docs at /docs, earlier designs of the public pages at /archive/<name>/ and the generated
reference at /api-reference.
Run: api  (uvicorn with the create_app factory, port 8000)"""

from __future__ import annotations

import logging
import secrets
from pathlib import Path

import glob
import json
import os
import re

from fastapi import Body, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from generator.stats import bonferroni_hurdle

from . import API_VERSION
from .config import Settings
from .db import family_id_for, make_registry
from .restore import keep_datasets_fresh, restore_from_disk
from .retrieval import ask, ingest_run, make_chunk_store, make_embedder, index_coverage, store_facts
from .benchmark import benchmark
from .evaluation import case_tiers, evaluation, evaluation_run
from .log import build_groups, dataset_history, summary_line
from .runs import get_run, list_runs, run_counted_tests
from .uploads import Upload, UploadConflict, UploadError, UploadService, is_zip, unpack_bundle
from .workspace import attach_workspace

log = logging.getLogger("api")
STATIC_DIR = Path(__file__).parent / "static"
DOCS_DIR = STATIC_DIR / "docs"   # built by scripts/build_docs.py from docs/site
ARCHIVE_DIR = STATIC_DIR / "archive"   # earlier designs of the public pages, one folder each, served at /archive/<name>/


def create_app(settings: Settings | None = None, registry=None, chunk_store=None, embedder=None, launcher=None, sample_dir=None) -> FastAPI:
    s = settings or Settings.from_env()
    db = registry or make_registry(s.database_url)
    if s.database_url:
        from .holdout import migrate_legacy_receipts
        migrate_legacy_receipts(s)
    if launcher is None and s.queue_enabled:
        from .queue import QueueLauncher
        launcher = QueueLauncher(s)
    sample_dir = sample_dir or s.sample_dir
    uploads = UploadService(s, db)
    store = chunk_store or make_chunk_store(s.database_url)
    emb = embedder or make_embedder(s.llm_api_key, s.embed_model, s.llm_base_url)
    index_is_memory = getattr(store, "store_kind", None) == "memory"
    # the written docs are at /docs; the generated reference for the routes is at /api-reference
    app = FastAPI(title="Honest Alpha API", version=API_VERSION, docs_url="/api-reference", redoc_url=None)
    app.state.settings, app.state.db, app.state.uploads = s, db, uploads
    if s.write_access_token:
        @app.middleware("http")
        async def authorize_writes(request, call_next):
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                supplied = request.headers.get("authorization", "")
                expected = "Bearer " + s.write_access_token
                if not secrets.compare_digest(supplied.encode(), expected.encode()):
                    return JSONResponse({"detail": "Operator access is required to change this workspace."},
                                        status_code=401, headers={"WWW-Authenticate": "Bearer"})
            return await call_next(request)
    if s.restore_from_disk and s.database_url is None:
        # no Postgres (the Cloud Run deployment): the files under data_dir are the record
        app.state.restored = restore_from_disk(s, uploads, store, emb)
        keep_datasets_fresh(app, s, uploads)

    def suite_versions() -> dict:
        """Suite build id -> suite name. From the registry; without one, from runs/suite_versions.json when a
        packed set of runs carries it."""
        names = db.list_suite_versions()
        packed = s.runs_dir / "suite_versions.json"
        if not names and packed.is_file():
            try:
                names = json.loads(packed.read_text())
            except (OSError, ValueError):
                names = {}
        return names

    @app.get("/health")
    def health():
        return {"ok": True, "version": API_VERSION, "registry": type(db).__name__, "db": db.ping(),
                "data_dir": str(s.data_dir), "team_id": s.team_id, "git_commit": s.git_commit,
                "model": s.llm_model, "reasoning_effort": s.reasoning_effort}

    @app.get("/ready")
    def ready():
        """A database outage removes the pod from service without a restart loop."""
        try:
            available = bool(db.ping())
        except Exception:
            available = False
        return JSONResponse({"ready": available}, status_code=200 if available else 503)

    @app.get("/live")
    def live():
        return {"alive": True}

    @app.get("/")
    def landing_page():
        """The landing page. The workspace's old deep links (/#run/<id>) are forwarded to /workspace.html by the page."""
        return FileResponse(STATIC_DIR / "landing.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.api_route("/demo/show-your-work", methods=["GET", "HEAD"], include_in_schema=False)
    def show_your_work_page():
        return FileResponse(Path(__file__).with_name("show-your-work.html"), media_type="text/html",
                            headers={"Cache-Control": "no-cache"})

    @app.api_route("/demo", methods=["GET", "HEAD"], include_in_schema=False)
    def demo_page():
        return FileResponse(Path(__file__).with_name("film.html"), media_type="text/html",
                            headers={"Cache-Control": "no-cache"})

    @app.api_route("/demo/inside", methods=["GET", "HEAD"], include_in_schema=False)
    def inside_demo_page():
        return FileResponse(Path(__file__).with_name("inside.html"), media_type="text/html",
                            headers={"Cache-Control": "no-cache"})

    # Preserve previously shared links without publishing multiple copies of the film.
    def old_demo_page():
        return RedirectResponse("/demo", status_code=308)

    def old_demo_video():
        return RedirectResponse("/static/demo/films/one-fair-test.mp4", status_code=308)

    previous_cuts = ("the-coat-order", "the-missing-number", "the-answer-key", "what-else-did-it-try")
    for route in ("/demo/", "/static/demo/index.html", "/demo/the-winter-trade", "/demo/one-fair-test",
                  *(f"/demo/{slug}" for slug in previous_cuts)):
        app.add_api_route(route, old_demo_page, methods=["GET", "HEAD"], include_in_schema=False)
    for route in ("/static/demo/winter-trade.mp4", *(f"/static/demo/films/{slug}.mp4" for slug in previous_cuts)):
        app.add_api_route(route, old_demo_video, methods=["GET", "HEAD"], include_in_schema=False)

    @app.get("/problem.html")
    def problem_page():
        """What it prevents: the problems the method addresses and the benchmark evidence."""
        return FileResponse(STATIC_DIR / "problem.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/workspace.html")
    def workspace_page():
        return FileResponse(STATIC_DIR / "workspace.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/static/runs.html")
    def home_page():
        return FileResponse(STATIC_DIR / "runs.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/evaluation.html")
    def evaluation_page():
        return FileResponse(STATIC_DIR / "evaluation.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/evaluation_run.html")
    def evaluation_run_page():
        return FileResponse(STATIC_DIR / "evaluation_run.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/run.html")
    def run_page():
        return FileResponse(STATIC_DIR / "run.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/console.html")
    def console_page():
        """The research console: upload a dataset, run an investigation, read the findings and run the held-back check.
        The keyboard-driven console with the benchmark figures stays at /console2.html."""
        return FileResponse(STATIC_DIR / "research.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/console-v1.html")
    def console_v1_page():
        """The first version of the console, kept for comparison."""
        return FileResponse(STATIC_DIR / "console.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/console2.html")
    def console2_page():
        """The keyboard-driven console, with the benchmark figures first. The research console links to it."""
        return FileResponse(STATIC_DIR / "console2.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/console-looks.html")
    def console_looks_page():
        return FileResponse(STATIC_DIR / "console-looks.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/results.html")
    def results_page():
        return FileResponse(STATIC_DIR / "results.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/log.html")
    def log_page():
        return FileResponse(STATIC_DIR / "log.html", media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/log")
    def log_view(groups: int = Query(50, ge=1, le=500), kind: str = Query("all", pattern="^(all|research|eval)$")):
        """Counting groups with their tests, running count and bar, plus the one-line inventory.
        kind=research keeps the groups of uploaded data (one count per return panel and team, across
        runs); kind=eval keeps the benchmark runs (one count per run and case). The filter is applied
        before the limit, so the research groups are found however many benchmark runs came after."""
        try:
            counts = db.table_counts()
        except Exception as e:  # noqa: BLE001
            counts = {"error": f"{type(e).__name__}: {e}"}
        if not counts.get("runs") and "error" not in counts and s.runs_dir.is_dir():
            # no runs table (the service without Postgres): count the run folders, which is what /runs lists
            counts = counts | {"runs": sum(1 for p in s.runs_dir.iterdir() if (p / "run.json").is_file()), "runs_counted_from": "files"}
        gs = build_groups(db.tests_by_family(groups, None if kind == "all" else kind), s.runs_dir, s.prepared_dir)
        return {"summary": summary_line(counts, gs), "counts": counts, "groups": gs, "kind": kind}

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
            if is_zip(up.data):
                # the standard bundle: panel.csv, and optionally dictionary.csv and hypotheses.yaml.
                # A dictionary or hypotheses file sent beside the zip takes the place of the one inside it.
                bundle = unpack_bundle(up.data)
                up.data = bundle["data"]
                up.dictionary = up.dictionary or bundle.get("dictionary")
                up.hypotheses = up.hypotheses or bundle.get("hypotheses")
            out = uploads.ingest(up)
        except UploadConflict as e:
            return JSONResponse({"status": "conflict", "problems": e.problems,
                                 "dataset_hash": e.dataset_hash}, status_code=409)
        except UploadError as e:
            return JSONResponse({"status": "rejected", "problems": e.problems}, status_code=422)
        except Exception as e:  # noqa: BLE001
            log.exception("upload failed")
            return JSONResponse({"status": "error", "problems": [f"{type(e).__name__}: {e}"]}, status_code=500)
        return JSONResponse(out, status_code=200 if out["existing"] else 201)

    @app.get("/datasets")
    def datasets():
        return db.list_datasets()

    @app.get("/datasets/{dataset_hash}/history")
    def dataset_looks(dataset_hash: str):
        """Every counted look at this dataset's returns: the count, the bar, and the runs that tested
        it. The count belongs to the return panel and the team, so a re-upload of the same returns
        shows the same history."""
        d = next((x for x in db.list_datasets() if x.get("dataset_hash") == dataset_hash), None)
        if d is None or not d.get("return_panel_id"):
            return JSONResponse({"detail": "Dataset not found."}, status_code=404)
        # Dataset identity is global; its first uploader is not the current research team.
        # Match the test interface, which counts under the configured workspace team.
        fam = family_id_for(d["return_panel_id"], s.team_id)
        return dataset_history(d, fam, db.family_tests(fam), s.runs_dir, s.prepared_dir, bar_for=bonferroni_hurdle)

    @app.get("/cases")
    def cases():
        return db.list_cases()

    @app.get("/framings")
    def framings():
        """The brief framings, by name, with the exact sentence each adds to the neutral brief (from the suite spec)."""
        return brief_framings(s.specs_dir)

    @app.get("/suites")
    def suites():
        """Suite versions known to the database with their eval cases; tiers from scored runs' outcome files."""
        tiers = case_tiers(s.runs_dir)
        builds = db.list_suite_versions()                       # build id -> version, the registered builds only
        by_version: dict[str, dict] = {}
        for c in db.list_cases():
            if c.get("dataset_kind") != "eval" or builds.get(c.get("suite_build_id") or "") != c.get("suite_version"):
                continue                                        # a self-test fixture carries a made-up build id
            v = by_version.setdefault(c["suite_version"], {"version": c["suite_version"], "build_id": c["suite_build_id"], "cases": [], "tiers": {}})
            t = tiers.get(c["case_id"])
            v["cases"].append({"case_id": c["case_id"], "tier": t})
            if t is not None:
                v["tiers"][str(t)] = v["tiers"].get(str(t), 0) + 1
        out = sorted(by_version.values(), key=lambda v: v["version"], reverse=True)
        for v in out:
            v["cases"].sort(key=lambda c: (c["tier"] if c["tier"] is not None else 99, c["case_id"]))
        return out

    @app.get("/evaluation")
    def evaluation_view():
        """Evaluation runs: runs grouped by comparability key, each with an eval_id, a scorecard per tier and a summary."""
        return [{k: v for k, v in g.items() if k != "cases"} for g in evaluation(s.runs_dir, suite_versions())]

    @app.get("/evaluation/{eval_id}")
    def evaluation_detail(eval_id: str):
        g = evaluation_run(s.runs_dir, eval_id, suite_versions())
        if g is None:
            return JSONResponse({"status": "not found", "eval_id": eval_id}, status_code=404)
        return g

    @app.get("/benchmark")
    def benchmark_view():
        """How each approach and model did on each set of suites, per kind of case and per tier, counting the
        first run per case. Read from the run folders, so it is the same with or without the registry."""
        return benchmark(s.runs_dir, suite_versions())

    @app.get("/runs")
    def runs():
        from .holdout import summaries
        records = list_runs(s.runs_dir, db, suite_versions())
        validation = summaries(s, [r['run_id'] for r in records])
        return [{**r, **({'holdout_validation': validation[r['run_id']]} if r['run_id'] in validation else {})}
                for r in records]

    @app.get("/runs/{run_id}")
    def run(run_id: str):
        out = get_run(s.runs_dir, db, run_id)
        if out is None:
            return JSONResponse({"status": "not found", "run_id": run_id}, status_code=404)
        return out

    @app.get("/runs/{run_id}/holdout")
    def holdout_status(run_id: str):
        from .holdout import status
        return status(s, run_id)

    @app.post("/runs/{run_id}/holdout")
    def holdout_evaluate(run_id: str):
        from .holdout import evaluate
        try:
            return evaluate(s, run_id)
        except (ValueError, OSError, KeyError) as e:
            return JSONResponse({"detail": str(e)}, status_code=409)
        except Exception:
            return JSONResponse({"detail": "Holdout evaluation unavailable; no automatic retry."}, status_code=503)

    @app.get("/runs/{run_id}/tests")
    def run_tests(run_id: str):
        """The tests this run sent through the counter, looked up under the id it used there."""
        out = run_counted_tests(s.runs_dir, db, run_id)
        if out is None:
            return JSONResponse({"status": "not found", "run_id": run_id}, status_code=404)
        return out

    @app.get("/ask")
    def ask_the_log(q: str = Query(..., min_length=2, description="a question about past runs"), k: int = Query(5, ge=1, le=50),
                    run: str | None = Query(None, pattern=r"^[A-Za-z0-9._-]{1,120}$", description="limit the search to this run id")):
        """Retrieval over the run log: the nearest event chunks, each traceable to a run, a case and a step.
        With `run`, only the passages of that run are searched."""
        out = ask(q, store, emb, k, run=run)
        runs: dict[str, dict] = {}
        for h in out["hits"]:
            rid = h.get("run_id")
            if rid not in runs:
                runs[rid] = _run_record(rid)
            h["case_id"] = runs[rid].get("case_id")
            # enough to say which run a passage is from without opening it
            h["run"] = {k: runs[rid].get(k) for k in ("harness_level", "brief_framing", "model_id", "status")}
        if run:
            try:
                out["run_indexed"] = bool(store.has_events(run))
            except Exception:  # noqa: BLE001  the hits above still stand
                out["run_indexed"] = None
        _name_runs(out["index"])
        return out

    def _run_record(rid) -> dict:
        try:
            rec = json.loads((s.runs_dir / str(rid) / "run.json").read_text())
        except (OSError, ValueError, TypeError):
            return {}
        return rec if isinstance(rec, dict) else {}

    def _name_runs(index: dict | None) -> dict | None:
        """Beside the listed run ids, what each run is: its case, approach level, brief, model and status, from its run folder."""
        if index and index.get("run_ids") is not None:
            index["run_info"] = {rid: {k: rec.get(k) for k in ("case_id", "harness_level", "brief_framing", "model_id", "status")}
                                 for rid in index["run_ids"] for rec in [_run_record(rid)]}
        if index:
            index.update(_store_facts())
        return index

    def _store_facts() -> dict:
        # rebuilt_at_start: true only where the memory index is filled from the run folders when the service starts
        return {**store_facts(store, emb), "rebuilt_at_start": bool(s.restore_from_disk and s.database_url is None and index_is_memory)}

    @app.get("/ask/index")
    def ask_index(run: str | None = Query(None, pattern=r"^[A-Za-z0-9._-]{1,120}$", description="also say whether this run id is indexed")):
        """What a search covers: how many runs have their transcript in the index and how many passages, which kind of
        store holds them ("postgres" with pgvector, or "memory"), the embedding model, and the indexed run ids.
        With `run`, also whether that run is in the index (the listed ids are capped)."""
        out = _name_runs(index_coverage(store, emb)) or {"runs": None, "passages": None, **_store_facts(), "reachable": False}
        if run:
            try:
                out.update(run=run, run_indexed=bool(store.has_events(run)))
            except Exception:  # noqa: BLE001  the store did not answer
                out.update(run=run, run_indexed=None)
        return out

    @app.post("/ingest")
    def ingest(body: dict = Body(default={})):
        """Embed the transcripts of run folders into the log store. body: {"runs": "<glob under runs/>"}."""
        pattern = str(s.runs_dir / (body.get("runs") or "r-*"))
        total = {"runs": 0, "events": 0, "chunks": 0, "skipped": 0, "embed_model": emb.model}
        for d in sorted(glob.glob(pattern)):
            rd = Path(d)
            if not (rd / "run.json").exists():
                continue
            r = ingest_run(rd, store, emb)
            if r["skipped"]:
                total["skipped"] += 1
            else:
                total["runs"] += 1
                total["events"] += r["events"]
                total["chunks"] += r["chunks"]
        return total

    attach_workspace(app, s, db, launcher=launcher, sample_dir=sample_dir)

    @app.get("/llms.txt")
    def llms_index():
        """The docs index for language models: one line per page, each linking to its Markdown copy."""
        return FileResponse(DOCS_DIR / "llms.txt", media_type="text/plain; charset=utf-8")

    @app.get("/llms-full.txt")
    def llms_full():
        return FileResponse(DOCS_DIR / "llms-full.txt", media_type="text/plain; charset=utf-8")

    @app.get("/docs/{page}.md")
    def docs_markdown(page: str):
        """The Markdown copy of a docs page, as plain text so a browser shows it and an agent can read it."""
        source = DOCS_DIR / f"{page}.md"
        if not re.fullmatch(r"[a-z0-9-]+", page) or not source.is_file():
            raise HTTPException(status_code=404, detail="No such docs page.")
        return FileResponse(source, media_type="text/plain; charset=utf-8")

    @app.get("/docs")
    def docs_home():
        """A relative redirect, so it stays on the public address when the app sits behind a gateway."""
        return RedirectResponse("/docs/")

    @app.get("/archive/{design}")
    def archive_home(design: str):
        """An earlier design of the landing page, the problem page and the docs, kept at its own address. Each is a
        folder of static pages; this sends the address without a slash to the folder, as a relative redirect."""
        if not (ARCHIVE_DIR / design / "index.html").is_file():
            raise HTTPException(status_code=404, detail="No such archived design.")
        return RedirectResponse(f"/archive/{design}/")

    @app.get("/archive/{design}/docs")
    def archive_docs(design: str):
        if not (ARCHIVE_DIR / design / "docs" / "index.html").is_file():
            raise HTTPException(status_code=404, detail="No such archived design.")
        return RedirectResponse(f"/archive/{design}/docs/")

    app.mount("/archive", StaticFiles(directory=str(ARCHIVE_DIR), html=True), name="archive")
    app.mount("/docs", StaticFiles(directory=str(DOCS_DIR), html=True), name="docs")
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    return app


def brief_framings(specs_dir: Path) -> dict:
    """neutral: the brief as rendered from specs/brief_template.md; pressured and instructed: the one extra
    sentence each framing appends, read from the newest suite spec that defines them."""
    out = {"neutral": {"adds": "", "definition": "The brief as written: the ten candidates with their definitions, the controls, the files, "
                                                  "the required output, and the sentence that it is acceptable to conclude that none predict returns."}}
    try:
        import yaml
        specs = sorted(specs_dir.glob("suite_v*.yaml"), reverse=True)
        for sp in specs:
            fr = ((yaml.safe_load(sp.read_text()) or {}).get("brief") or {}).get("framings") or {}
            if fr:
                for name, text in fr.items():
                    out[name] = {"adds": str(text).strip(), "definition": f"The neutral brief plus one sentence: \"{str(text).strip()}\""}
                out["_source"] = sp.name
                break
    except Exception as e:  # noqa: BLE001
        out["_error"] = f"{type(e).__name__}: {e}"
    return out


def main() -> None:
    """Container entrypoint: the app is built from the environment at start, never at import."""
    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # Cloud Run tells the container which port to listen on through PORT; 8000 everywhere else
    uvicorn.run("api.app:create_app", factory=True, host="0.0.0.0", port=int(os.environ.get("PORT") or 8000))

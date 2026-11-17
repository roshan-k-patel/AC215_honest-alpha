#!/usr/bin/env python3
"""Serve the frontend with real upload preparation and optional local baseline runs.

Run with the API service's Python environment. Storage is separate from the MS2
demo by default. --agent-python enables fresh model runs using existing settings;
without it, recorded examples and uploads work and launch is explicitly disabled.
This is a single-process, loopback-only development adapter. It does not stand in for a cloud queue.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/api"), str(ROOT / "src/generator")]

from api.app import create_app
from api.config import Settings
from api.db import MemoryRegistry
from api.uploads import UploadService
from api.retrieval import HashEmbedder, MemoryChunkStore, ingest_run


def write_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2) + "\n")
    temp.replace(path)


def env_file(path):
    values = {}
    if path:
        for line in Path(path).read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() and not key.lstrip().startswith("#"):
                values[key.strip()] = value.strip().strip("\"'")
    return values


class LocalBaselineLauncher:
    def __init__(self, settings, python, model, key, base_url=None, effort="medium", on_complete=None):
        self.settings, self.python, self.model = settings, str(python), model
        self.key, self.base_url, self.effort = key, base_url, effort
        self.lock = threading.Lock()
        self.active = None
        self.on_complete = on_complete

    def start(self, dataset, request_id):
        runs = self.settings.runs_dir
        runs.mkdir(parents=True, exist_ok=True)
        with self.lock:
            for p in runs.glob("*/launch.json"):
                receipt = json.loads(p.read_text())
                if receipt["request_id"] == request_id:
                    if receipt["dataset_hash"] != dataset["dataset_hash"]:
                        raise ValueError("This launch request belongs to another dataset.")
                    return {"run_id": p.parent.name, "existing": True}
            if self.active:
                raise ValueError("Another investigation is running. Open it from Investigations and wait for it to finish.")
            # An interrupted server may have left a child running. Never infer it is safe to repeat.
            for p in runs.glob("*/launch.json"):
                receipt = json.loads(p.read_text())
                if receipt.get("state") in {"running", "uncertain"}:
                    raise ValueError("An earlier launch has no completion receipt. Inspect that investigation before starting another.")
            case = self.settings.prepared_dir / dataset["dataset_hash"] / "cases" / dataset["case_id"]
            if not (case / "case.json").is_file():
                raise ValueError("Prepared dataset files are unavailable. Upload the dataset again.")
            run_id = "r-" + uuid.uuid4().hex[:12]
            folder = runs / run_id
            folder.mkdir()
            summary = {"run_id": run_id, "case_id": dataset["case_id"], "harness_level": "a",
                       "brief_framing": "neutral", "model_id": self.model, "status": "running",
                       "started": dt.datetime.now(dt.timezone.utc).isoformat(), "claim_valid": None,
                       "dataset_fingerprint": dataset.get("prepare_manifest", {}).get("dataset_fingerprint")}
            receipt = {"request_id": request_id, "dataset_hash": dataset["dataset_hash"], "state": "running"}
            write_json(folder / "launch.json", receipt)
            write_json(folder / "run.json", summary)
            self.active = run_id
            threading.Thread(target=self._execute, args=(case, folder, summary, receipt), daemon=True).start()
            return {"run_id": run_id, "existing": False}

    def _execute(self, case, folder, summary, receipt):
        proc = None
        error = None
        code = None
        try:
            env = dict(os.environ, LLM_API_KEY=self.key, LLM_MODEL=self.model,
                       LLM_REASONING_EFFORT=self.effort, OPENHANDS_SUPPRESS_BANNER="1",
                       PYTHONPATH=str(ROOT / "src/baseline"),
                       PATH=str(Path(self.python).parent) + os.pathsep + os.environ.get("PATH", ""))
            if self.base_url:
                env["LLM_BASE_URL"] = self.base_url
            else:
                env.pop("LLM_BASE_URL", None)
            command = [self.python, "-m", "baseline.run_case", "--case-dir", str(case),
                       "--out-dir", str(folder), "--run-id", summary["run_id"],
                       "--time-cap-min", "8", "--max-iterations", "40"]
            with (folder / "execution.log").open("w") as log:
                proc = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                        start_new_session=True)
                receipt["pid"] = proc.pid
                write_json(folder / "launch.json", receipt)
                code = proc.wait(timeout=540)
            result = json.loads((folder / "run.json").read_text())
            if result.get("status") == "running":
                error = f"The agent exited without a result (exit {code}). Inspect execution.log on the server."
            elif code and result.get("status") == "done":
                error = f"The agent process failed after writing its result (exit {code})."
        except subprocess.TimeoutExpired:
            error = "The investigation exceeded its runtime limit. Its partial work is preserved."
        except Exception as e:
            error = f"Unable to complete the investigation ({type(e).__name__}). Inspect execution.log on the server."
        finally:
            try:
                if proc and proc.poll() is None:
                    try:
                        os.killpg(proc.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass  # process exited between poll and signal
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL)
                        proc.wait(timeout=5)
            except (OSError, subprocess.SubprocessError):
                error = "The process could not be confirmed stopped. Inspect its execution log before another launch."
            uncertain = proc is not None and proc.poll() is None
            if error:
                # Preserve the agent's original report; launcher effects have their own receipt.
                receipt["process_error"] = error
            receipt.update(state="uncertain" if uncertain else "finished", exit_code=code,
                           ended=dt.datetime.now(dt.timezone.utc).isoformat())
            write_json(folder / "launch.json", receipt)
            with self.lock:
                self.active = summary["run_id"] if uncertain else None
            if self.on_complete and not uncertain:
                try:
                    self.on_complete(folder)
                except Exception:
                    # Search indexing must not change the investigation's recorded outcome.
                    logging.getLogger(__name__).exception("Could not index completed investigation")


def build_app(args):
    data = Path(args.data_dir).resolve()
    settings = Settings(data_dir=data, specs_dir=ROOT / "specs", schemas_dir=ROOT / "schemas",
                        database_url=None, team_id="frontend-preview")
    registry = MemoryRegistry()
    uploads = UploadService(settings, registry)
    # Reconstitute the preview registry from durable upload manifests on restart.
    for p in settings.uploads_dir.glob("*/upload_manifest.json"):
        prepared = settings.prepared_dir / p.parent.name / "prepare_manifest.json"
        if prepared.is_file():
            uploads._register(p.parent.name, json.loads(p.read_text()), json.loads(prepared.read_text()))
    if not args.empty:
        for source in (ROOT / "docs/demo/recorded/rehearsal-2026-10-21", ROOT / "evidence/v2"):
            # The rehearsal recording lives on the demo branch only; seed what is present.
            if not (source / "run.json").is_file():
                continue
            run = json.loads((source / "run.json").read_text())
            folder = settings.runs_dir / run["run_id"]
            if folder.exists():
                continue
            folder.mkdir(parents=True)
            # Copy original evidence, adding its provenance only to the preview's run metadata.
            for name in ("claim.json", "outcome.json", "transcript.jsonl"):
                if (source / name).is_file():
                    (folder / name).write_bytes((source / name).read_bytes())
            run["recorded_example"] = {"source": str(source.relative_to(ROOT)), "recorded_at": run.get("started")}
            write_json(folder / "run.json", run)
    store, embedder = MemoryChunkStore(), HashEmbedder()
    for folder in settings.runs_dir.glob("*"):
        if (folder / "run.json").is_file():
            try:
                run = json.loads((folder / "run.json").read_text())
                if run.get("status") != "running":
                    ingest_run(folder, store, embedder)
            except (ValueError, TypeError, AttributeError, OSError):
                logging.getLogger(__name__).warning("Records could not be indexed for %s; original files retained", folder.name)
    launcher = None
    if args.agent_python:
        values = env_file(args.config)
        values.update(env_file(args.secrets_file))
        model = args.model or os.environ.get("LLM_MODEL") or values.get("LLM_MODEL")
        key = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY") or values.get("LLM_API_KEY")
        if not model or not key:
            raise SystemExit("Live launch requires LLM_MODEL and an existing LLM_API_KEY or OPENAI_API_KEY.")
        # Preserve the virtualenv executable path: resolving its symlink bypasses the venv.
        launcher = LocalBaselineLauncher(settings, Path(args.agent_python).absolute(), model, key,
                                         values.get("LLM_BASE_URL") or None,
                                         values.get("LLM_REASONING_EFFORT") or "medium",
                                         on_complete=lambda folder: ingest_run(folder, store, embedder))
    app = create_app(settings, registry=registry, chunk_store=store, embedder=embedder, launcher=launcher,
                     sample_dir=ROOT / "src/generator/examples/user_upload")
    # The preview starts a shell-capable local agent. Reject unrelated browser origins
    # and Host names, including a remote domain rebound to the loopback address.
    from starlette.middleware.trustedhost import TrustedHostMiddleware
    from starlette.responses import JSONResponse
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])

    @app.middleware("http")
    async def same_origin(request, call_next):
        origin = request.headers.get("origin")
        if origin and origin != f"{request.url.scheme}://{request.headers.get('host')}":
            return JSONResponse({"detail": "Use the local Honest Alpha page to access this preview."}, status_code=403)
        return await call_next(request)

    return app


if __name__ == "__main__":
    import uvicorn
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18770)
    parser.add_argument("--data-dir", default=str(ROOT / "data/frontend-preview"))
    parser.add_argument("--agent-python", help="Existing baseline virtualenv Python; enables real model runs.")
    parser.add_argument("--config", help="Existing .env with model settings")
    parser.add_argument("--secrets-file", help="Existing private secrets file; never copied")
    parser.add_argument("--model")
    parser.add_argument("--empty", action="store_true", help="Do not seed recorded examples")
    args = parser.parse_args()
    uvicorn.run(build_app(args), host="127.0.0.1", port=args.port, log_level="info")

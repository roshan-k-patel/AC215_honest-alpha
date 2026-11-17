"""Start-up restore for a service that runs without Postgres (the Cloud Run deployment).

Without DATABASE_URL the registry and the search index live in memory and are empty at every
start. The files under data_dir are the durable record: uploads/<sha256>/upload_manifest.json,
prepared/<sha256>/prepare_manifest.json and runs/<run_id>/. With RESTORE_FROM_DISK=1 the app
rebuilds both stores from those files when it starts, so a restart loses nothing that is on
disk. In the cloud data_dir is a mounted bucket.

Three steps, each safe to repeat:
  seed_runs         copy the recorded runs baked into the image into runs/, once, when runs/ is empty
  restore_datasets  register every prepared upload found on disk
  restore_index     embed the transcripts of finished runs into the search index

Several instances can serve one bucket, each with its own registry. keep_datasets_fresh rescans
the manifests before a dataset listing, at most once every restore_refresh_seconds, so an upload
taken by one instance shows on the others.

Not restored: counted tests and suite versions. Those exist only in Postgres, and nothing writes
them in a deployment that starts no runs.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path

from .config import Settings
from .retrieval import ChunkStore, Embedder, ingest_run
from .uploads import MANIFEST_FILE, UploadService

log = logging.getLogger("api.restore")

SEED_FILES = ("claim.json", "outcome.json", "transcript.jsonl")
FRESH_PATHS = ("/datasets", "/cases")
TESTS_FILE = "registry_tests.jsonl"


def seed_runs(seed_dir: Path | None, runs_dir: Path) -> list[str]:
    """Copy each recorded run under seed_dir into runs_dir/<run_id>/. Does nothing when runs_dir
    already holds a run, so a seeded folder is never overwritten or re-created after a delete."""
    if seed_dir is None or not seed_dir.is_dir() or any(runs_dir.glob("*/run.json")):
        return []
    copied = []
    for source in sorted(p for p in seed_dir.iterdir() if (p / "run.json").is_file()):
        run = json.loads((source / "run.json").read_text())
        folder = runs_dir / run["run_id"]
        folder.mkdir(parents=True, exist_ok=True)
        for name in SEED_FILES:
            if (source / name).is_file():
                (folder / name).write_bytes((source / name).read_bytes())
        # the page labels these as recorded results; no run is started on this service
        run["recorded_example"] = {"source": source.name, "recorded_at": run.get("started")}
        (folder / "run.json").write_text(json.dumps(run, indent=1))
        copied.append(run["run_id"])
    return copied


def restore_datasets(settings: Settings, uploads: UploadService) -> int:
    """Register every upload that has both manifests on disk. Registration is idempotent."""
    n = 0
    if not settings.uploads_dir.is_dir():
        return n
    for manifest_path in sorted(settings.uploads_dir.glob(f"*/{MANIFEST_FILE}")):
        digest = manifest_path.parent.name
        prepared_path = settings.prepared_dir / digest / "prepare_manifest.json"
        if not prepared_path.is_file():
            continue
        try:
            uploads._register(digest, json.loads(manifest_path.read_text()), json.loads(prepared_path.read_text()))
            n += 1
        except (OSError, ValueError, KeyError, TypeError) as e:
            log.warning("dataset %s not restored: %s: %s", digest[:12], type(e).__name__, e)
    return n


def restore_index(settings: Settings, store: ChunkStore, embedder: Embedder) -> dict:
    """Embed the transcripts of finished runs. A run that cannot be read or embedded is skipped
    and logged; the service still starts."""
    out = {"runs": 0, "chunks": 0, "failed": 0}
    source = settings.restore_index_dir or settings.runs_dir
    if not source.is_dir():
        return out
    for folder in sorted(source.iterdir()):
        if not (folder / "run.json").is_file():
            continue
        try:
            if json.loads((folder / "run.json").read_text()).get("status") == "running":
                continue
            r = ingest_run(folder, store, embedder)
            if not r["skipped"]:
                out["runs"] += 1
                out["chunks"] += r["chunks"]
        except Exception as e:  # noqa: BLE001  (a bad transcript or an embedding error must not stop the start)
            out["failed"] += 1
            log.warning("run %s not indexed: %s: %s", folder.name, type(e).__name__, e)
    return out


def restore_tests(settings: Settings, registry) -> int:
    """Load the counted tests from runs/registry_tests.jsonl into an empty memory registry: one test row per
    line, as the tests table holds them, oldest first. A packed set of runs carries this file so the ledger,
    a dataset's test count and a run's tests read the same on a service without Postgres."""
    path = settings.runs_dir / TESTS_FILE
    tests = getattr(registry, "tests", None)
    if not path.is_file() or not isinstance(tests, list) or tests:
        return 0
    with path.open() as f:
        for line in f:
            if line.strip():
                tests.append(json.loads(line))
    return len(tests)


def restore_from_disk(settings: Settings, uploads: UploadService, store: ChunkStore, embedder: Embedder) -> dict:
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    seeded = seed_runs(settings.seed_runs_dir, settings.runs_dir)
    out = {"seeded_runs": seeded, "datasets": restore_datasets(settings, uploads),
           "tests": restore_tests(settings, uploads.db),
           "index": restore_index(settings, store, embedder)}
    log.info("restored from %s: %s", settings.data_dir, out)
    return out


def keep_datasets_fresh(app, settings: Settings, uploads: UploadService) -> None:
    """Before a GET of /datasets or /cases, rescan the manifests on disk if the last scan is older
    than restore_refresh_seconds."""
    from starlette.concurrency import run_in_threadpool

    state = {"at": time.monotonic()}
    lock = threading.Lock()

    def rescan() -> None:
        with lock:
            if time.monotonic() - state["at"] < settings.restore_refresh_seconds:
                return
            state["at"] = time.monotonic()
        restore_datasets(settings, uploads)

    @app.middleware("http")
    async def _fresh(request, call_next):
        if request.method == "GET" and request.url.path in FRESH_PATHS:
            await run_in_threadpool(rescan)
        return await call_next(request)

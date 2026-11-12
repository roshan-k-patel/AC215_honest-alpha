"""api-cli ingest-runs --runs '/data/runs/r-*'     events and embedded chunks for each run folder
api-cli ask "question" [--k 5]                    the nearest chunks, as JSON

Runs inside the api container (same settings and database as the service), or on the host with
DATA_DIR and DATABASE_URL set. Without LLM_API_KEY the hashing embedder is used, which is for
tests; a real store should be built with the OpenAI embedder so questions and stored text share
one embedding model (the model name is stored on every chunk).
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

from .config import Settings
from .retrieval import ask, ingest_run, make_chunk_store, make_embedder


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="api-cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("ingest-runs")
    i.add_argument("--runs", default=None, help="glob of run folders (default: every folder under DATA_DIR/runs)")
    q = sub.add_parser("ask")
    q.add_argument("question")
    q.add_argument("--k", type=int, default=5)
    a = ap.parse_args(argv)

    s = Settings.from_env()
    store = make_chunk_store(s.database_url)
    embedder = make_embedder(s.llm_api_key, s.embed_model, s.llm_base_url)
    if a.cmd == "ingest-runs":
        pattern = a.runs or str(s.runs_dir / "r-*")
        total = {"runs": 0, "events": 0, "chunks": 0, "skipped": 0}
        for d in sorted(glob.glob(pattern)):
            rd = Path(d)
            if not (rd / "run.json").exists():
                continue
            r = ingest_run(rd, store, embedder)
            if r["skipped"]:
                total["skipped"] += 1
            else:
                total["runs"] += 1
                total["events"] += r["events"]
                total["chunks"] += r["chunks"]
            print(json.dumps(r), file=sys.stderr)
        print(json.dumps({**total, "embed_model": embedder.model, "store": store.count()}))
        return 0
    print(json.dumps(ask(a.question, store, embedder, a.k), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

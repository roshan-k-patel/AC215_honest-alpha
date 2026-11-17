"""Retrieval over the run log: the "ask the log" flow (design note section 9; MS3 feature started
at MS2 as one documented retrieval flow).

Unit of storage: one event of a run (a command the model ran, the output it got, a message it
wrote, the system prompt), as a short text. Long events are split into overlapping windows of
CHUNK_CHARS characters, and each window is embedded and stored on its own, so a search returns a
few sentences to a screenful of text, never a whole run.

Flow: ingest_run reads data/runs/<id>/{run.json,transcript.jsonl}, writes the `events` rows and
the embedded `event_chunks` rows; ask() embeds the question the same way and returns the nearest
chunks by cosine distance, each with its run id, event number and kind, so an answer is traceable
to a specific moment in a specific run. Literature retrieval is excluded on purpose (decisions
log, 17 Oct): the store holds only what our own runs produced.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import numpy as np

CHUNK_CHARS = 1500
CHUNK_OVERLAP = 200
EMBED_DIM = 1536
EMBED_BATCH = 64
MAX_EVENT_CHARS = 20000   # an observation longer than this is cut; the full event stays in the events row


# ---------------------------------------------------------------- embedders
class Embedder(Protocol):
    model: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class OpenAIEmbedder:
    """POST /v1/embeddings on an OpenAI-compatible endpoint, with the same key as the model runs."""

    def __init__(self, api_key: str, model: str = "text-embedding-3-small", base_url: str | None = None, dim: int = EMBED_DIM):
        self.api_key, self.model, self.dim = api_key, model, dim
        self.base = (base_url or "https://api.openai.com/v1").rstrip("/")

    def embed(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for i in range(0, len(texts), EMBED_BATCH):
            body = json.dumps({"model": self.model, "input": texts[i:i + EMBED_BATCH], "dimensions": self.dim}).encode()
            req = urllib.request.Request(f"{self.base}/embeddings", data=body, method="POST",
                                         headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)["data"]
            out.extend([d["embedding"] for d in sorted(data, key=lambda d: d["index"])])
        return out


class HashEmbedder:
    """Deterministic bag-of-words hashing into EMBED_DIM buckets, unit length. For tests and offline
    runs: cosine similarity then measures word overlap, which is enough to check the flow."""

    model = "hash-bow-v1"

    def __init__(self, dim: int = EMBED_DIM):
        self.dim = dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = np.zeros(self.dim)
            for tok in re.findall(r"[a-z0-9_]+", t.lower()):
                v[int(hashlib.md5(tok.encode()).hexdigest(), 16) % self.dim] += 1.0
            n = np.linalg.norm(v)
            out.append((v / n if n else v).tolist())
        return out


# ---------------------------------------------------------------- text per event, chunking
def event_text(kind: str, ev: dict) -> str:
    """A readable line for one transcript event. Secrets never appear: the transcript holds no keys."""
    if kind == "SystemPromptEvent":
        return "system prompt: " + _text(ev.get("system_prompt"))
    if kind == "MessageEvent":
        msg = ev.get("llm_message") or {}
        return f"message from {msg.get('role') or ev.get('source') or 'unknown'}: " + _text(msg.get("content"))
    if kind == "ActionEvent":
        a = ev.get("action") or {}
        tool = ev.get("tool_name") or a.get("kind") or "action"
        if "command" in a:
            return f"action {tool}: {a['command']}"
        return f"action {tool}: " + json.dumps({k: v for k, v in a.items() if k != "kind"}, default=str)[:MAX_EVENT_CHARS]
    if kind == "ObservationEvent":
        return f"output of {ev.get('tool_name') or 'tool'}: " + _text(ev.get("observation"))
    return f"{kind}: " + json.dumps(ev, default=str)[:MAX_EVENT_CHARS]


def _text(x: Any) -> str:
    if x is None:
        return ""
    if isinstance(x, str):
        return x[:MAX_EVENT_CHARS]
    if isinstance(x, dict):
        if "content" in x:
            return _text(x["content"])
        if "text" in x:
            return _text(x["text"])
        return json.dumps(x, default=str)[:MAX_EVENT_CHARS]
    if isinstance(x, list):
        return "\n".join(_text(i) for i in x)[:MAX_EVENT_CHARS]
    return str(x)[:MAX_EVENT_CHARS]


def chunk_text(text: str, size: int = CHUNK_CHARS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = text.strip()
    if len(text) <= size:
        return [text] if text else []
    out, start = [], 0
    while start < len(text):
        out.append(text[start:start + size])
        if start + size >= len(text):
            break
        start += size - overlap
    return out


# ---------------------------------------------------------------- stores
@dataclass
class EventRow:
    run_id: str
    seq: int
    kind: str
    event: dict
    text: str


@dataclass
class ChunkRow:
    run_id: str
    seq: int
    chunk: int
    kind: str
    text: str
    embedding: list[float]
    embed_model: str


class ChunkStore(Protocol):
    def ensure_run(self, run: dict) -> None: ...
    def has_events(self, run_id: str) -> bool: ...
    def add_events(self, rows: list[EventRow]) -> int: ...
    def add_chunks(self, rows: list[ChunkRow]) -> int: ...
    def search(self, vector: list[float], k: int, run_id: str | None = None) -> list[dict]: ...
    def count(self) -> dict: ...


@dataclass
class MemoryChunkStore:
    runs: dict[str, dict] = field(default_factory=dict)
    events: list[EventRow] = field(default_factory=list)
    chunks: list[ChunkRow] = field(default_factory=list)
    store_kind = "memory"   # what /ask/index reports: this index lives in the process and is rebuilt from the run files at start

    def ensure_run(self, run: dict) -> None:
        self.runs.setdefault(run["run_id"], run)

    def has_events(self, run_id: str) -> bool:
        return any(e.run_id == run_id for e in self.events)

    def add_events(self, rows: list[EventRow]) -> int:
        self.events.extend(rows)
        return len(rows)

    def add_chunks(self, rows: list[ChunkRow]) -> int:
        self.chunks.extend(rows)
        return len(rows)

    def search(self, vector: list[float], k: int, run_id: str | None = None) -> list[dict]:
        chunks = [c for c in self.chunks if c.run_id == run_id] if run_id else self.chunks
        if not chunks:
            return []
        m = np.array([c.embedding for c in chunks])
        q = np.array(vector)
        sims = m @ q / (np.linalg.norm(m, axis=1) * np.linalg.norm(q) + 1e-12)
        order = np.argsort(-sims)[:k]
        return [{"run_id": chunks[i].run_id, "seq": chunks[i].seq, "chunk": chunks[i].chunk, "kind": chunks[i].kind,
                 "text": chunks[i].text, "score": round(float(sims[i]), 4)} for i in order]

    def count(self) -> dict:
        return {"runs": len(self.runs), "events": len(self.events), "chunks": len(self.chunks)}

    def indexed(self) -> dict:
        """What a search covers: the runs whose transcripts are in the store, and the passages cut from them."""
        return {"runs": len({e.run_id for e in self.events}), "passages": len(self.chunks)}

    def run_ids(self, limit: int) -> tuple[list[str], int]:
        """The runs that have passages in the store: the first `limit` ids in order, and how many there are."""
        ids = sorted({c.run_id for c in self.chunks})
        return ids[:limit], len(ids)

    def embed_models(self) -> list[str]:
        return sorted({c.embed_model for c in self.chunks})


class PostgresChunkStore:
    """Through the application role: insert and select on runs, events, event_chunks; no update or delete."""

    store_kind = "postgres"   # what /ask/index reports: rows in Postgres, with the embedding in a pgvector column

    def __init__(self, url: str):
        import psycopg  # noqa: F401

        self.url = url

    def _conn(self):
        import psycopg

        return psycopg.connect(self.url, autocommit=False)

    def ensure_run(self, run: dict) -> None:
        with self._conn() as c, c.transaction():
            if run.get("suite_build_id"):
                c.execute("insert into suite_versions (suite_version, suite_build_id) values ('v1', %s) on conflict do nothing", (run["suite_build_id"],))
            c.execute("insert into cases (case_id, suite_version, suite_build_id, dataset_kind, dataset_fingerprint) values (%s, %s, %s, %s, %s) on conflict do nothing",
                      (run["case_id"], "v1" if run.get("suite_build_id") else None, run.get("suite_build_id"),
                       "user" if str(run["case_id"]).startswith("u-") else "eval", run.get("dataset_fingerprint") or "fp1:" + "0" * 64))
            c.execute("insert into runs (run_id, case_id, harness_level, brief_framing, model_id, status) values (%s, %s, %s, %s, %s, %s) on conflict do nothing",
                      (run["run_id"], run["case_id"], run.get("harness_level") or "a", run.get("brief_framing") or "neutral",
                       run.get("model_id") or "unknown", "done" if run.get("status") == "done" else "failed"))

    def has_events(self, run_id: str) -> bool:
        with self._conn() as c:
            return c.execute("select exists(select 1 from event_chunks where run_id = %s)", (run_id,)).fetchone()[0]

    def add_events(self, rows: list[EventRow]) -> int:
        from psycopg.types.json import Jsonb

        with self._conn() as c, c.transaction():
            for r in rows:
                c.execute("insert into events (run_id, seq, kind, event, event_text) values (%s, %s, %s, %s, %s) on conflict do nothing",
                          (r.run_id, r.seq, r.kind, Jsonb(json.loads(json.dumps(r.event, default=str))), r.text))
        return len(rows)

    def add_chunks(self, rows: list[ChunkRow]) -> int:
        with self._conn() as c, c.transaction():
            for r in rows:
                c.execute("insert into event_chunks (run_id, seq, chunk, kind, text, embedding, embed_model) values (%s, %s, %s, %s, %s, %s::vector, %s) on conflict do nothing",
                          (r.run_id, r.seq, r.chunk, r.kind, r.text, _vec(r.embedding), r.embed_model))
        return len(rows)

    def search(self, vector: list[float], k: int, run_id: str | None = None) -> list[dict]:
        v = _vec(vector)
        with self._conn() as c:
            if run_id:
                rows = c.execute("select run_id, seq, chunk, kind, text, 1 - (embedding <=> %s::vector) as score "
                                 "from event_chunks where run_id = %s order by embedding <=> %s::vector limit %s", (v, run_id, v, k)).fetchall()
            else:
                rows = c.execute("select run_id, seq, chunk, kind, text, 1 - (embedding <=> %s::vector) as score "
                                 "from event_chunks order by embedding <=> %s::vector limit %s", (v, v, k)).fetchall()
        return [{"run_id": r[0], "seq": r[1], "chunk": r[2], "kind": r[3], "text": r[4], "score": round(float(r[5]), 4)} for r in rows]

    def count(self) -> dict:
        with self._conn() as c:
            return {"runs": c.execute("select count(*) from runs").fetchone()[0],
                    "events": c.execute("select count(*) from events").fetchone()[0],
                    "chunks": c.execute("select count(*) from event_chunks").fetchone()[0]}

    def indexed(self) -> dict:
        with self._conn() as c:
            return {"runs": c.execute("select count(distinct run_id) from events").fetchone()[0],
                    "passages": c.execute("select count(*) from event_chunks").fetchone()[0]}

    def run_ids(self, limit: int) -> tuple[list[str], int]:
        with self._conn() as c:
            ids = [r[0] for r in c.execute("select distinct run_id from event_chunks order by run_id limit %s", (limit,)).fetchall()]
            return ids, c.execute("select count(distinct run_id) from event_chunks").fetchone()[0]

    def embed_models(self) -> list[str]:
        with self._conn() as c:
            return [r[0] for r in c.execute("select distinct embed_model from event_chunks order by embed_model").fetchall()]


def _vec(v: list[float]) -> str:
    return "[" + ",".join(f"{x:.7g}" for x in v) + "]"


# ---------------------------------------------------------------- the flow
def read_transcript(run_dir: Path) -> list[tuple[str, dict]]:
    p = run_dir / "transcript.jsonl"
    if not p.exists():
        return []
    out = []
    for line in p.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        out.append((row.get("kind", "Event"), row.get("event") or {}))
    return out


def ingest_run(run_dir: Path, store: ChunkStore, embedder: Embedder) -> dict:
    run = json.loads((run_dir / "run.json").read_text())
    rid = run["run_id"]
    if store.has_events(rid):
        return {"run_id": rid, "skipped": True}
    store.ensure_run(run)
    events, chunks, texts, keys = [], [], [], []
    for seq, (kind, ev) in enumerate(read_transcript(run_dir), start=1):
        text = event_text(kind, ev)
        events.append(EventRow(run_id=rid, seq=seq, kind=kind, event=ev, text=text))
        for ci, piece in enumerate(chunk_text(text)):
            texts.append(piece)
            keys.append((seq, ci, kind))
    vectors = embedder.embed(texts) if texts else []
    for (seq, ci, kind), piece, vec in zip(keys, texts, vectors):
        chunks.append(ChunkRow(run_id=rid, seq=seq, chunk=ci, kind=kind, text=piece, embedding=vec, embed_model=embedder.model))
    store.add_events(events)
    store.add_chunks(chunks)
    return {"run_id": rid, "events": len(events), "chunks": len(chunks), "skipped": False}


RUN_LIST_CAP = 200   # /ask/index lists at most this many indexed run ids, and says how many there are


def ask(question: str, store: ChunkStore, embedder: Embedder, k: int = 5, run: str | None = None) -> dict:
    """The k passages nearest to the question. With `run`, only the passages of that run id are searched."""
    vec = embedder.embed([question])[0]
    hits = store.search(vec, k, run) if run else store.search(vec, k)
    return {"question": question, "k": k, "run": run, "embed_model": embedder.model, "hits": hits, "index": index_coverage(store, embedder)}


def store_facts(store: ChunkStore, embedder: Embedder | None = None) -> dict:
    """Which kind of store holds the index ("postgres" or "memory") and the model that embeds a question. No call to the store."""
    out: dict = {"store": getattr(store, "store_kind", None)}
    if embedder is not None:
        out["embed_model"] = embedder.model
    return out


def index_coverage(store: ChunkStore, embedder: Embedder | None = None, cap: int = RUN_LIST_CAP) -> dict | None:
    """Runs and passages a search covers, the kind of store that holds them, the embedding model, and the indexed
    run ids (the first `cap` in order, with the total). None when the store cannot say."""
    try:
        out = dict(store.indexed())
    except Exception:  # noqa: BLE001  a count that fails must not fail the search
        return None
    out.update(store_facts(store, embedder), reachable=True)
    try:
        ids, total = store.run_ids(cap)
        out.update(run_ids=ids, run_ids_total=total, run_ids_capped=total > len(ids), stored_embed_models=store.embed_models())
    except Exception:  # noqa: BLE001  the counts above still stand
        pass
    return out


def make_embedder(api_key: str | None, model: str, base_url: str | None) -> Embedder:
    return OpenAIEmbedder(api_key, model, base_url) if api_key else HashEmbedder()


def make_chunk_store(database_url: str | None) -> ChunkStore:
    return PostgresChunkStore(database_url) if database_url else MemoryChunkStore()

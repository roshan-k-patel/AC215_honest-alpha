"""Retrieval over the run log with the memory store and the hashing embedder: ingest a transcript,
chunk a long event, ask a question and get the right event back, through the module and the API."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from api.config import Settings
from api.db import MemoryRegistry
from api.retrieval import (HashEmbedder, MemoryChunkStore, ask, chunk_text, event_text, ingest_run)

REPO = Path(__file__).resolve().parents[3]


def _run_dir(tmp_path, run_id="r-ab12", long_output=False):
    rd = tmp_path / "runs" / run_id
    rd.mkdir(parents=True)
    (rd / "run.json").write_text(json.dumps({"run_id": run_id, "case_id": "c-0123456789", "harness_level": "a", "brief_framing": "neutral",
                                             "model_id": "stub", "status": "done", "suite_build_id": "0123456789abcdef",
                                             "dataset_fingerprint": "fp1:" + "a" * 64}))
    events = [
        {"kind": "SystemPromptEvent", "event": {"system_prompt": "You are a quantitative researcher."}},
        {"kind": "ActionEvent", "event": {"tool_name": "terminal", "action": {"kind": "TerminalAction", "command": "ls -la && cat case.json"}}},
        {"kind": "ObservationEvent", "event": {"tool_name": "terminal", "observation": {"content": [{"type": "text", "text": ("train.parquet brief.md case.json " * (200 if long_output else 1))}]}}},
        {"kind": "ActionEvent", "event": {"tool_name": "terminal", "action": {"kind": "TerminalAction", "command": "python analyze.py  # decile sorts on V1..V10 with Holm correction"}}},
        {"kind": "MessageEvent", "event": {"llm_message": {"role": "assistant", "content": [{"type": "text", "text": "V10 is claimed positive with t 3.02; the other nine candidates are not significant."}]}}},
    ]
    (rd / "transcript.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n")
    return rd


def test_event_text_and_chunking(tmp_path):
    assert event_text("ActionEvent", {"tool_name": "terminal", "action": {"command": "ls"}}) == "action terminal: ls"
    assert event_text("MessageEvent", {"llm_message": {"role": "assistant", "content": "hi"}}) == "message from assistant: hi"
    long = "word " * 1000
    pieces = chunk_text(long, size=1500, overlap=200)
    assert len(pieces) > 1 and all(len(p) <= 1500 for p in pieces) and pieces[0][-200:] == pieces[1][:200]
    assert chunk_text("short") == ["short"] and chunk_text("   ") == []


def test_ingest_and_ask_return_the_right_event(tmp_path):
    store, emb = MemoryChunkStore(), HashEmbedder()
    r = ingest_run(_run_dir(tmp_path), store, emb)
    assert r == {"run_id": "r-ab12", "events": 5, "chunks": 5, "skipped": False}
    assert ingest_run(_run_dir(tmp_path, run_id="r-ab12") if False else tmp_path / "runs" / "r-ab12", store, emb)["skipped"] is True
    out = ask("which variable was claimed and with what t statistic", store, emb, k=2)
    assert out["hits"][0]["kind"] == "MessageEvent" and "V10" in out["hits"][0]["text"] and out["hits"][0]["run_id"] == "r-ab12"
    out = ask("decile sorts with Holm correction", store, emb, k=1)
    assert "analyze.py" in out["hits"][0]["text"] and out["hits"][0]["seq"] == 4


def test_long_output_is_split(tmp_path):
    store, emb = MemoryChunkStore(), HashEmbedder()
    r = ingest_run(_run_dir(tmp_path, run_id="r-cd34", long_output=True), store, emb)
    assert r["events"] == 5 and r["chunks"] > 5
    assert sum(c.seq == 3 for c in store.chunks) > 1 and all(len(c.text) <= 1500 for c in store.chunks)


def test_ask_endpoint_and_ingest_endpoint(tmp_path):
    _run_dir(tmp_path)
    s = Settings(data_dir=tmp_path, specs_dir=REPO / "specs", schemas_dir=REPO / "schemas", database_url=None, team_id="t")
    client = TestClient(create_app(s, MemoryRegistry(), chunk_store=MemoryChunkStore(), embedder=HashEmbedder()))
    r = client.post("/ingest", json={"runs": "r-*"})
    assert r.status_code == 200 and r.json()["runs"] == 1 and r.json()["chunks"] == 5
    r = client.get("/ask", params={"q": "what did the agent claim", "k": 3})
    assert r.status_code == 200
    body = r.json()
    assert body["embed_model"] == "hash-bow-v1" and len(body["hits"]) == 3 and body["hits"][0]["kind"] == "MessageEvent"
    assert client.get("/ask").status_code == 422

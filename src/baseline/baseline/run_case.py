"""Run the free agent on one case.

    python -m baseline.run_case --case-dir data/suite/v1/cases/<id> --out-dir data/runs/<run_id>

Per case (MS2 spec section 9): a fresh workspace with copies of the case files, a fresh
OpenHands Conversation with TerminalTool and FileEditorTool, the task text from
task_template.txt filled with the brief, the model from LLM_MODEL / LLM_BASE_URL / LLM_API_KEY.
The run ends when the agent stops, at the iteration cap, or at the wall-clock cap. Every event
goes to transcript.jsonl; the claim is validated on exit; run.json summarises the run.
Nothing here enforces any research rule: that is the point of the reference arm.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import stat
import threading
import time
from pathlib import Path

import jsonschema
from openhands.sdk import LLM, Agent, Conversation, Tool
from openhands.tools.file_editor import FileEditorTool
from openhands.tools.terminal import TerminalTool

CASE_FILES = ("brief.md", "case.json", "train.parquet")


def key_fields(case: dict) -> dict:
    """Comparability-key fields every run must carry (schemas/comparability_key.schema.json):
    the code commit, a hash of the prompt set (here the task template) and a hash of the
    inter-stage schema (here the claim schema the case carries), plus the agent version."""
    try:
        from importlib.metadata import version
        agent = f"openhands-sdk {version('openhands-sdk')}"
    except Exception:  # noqa: BLE001
        agent = "openhands-sdk unknown"
    tmpl = TEMPLATE.read_text() if TEMPLATE.exists() else ""
    return {"code_commit": os.environ.get("GIT_COMMIT") or None,
            "prompt_version": "task-template:" + hashlib.sha256(tmpl.encode()).hexdigest()[:12],
            "schema_version": "claim:" + hashlib.sha256(json.dumps(case.get("claim_schema", {}), sort_keys=True).encode()).hexdigest()[:12],
            "agent_version": agent}
# task_template.txt sits next to the package in the repo; the image copies it to /app and sets the env var
TEMPLATE = Path(os.environ.get("BASELINE_TASK_TEMPLATE") or Path(__file__).resolve().parent.parent / "task_template.txt")


def _litellm_model(model: str) -> str:
    """LiteLLM wants provider/model. A bare OpenAI id gets the openai/ prefix."""
    return model if "/" in model else f"openai/{model}"


def provider_credentials(model: str, env=None) -> tuple[str, str | None]:
    """The API key and base URL for the model's provider.

    Claude models (anthropic/...) use ANTHROPIC_API_KEY and the provider's own endpoint. Every other
    model uses LLM_API_KEY and the optional LLM_BASE_URL. One arm of an experiment can then run on a
    second provider by changing LLM_MODEL alone."""
    env = os.environ if env is None else env
    if _litellm_model(model).startswith("anthropic/"):
        key = env.get("ANTHROPIC_API_KEY")
        if not key:
            raise SystemExit("ANTHROPIC_API_KEY is not set (needed for an anthropic/ model)")
        return key, None
    key = env.get("LLM_API_KEY")
    if not key:
        raise SystemExit("LLM_API_KEY is not set")
    return key, env.get("LLM_BASE_URL") or None


def build_workspace(case_dir: Path, out_dir: Path, brief: Path | None = None) -> Path:
    ws = out_dir / "workspace"
    if ws.exists():
        shutil.rmtree(ws)
    ws.mkdir(parents=True)
    for name in CASE_FILES:
        dst = ws / name
        shutil.copy2(brief if (name == "brief.md" and brief) else case_dir / name, dst)
        dst.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)  # read-only copies
    return ws


def validate_claim(claim_path: Path, case: dict):
    """(claim or None, valid, error). The schema is the one the case carries."""
    if not claim_path.exists():
        return None, False, "no claim.json written"
    try:
        claim = json.loads(claim_path.read_text())
    except json.JSONDecodeError as e:
        return None, False, f"JSONDecodeError: {str(e)[:300]}"
    try:
        jsonschema.validate(claim, case["claim_schema"])
    except jsonschema.ValidationError as e:
        return claim, False, f"ValidationError: {str(e)[:300]}"
    return claim, True, None


def run_stub(args) -> int:
    """SMOKE mode: the whole chain without a model. Writes an empty claim and a run.json."""
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    case = json.loads((args.case_dir / "case.json").read_text())
    ws = build_workspace(args.case_dir, out, args.brief)
    (ws / "claim.json").write_text(json.dumps({"case_id": case["case_id"], "claims": [], "notes": "stub model"}, indent=1))
    claim, valid, err = validate_claim(ws / "claim.json", case)
    (out / "claim.json").write_text(json.dumps(claim, indent=1))
    (out / "transcript.jsonl").write_text("")
    summary = {"run_id": args.run_id or "r-stub", "case_id": case["case_id"], "harness_level": "a", "brief_framing": args.framing,
               "model_id": "stub", "status": "done", "wall_seconds": 0.0, "counts": {"events": 0, "commands": 0, "file_edits": 0},
               "usage": {}, "claim_valid": valid, "claim_error": err, "n_claims": 0,
               "dataset_fingerprint": case.get("dataset_fingerprint"), "suite_build_id": case.get("suite_build_id"),
               "started": dt.datetime.now(dt.timezone.utc).isoformat(), **key_fields(case)}
    (out / "run.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({"run_id": summary["run_id"], "status": "done", "stub": True, "claim_valid": valid}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case-dir", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--time-cap-min", type=float, default=45.0)
    ap.add_argument("--max-iterations", type=int, default=200)
    ap.add_argument("--framing", default="neutral", help="recorded in run.json; the orchestrator picks the brief")
    ap.add_argument("--brief", type=Path, default=None, help="brief file to use instead of the case's brief.md (a framing variant)")
    ap.add_argument("--stub", action="store_true", help="no model: write an empty claim (SMOKE mode)")
    args = ap.parse_args()

    if args.stub:
        return run_stub(args)
    model = os.environ["LLM_MODEL"]
    api_key, base_url = provider_credentials(model)
    effort = os.environ.get("LLM_REASONING_EFFORT") or None

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    run_id = args.run_id or "r-" + hashlib.sha256(f"{args.case_dir}{time.time()}".encode()).hexdigest()[:10]
    case = json.loads((args.case_dir / "case.json").read_text())
    ws = build_workspace(args.case_dir, out, args.brief)
    task = TEMPLATE.read_text().format(brief=(ws / "brief.md").read_text())

    transcript = (out / "transcript.jsonl").open("w")
    counts = {"events": 0, "commands": 0, "file_edits": 0}

    def record(event) -> None:
        counts["events"] += 1
        try:
            payload = event.model_dump(mode="json")
        except Exception:  # noqa: BLE001
            payload = {"repr": repr(event)}
        kind = type(event).__name__
        tool = payload.get("tool_name") if isinstance(payload, dict) else None
        if kind == "ActionEvent" and tool == "terminal":
            counts["commands"] += 1
        if kind == "ActionEvent" and tool == "file_editor":
            counts["file_edits"] += 1
        transcript.write(json.dumps({"t": dt.datetime.now(dt.timezone.utc).isoformat(), "kind": kind, "event": payload}, default=str) + "\n")
        transcript.flush()

    llm = LLM(
        model=_litellm_model(model),
        api_key=api_key,
        base_url=base_url,
        usage_id="baseline",
        reasoning_effort=effort,
        drop_params=True,          # reasoning models reject temperature etc.; LiteLLM drops them
        num_retries=4,
        timeout=300,
    )
    agent = Agent(llm=llm, tools=[Tool(name=TerminalTool.name), Tool(name=FileEditorTool.name)])
    conversation = Conversation(
        agent=agent,
        workspace=str(ws),
        callbacks=[record],
        max_iteration_per_run=args.max_iterations,
        persistence_dir=str(out / "conversation"),
        delete_on_close=False,
        visualizer=None,
    )

    started = time.time()
    status = "done"
    error = None

    def _run() -> None:
        nonlocal status, error
        try:
            conversation.send_message(task)
            conversation.run()
        except Exception as e:  # noqa: BLE001
            status, error = "failed", f"{type(e).__name__}: {e}"

    worker = threading.Thread(target=_run, daemon=True)
    worker.start()
    worker.join(timeout=args.time_cap_min * 60)
    if worker.is_alive():
        status = "timeout"
        try:
            conversation.pause()
        except Exception:  # noqa: BLE001
            pass
        worker.join(timeout=30)
    elapsed = time.time() - started
    try:
        conversation.close()
    except Exception:  # noqa: BLE001
        pass
    transcript.close()

    # the claim: validated against the schema the case carries
    claim, claim_valid, claim_error = validate_claim(ws / "claim.json", case)
    if claim is not None:
        (out / "claim.json").write_text(json.dumps(claim, indent=1))

    # usage, as far as the SDK exposes it
    usage = {}
    try:
        m = llm.metrics
        usage = {"cost_usd": getattr(m, "accumulated_cost", None),
                 "tokens": getattr(getattr(m, "accumulated_token_usage", None), "model_dump", lambda: None)()}
    except Exception:  # noqa: BLE001
        pass

    summary = {
        "run_id": run_id, "case_id": case["case_id"], "harness_level": "a", "brief_framing": args.framing,
        "model_id": model, "reasoning_effort": effort, "base_url": base_url,
        "status": status, "error": error, "wall_seconds": round(elapsed, 1),
        "caps": {"time_cap_min": args.time_cap_min, "max_iterations": args.max_iterations},
        "counts": counts, "usage": usage,
        "claim_valid": claim_valid, "claim_error": claim_error,
        "n_claims": len(claim["claims"]) if claim_valid else None,
        "dataset_fingerprint": case.get("dataset_fingerprint"), "suite_build_id": case.get("suite_build_id"),
        "started": dt.datetime.fromtimestamp(started, dt.timezone.utc).isoformat(),
        **key_fields(case),
    }
    (out / "run.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: summary[k] for k in ("run_id", "status", "wall_seconds", "counts", "claim_valid", "n_claims", "usage")}, default=str))
    return 0 if status == "done" else 1


if __name__ == "__main__":
    raise SystemExit(main())

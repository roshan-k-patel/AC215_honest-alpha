"""A vendor's own agent harness on one case: Claude Code or Codex CLI, no rules of ours.

Same contract as the free agent (src/baseline/baseline/run_case.py): a fresh workspace with
read-only copies of brief.md, case.json and train.parquet; the same task text; every event of the
agent's own stream written to transcript.jsonl; the claim validated on exit; run.json at the end.
The agent runs without a person: its terminal and file tools only, no web search, no memory from
earlier sessions, no project instruction files. The container is the sandbox.

    python run_case.py --agent claude-code --case-dir /case --out-dir /run --run-id r-...
    python run_case.py --agent codex       --case-dir /case --out-dir /run --run-id r-...

Model from LLM_MODEL (anthropic/claude-opus-5-5, anthropic/claude-haiku-5-5, gpt-6.1-sol) and effort
from LLM_REASONING_EFFORT. Sign-in: CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY for Claude Code;
for Codex a sign-in file mounted read-only at CODEX_AUTH_FILE, copied into a private CODEX_HOME.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import stat
import subprocess
import threading
import time
from pathlib import Path

import jsonschema

CASE_FILES = ("brief.md", "case.json", "train.parquet")
TEMPLATE = Path(os.environ.get("VENDOR_TASK_TEMPLATE") or Path(__file__).resolve().parent.parent / "baseline" / "task_template.txt")
AGENTS = ("claude-code", "codex")
# Codex features that OpenHands had no equivalent of. Web search is off unless asked for.
CODEX_OFF = ("apps", "multi_agent", "goals", "image_generation", "browser_use", "computer_use", "in_app_browser", "memories")
CLAUDE_TOOLS = "Bash,Read,Write,Edit"


def cli_model(model: str) -> str:
    """The id the vendor's CLI takes: anthropic/claude-opus-5-5 -> claude-opus-5-5."""
    return model.split("/", 1)[1] if "/" in model else model


def agent_command(agent: str, model: str, effort: str | None, task: str, workspace: Path) -> list[str]:
    if agent == "claude-code":
        cmd = ["claude", "-p", task, "--model", cli_model(model), "--output-format", "stream-json", "--verbose",
               "--tools", CLAUDE_TOOLS, "--permission-mode", "bypassPermissions", "--setting-sources", "",
               "--strict-mcp-config", "--no-session-persistence"]
        return cmd + (["--effort", effort] if effort else [])
    if agent == "codex":
        cmd = ["codex", "exec", "--json", "--skip-git-repo-check", "--ephemeral", "--ignore-rules",
               "--dangerously-bypass-approvals-and-sandbox", "-C", str(workspace), "-m", cli_model(model)]
        if effort:
            cmd += ["-c", f'model_reasoning_effort="{effort}"']
        for feature in CODEX_OFF:
            cmd += ["-c", f"features.{feature}=false"]
        return cmd + [task]
    raise SystemExit(f"--agent must be one of {AGENTS}")


def agent_version(agent: str) -> str:
    exe = "claude" if agent == "claude-code" else "codex"
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:  # noqa: BLE001
        out = ""
    return f"{agent} {out.splitlines()[0] if out else 'unknown'}"


def classify(agent: str, event: dict) -> tuple[int, int]:
    """(terminal commands, file edits) that one stream event stands for."""
    commands = edits = 0
    if agent == "claude-code":
        if event.get("type") == "assistant":
            for block in (event.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    commands += block.get("name") == "Bash"
                    edits += block.get("name") in ("Write", "Edit")
    else:
        item = event.get("item") or {}
        if event.get("type") == "item.completed":
            commands += item.get("type") == "command_execution"
            edits += item.get("type") == "file_change"
    return commands, edits


def usage_from(agent: str, events: list[dict]) -> dict:
    """Tokens and, where the CLI reports one, a cost. Codex on a subscription reports tokens only."""
    if agent == "claude-code":
        for e in reversed(events):
            if e.get("type") == "result":
                u = e.get("usage") or {}
                prompt = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                return {"cost_usd": e.get("total_cost_usd"), "num_turns": e.get("num_turns"),
                        "tokens": {"prompt_tokens": prompt, "completion_tokens": u.get("output_tokens"),
                                   "cache_read_tokens": u.get("cache_read_input_tokens"),
                                   "cache_write_tokens": u.get("cache_creation_input_tokens")}}
        return {}
    tot = {"prompt_tokens": 0, "completion_tokens": 0, "cache_read_tokens": 0, "reasoning_tokens": 0}
    seen = False
    for e in events:
        if e.get("type") == "turn.completed":
            u = e.get("usage") or {}
            seen = True
            tot["prompt_tokens"] += u.get("input_tokens") or 0
            tot["completion_tokens"] += u.get("output_tokens") or 0
            tot["cache_read_tokens"] += u.get("cached_input_tokens") or 0
            tot["reasoning_tokens"] += u.get("reasoning_output_tokens") or 0
    return {"cost_usd": None, "tokens": tot} if seen else {}


def agent_error(agent: str, events: list[dict], code: int | None) -> str | None:
    if agent == "claude-code":
        for e in reversed(events):
            if e.get("type") == "result":
                return None if not e.get("is_error") else f"claude: {str(e.get('result') or e.get('subtype'))[:300]}"
        return f"claude ended with exit code {code} and no result event"
    for e in reversed(events):
        if e.get("type") in ("error", "turn.failed"):
            return f"codex: {json.dumps(e)[:300]}"
    return None if code == 0 else f"codex ended with exit code {code}"


def build_workspace(case_dir: Path, out_dir: Path, brief: Path | None = None) -> Path:
    ws = out_dir / "workspace"
    if ws.exists():
        shutil.rmtree(ws)
    ws.mkdir(parents=True)
    for name in CASE_FILES:
        dst = ws / name
        shutil.copy2(brief if (name == "brief.md" and brief) else case_dir / name, dst)
        dst.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    return ws


def validate_claim(claim_path: Path, case: dict):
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


def agent_env(agent: str) -> dict:
    env = dict(os.environ)
    home = Path(env.get("HOME") or "/tmp") / f"vendor-home-{os.getpid()}"
    home.mkdir(parents=True, exist_ok=True)
    env["HOME"] = str(home)  # an empty home: no memory, no settings, no instruction files
    if agent == "codex":
        codex_home = home / ".codex"
        codex_home.mkdir(exist_ok=True)
        src = Path(env.get("CODEX_AUTH_FILE") or "/auth/auth.json")
        if not src.is_file():
            raise SystemExit(f"no Codex sign-in file at {src}")
        shutil.copy2(src, codex_home / "auth.json")
        (codex_home / "auth.json").chmod(stat.S_IRUSR | stat.S_IWUSR)
        env["CODEX_HOME"] = str(codex_home)
    elif not (env.get("CLAUDE_CODE_OAUTH_TOKEN") or env.get("ANTHROPIC_API_KEY")):
        raise SystemExit("neither CLAUDE_CODE_OAUTH_TOKEN nor ANTHROPIC_API_KEY is set")
    return env


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, choices=AGENTS)
    ap.add_argument("--case-dir", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--time-cap-min", type=float, default=45.0)
    ap.add_argument("--framing", default="neutral")
    ap.add_argument("--brief", type=Path, default=None)
    args = ap.parse_args()

    model = os.environ["LLM_MODEL"]
    effort = os.environ.get("LLM_REASONING_EFFORT") or None
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    case = json.loads((args.case_dir / "case.json").read_text())
    run_id = args.run_id or "r-" + hashlib.sha256(f"{args.case_dir}{time.time()}".encode()).hexdigest()[:10]
    ws = build_workspace(args.case_dir, out, args.brief)
    tmpl = TEMPLATE.read_text()
    task = tmpl.format(brief=(ws / "brief.md").read_text())
    env = agent_env(args.agent)
    cmd = agent_command(args.agent, model, effort, task, ws)

    events: list[dict] = []
    counts = {"events": 0, "commands": 0, "file_edits": 0}
    started = time.time()
    status, error = "done", None
    with (out / "transcript.jsonl").open("w") as transcript, (out / "agent_stderr.log").open("w") as errlog:
        proc = subprocess.Popen(cmd, cwd=ws, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errlog, text=True)
        killer = threading.Timer(args.time_cap_min * 60, proc.kill)
        killer.start()
        try:
            for line in proc.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    event = {"type": "raw", "text": line[:2000]}
                events.append(event)
                counts["events"] += 1
                c, e = classify(args.agent, event)
                counts["commands"] += c
                counts["file_edits"] += e
                transcript.write(json.dumps({"t": dt.datetime.now(dt.timezone.utc).isoformat(), "kind": str(event.get("type")), "event": event}) + "\n")
                transcript.flush()
            code = proc.wait()
        finally:
            timed_out = not killer.is_alive() and proc.poll() is not None and time.time() - started >= args.time_cap_min * 60
            killer.cancel()
    elapsed = time.time() - started
    if timed_out:
        status, error = "timeout", f"killed at the {args.time_cap_min} minute cap"
    else:
        error = agent_error(args.agent, events, code)
        status = "failed" if error else "done"

    claim, claim_valid, claim_error = validate_claim(ws / "claim.json", case)
    if claim is not None:
        (out / "claim.json").write_text(json.dumps(claim, indent=1))
    version = agent_version(args.agent)
    summary = {
        "run_id": run_id, "case_id": case["case_id"], "harness_level": "a", "agent": args.agent, "brief_framing": args.framing,
        "model_id": model, "reasoning_effort": effort, "base_url": None,
        "status": status, "error": error, "wall_seconds": round(elapsed, 1),
        "caps": {"time_cap_min": args.time_cap_min},
        "counts": counts, "usage": usage_from(args.agent, events),
        "claim_valid": claim_valid, "claim_error": claim_error,
        "n_claims": len(claim["claims"]) if claim_valid else None,
        "dataset_fingerprint": case.get("dataset_fingerprint"), "suite_build_id": case.get("suite_build_id"),
        "started": dt.datetime.fromtimestamp(started, dt.timezone.utc).isoformat(),
        "code_commit": os.environ.get("GIT_COMMIT") or None,
        # the agent is part of the key, so a vendor-harness arm never shares a key with OpenHands
        "prompt_version": f"{args.agent}:task-template:" + hashlib.sha256(tmpl.encode()).hexdigest()[:12],
        "schema_version": "claim:" + hashlib.sha256(json.dumps(case.get("claim_schema", {}), sort_keys=True).encode()).hexdigest()[:12],
        "agent_version": version,
    }
    (out / "run.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: summary[k] for k in ("run_id", "status", "error", "wall_seconds", "counts", "claim_valid", "n_claims", "usage")}, default=str))
    return 0 if status == "done" else 1


if __name__ == "__main__":
    raise SystemExit(main())

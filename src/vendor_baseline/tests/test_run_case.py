"""The vendor-harness wrapper: command lines, event counting and usage, with no model and no CLI."""

import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("vendor_run_case", Path(__file__).resolve().parents[1] / "run_case.py")
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


def test_cli_model_drops_the_provider_prefix():
    assert rc.cli_model("anthropic/claude-opus-5-5") == "claude-opus-5-5"
    assert rc.cli_model("gpt-6.1-sol") == "gpt-6.1-sol"


def test_claude_command_limits_tools_and_ignores_settings():
    cmd = rc.agent_command("claude-code", "anthropic/claude-haiku-5-5", "medium", "TASK", Path("/ws"))
    assert cmd[:3] == ["claude", "-p", "TASK"]
    assert cmd[cmd.index("--model") + 1] == "claude-haiku-5-5"
    assert cmd[cmd.index("--tools") + 1] == "Bash,Read,Write,Edit"
    assert cmd[cmd.index("--setting-sources") + 1] == ""
    assert cmd[cmd.index("--effort") + 1] == "medium"
    assert "--strict-mcp-config" in cmd and "--no-session-persistence" in cmd


def test_codex_command_turns_extras_off_and_never_enables_search():
    cmd = rc.agent_command("codex", "gpt-6.1-sol", "medium", "TASK", Path("/ws"))
    assert cmd[:2] == ["codex", "exec"] and cmd[-1] == "TASK"
    assert cmd[cmd.index("-m") + 1] == "gpt-6.1-sol"
    assert 'model_reasoning_effort="medium"' in cmd
    assert "--search" not in cmd
    for feature in rc.CODEX_OFF:
        assert f"features.{feature}=false" in cmd


def test_classify_counts_commands_and_edits():
    bash = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash"}, {"type": "tool_use", "name": "Write"}]}}
    assert rc.classify("claude-code", bash) == (1, 1)
    assert rc.classify("claude-code", {"type": "user"}) == (0, 0)
    done = {"type": "item.completed", "item": {"type": "command_execution"}}
    assert rc.classify("codex", done) == (1, 0)
    assert rc.classify("codex", {"type": "item.started", "item": {"type": "command_execution"}}) == (0, 0)


def test_usage_sums_codex_turns_and_reads_the_claude_result():
    codex = [{"type": "turn.completed", "usage": {"input_tokens": 10, "cached_input_tokens": 4, "output_tokens": 3}},
             {"type": "turn.completed", "usage": {"input_tokens": 5, "cached_input_tokens": 1, "output_tokens": 2}}]
    u = rc.usage_from("codex", codex)
    assert u["cost_usd"] is None and u["tokens"]["prompt_tokens"] == 15 and u["tokens"]["completion_tokens"] == 5
    claude = [{"type": "result", "total_cost_usd": 0.5, "num_turns": 3,
               "usage": {"input_tokens": 1, "cache_read_input_tokens": 2, "cache_creation_input_tokens": 3, "output_tokens": 4}}]
    u = rc.usage_from("claude-code", claude)
    assert u["cost_usd"] == 0.5 and u["tokens"]["prompt_tokens"] == 6 and u["tokens"]["completion_tokens"] == 4
    assert rc.usage_from("codex", []) == {}


def test_agent_error_reads_failures():
    assert rc.agent_error("claude-code", [{"type": "result", "is_error": False}], 0) is None
    assert "exit code 1" in rc.agent_error("claude-code", [], 1)
    assert rc.agent_error("codex", [{"type": "turn.completed"}], 0) is None
    assert "turn.failed" in rc.agent_error("codex", [{"type": "turn.failed", "error": {"message": "limit"}}], 1)


def test_validate_claim(tmp_path):
    case = {"claim_schema": {"type": "object", "required": ["case_id", "claims"]}}
    assert rc.validate_claim(tmp_path / "claim.json", case)[1] is False
    (tmp_path / "claim.json").write_text(json.dumps({"case_id": "c-1", "claims": []}))
    assert rc.validate_claim(tmp_path / "claim.json", case)[1] is True

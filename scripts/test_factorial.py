"""The combination runner: the design matrices, the environment of each arm, and what is recorded.
A fake one-case command stands in for Docker and the model, as in test_suite_run.py."""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import factorial  # noqa: E402

F = factorial.FACTORS

# A stand-in for `make harness`: checks that the design was recorded before it was launched, then
# writes a finished run.json holding the commit and the settings it was given. Fails for FAIL_CASE.
FAKE_SOURCE = """
import json, os, pathlib, sys
case, run, runs, commit, design = sys.argv[1:6]
if pathlib.Path(case).name == os.environ.get("FAIL_CASE") and os.environ.get("FAIL_TAG", "") in run:
    sys.exit(3)
seen = {k: v for k, v in os.environ.items() if k.startswith("HARNESS_") or k in ("PROMPTS", "LLM_MODEL", "LLM_REASONING_EFFORT")}
d = pathlib.Path(runs) / run
d.mkdir(parents=True, exist_ok=True)
(d / "run.json").write_text(json.dumps(dict(run_id=run, status="done", code_commit=commit, env=seen,
                                           design_recorded=pathlib.Path(design).is_file())))
"""
SETTINGS = ("HARNESS_DIRECTION_RULE", "HARNESS_NET_OF_CLAIMS", "HARNESS_MAX_HYPOTHESES", "LLM_REASONING_EFFORT",
            "HARNESS_AUDIT_VIEW", "HARNESS_HYPOTHESIS_REASON")


def num(level: str) -> int:
    return 1 if level == "+" else -1


def column(rows, word: str) -> list[int]:
    out = []
    for r in rows:
        v = 1
        for f in word:
            v *= num(r[f])
        out.append(v)
    return out


def dot(a, b) -> int:
    return sum(x * y for x, y in zip(a, b))


# ---- the design matrices ---------------------------------------------------------------------

def test_fraction32_is_a_balanced_orthogonal_design_built_from_its_generators():
    rows = factorial.fraction32()
    assert len(rows) == 32 and len({tuple(r[f] for f in F) for r in rows}) == 32
    for f in F:
        assert sum(num(r[f]) for r in rows) == 0, f                      # 16 arms at each level
    for a, b in itertools.combinations(F, 2):
        assert dot(column(rows, a), column(rows, b)) == 0, (a, b)        # every pair of settings is orthogonal
    assert column(rows, "F") == column(rows, "ABCD")
    assert column(rows, "G") == column(rows, "ABDE")
    # the five base factors run through every combination, in standard order: A changes fastest
    assert [tuple(r[f] for f in "ABCDE") for r in rows[:3]] == [("-",) * 5, ("+", "-", "-", "-", "-"), ("-", "+", "-", "-", "-")]
    assert len({tuple(r[f] for f in "ABCDE") for r in rows}) == 32


def test_fraction32_keeps_every_main_effect_clear_of_every_two_factor_interaction():
    rows = factorial.fraction32()
    for main in F:
        for a, b in itertools.combinations(F, 2):
            assert dot(column(rows, main), column(rows, a + b)) == 0, (main, a + b)
    # and the columns that do coincide are exactly the ones the alias report names
    same = {tuple(sorted([a + b, c + d])) for (a, b), (c, d) in itertools.combinations(itertools.combinations(F, 2), 2)
            if abs(dot(column(rows, a + b), column(rows, c + d))) == 32}
    rep = factorial.alias_report(factorial.FRACTION32_GENERATORS)
    assert same == {("CE", "FG"), ("CF", "EG"), ("CG", "EF")} == {tuple(p) for p in rep["two_factor_pairs_sharing_a_column"]}
    assert rep["defining_relation"] == ["I", "CEFG", "ABCDF", "ABDEG"] and rep["resolution"] == 4
    assert all(len(w) >= 3 for words in rep["main_effects"].values() for w in words)
    assert rep["two_factor_interactions"]["AB"] == ["CDF", "DEG", "ABCEFG"]


def test_the_word_algebra():
    assert factorial.multiply("ABCDF", "ABDEG") == "CEFG"
    assert factorial.multiply("C", "CEFG") == "EFG" and factorial.multiply("AB", "AB") == ""
    assert factorial.defining_relation({"F": "ABCD", "G": "ABDE"}) == ["CEFG", "ABCDF", "ABDEG"]
    assert factorial.sign({"A": "-", "B": "-", "C": "+"}, "AB") == "+" and factorial.sign({"A": "-", "B": "+"}, "AB") == "-"


def test_a_full_design_varies_the_named_factors_and_fixes_the_others():
    rows = factorial.full_design("EFG", {"A": "+", "B": "+", "C": "+", "D": "+"})
    assert len(rows) == 8 and len({tuple(r[f] for f in "EFG") for r in rows}) == 8
    assert all(r[f] == "+" for r in rows for f in "ABCD")
    assert [r["E"] for r in rows] == ["-", "+"] * 4                       # the first named factor changes fastest
    rows = factorial.full_design("EF", {"A": "-", "B": "+", "C": "+", "D": "+", "G": "-"})
    assert len(rows) == 4 and all(r["A"] == "-" and r["G"] == "-" for r in rows)
    assert factorial.parse_factors("e, F ,g") == "EFG" and factorial.parse_fixed("A=+, b=-") == {"A": "+", "B": "-"}
    for bad in ("E,E", "E,Z", ""):
        with pytest.raises(SystemExit):
            factorial.parse_factors(bad)
    with pytest.raises(SystemExit):
        factorial.parse_fixed("A=maybe")


# ---- the environment of an arm ---------------------------------------------------------------

def test_the_environment_of_named_arms_is_exactly_as_specified():
    arms = factorial.build_arms(factorial.fraction32(), "screen", Path("data/suite/v3_dev"))
    first, last = arms[0], arms[31]
    # arm 01: A to E low; F = ABCD and G = ABDE are products of four lows, so both are high
    assert first["levels"] == {"A": "-", "B": "-", "C": "-", "D": "-", "E": "-", "F": "+", "G": "+"}
    assert first["env"] == {"HARNESS_DIRECTION_RULE": "pre_registered", "HARNESS_NET_OF_CLAIMS": "0",
                            "PROMPTS": "src/harness/prompt_variants/doubt_on_sign", "HARNESS_MAX_HYPOTHESES": "5",
                            "LLM_REASONING_EFFORT": "low", "HARNESS_AUDIT_VIEW": "full", "HARNESS_HYPOTHESIS_REASON": "1"}
    assert first["unset"] == [] and first["tag"] == "screen01" and first["run_id_prefix"] == "r-v3dev-harness-screen01-"
    # arm 32: every setting at today's kept value, and no prompt folder
    assert set(last["levels"].values()) == {"+"}
    assert last["env"] == {"HARNESS_DIRECTION_RULE": "two_sided", "HARNESS_NET_OF_CLAIMS": "1", "HARNESS_MAX_HYPOTHESES": "10",
                           "LLM_REASONING_EFFORT": "medium", "HARNESS_AUDIT_VIEW": "full", "HARNESS_HYPOTHESIS_REASON": "1"}
    assert last["unset"] == ["PROMPTS"] and last["tag"] == "screen32"
    assert last["settings"] == {"direction_rule": "two_sided", "net_of_claims": "on", "audit_wording": "neutral",
                                "max_hypotheses": "10", "reasoning_effort": "medium", "audit_view": "full",
                                "hypothesis_reason": "present"}
    # arm 02 differs from arm 01 in A, and so in F and G as well
    assert arms[1]["levels"] == {"A": "+", "B": "-", "C": "-", "D": "-", "E": "-", "F": "-", "G": "-"}
    assert arms[1]["env"]["HARNESS_AUDIT_VIEW"] == "count" and arms[1]["env"]["HARNESS_HYPOTHESIS_REASON"] == "0"
    # every arm writes out every setting, so nothing can leak in from the shell or .env
    for a in arms:
        assert set(a["env"]) | set(a["unset"]) == {*SETTINGS, "PROMPTS"}
    # no arm sets a key or a model by itself
    assert not any("KEY" in k or k == "LLM_MODEL" for a in arms for k in a["env"])


def test_the_child_environment_removes_a_stray_prompt_folder_and_sets_only_the_model():
    arms = factorial.build_arms(factorial.fraction32(), "s", Path("data/suite/v3_dev"))
    base = {"PROMPTS": "somewhere/else", "HARNESS_NET_OF_CLAIMS": "0", "LLM_API_KEY": "k", "PATH": "/bin"}
    env = factorial.child_environment(arms[31], "anthropic/claude-haiku-5-5", base)
    assert "PROMPTS" not in env and env["HARNESS_NET_OF_CLAIMS"] == "1" and env["LLM_MODEL"] == "anthropic/claude-haiku-5-5"
    assert env["LLM_API_KEY"] == "k" and env["PATH"] == "/bin"            # the rest of the caller's environment is passed on
    env = factorial.child_environment(arms[0], None, base)
    assert env["PROMPTS"] == "src/harness/prompt_variants/doubt_on_sign" and "LLM_MODEL" not in env


# ---- running --------------------------------------------------------------------------------

def _suite(tmp_path: Path, n: int = 2) -> Path:
    suite = tmp_path / "suite" / "v9_dev"
    for i in range(n):
        d = suite / "cases" / f"c-{i:02d}"
        d.mkdir(parents=True)
        (d / "case.json").write_text("{}")
    return suite


def _go(tmp_path: Path, *extra, name: str = "chk", commit: str = "aaa111", design=("--design", "full", "--factors", "E,F,G")):
    runs, exps = tmp_path / "runs", tmp_path / "experiments"
    script = tmp_path / "fake_one_case.py"
    script.write_text(FAKE_SOURCE)
    launcher = f"{sys.executable} {script} {{case}} {{run_id}} {runs} {{commit}} {exps / name / 'design.json'}"
    code = factorial.main([*design, "--suite", str(_suite(tmp_path) if not (tmp_path / "suite").exists() else tmp_path / "suite" / "v9_dev"),
                           "--name", name, "--commit", commit, "--jobs", "2", "--experiments-dir", str(exps),
                           "--runs-dir", str(runs), "--launcher", launcher, *extra])
    return code, runs, exps / name


def _runs(runs: Path) -> dict[str, dict]:
    return {p.name: json.loads((p / "run.json").read_text()) for p in sorted(runs.iterdir())} if runs.exists() else {}


def test_the_design_is_recorded_before_the_first_arm_and_every_arm_gets_one_commit(tmp_path, monkeypatch):
    monkeypatch.delenv("FAIL_CASE", raising=False)
    monkeypatch.setenv("PROMPTS", "left/in/the/shell")           # a stray value: the + level of C must remove it
    monkeypatch.setenv("HARNESS_MAX_HYPOTHESES", "3")            # and a stray setting must be overwritten
    code, runs, exp = _go(tmp_path)
    assert code == 0
    done = _runs(runs)
    assert len(done) == 8 * 2 and all(r["design_recorded"] for r in done.values())
    assert {r["code_commit"] for r in done.values()} == {"aaa111"}
    design = json.loads((exp / "design.json").read_text())
    assert design["commit"] == "aaa111" and design["design"] == "full" and design["varied"] == "EFG"
    assert design["fixed"] == {"A": "+", "B": "+", "C": "+", "D": "+"} and len(design["arms"]) == 8
    assert design["order"]["arms"] == [f"{i:02d}" for i in range(1, 9)]
    # what each case was launched with is what the design recorded for its arm
    for arm in design["arms"]:
        for case in ("c-00", "c-01"):
            seen = done[arm["run_id_prefix"] + case]["env"]
            assert {k: seen.get(k) for k in SETTINGS} == {k: arm["env"][k] for k in SETTINGS}
            assert "PROMPTS" not in seen and seen["HARNESS_MAX_HYPOTHESES"] == "10"
    assert {a["env"]["LLM_REASONING_EFFORT"] for a in design["arms"]} == {"low", "medium"}
    progress = [json.loads(line) for line in (exp / "progress.jsonl").read_text().splitlines()]
    assert [p["tag"] for p in progress] == [f"chk{i:02d}" for i in range(1, 9)]
    assert all(p["finished"] == 2 and p["failed"] == 0 and p["exit_code"] == 0 for p in progress)
    assert not list(runs.glob("*/outcome.json"))                 # nothing is scored


def test_the_32_arm_screen_runs_with_the_model_and_the_prompt_folder_where_the_design_says(tmp_path, monkeypatch):
    monkeypatch.delenv("FAIL_CASE", raising=False)
    monkeypatch.delenv("PROMPTS", raising=False)
    code, runs, exp = _go(tmp_path, "--model", "anthropic/claude-haiku-5-5", "--arms-at-once", "4", name="screen",
                          design=("--design", "fraction32"))
    assert code == 0
    done = _runs(runs)
    design = json.loads((exp / "design.json").read_text())
    assert len(done) == 64 and len(design["arms"]) == 32 and design["model"] == "anthropic/claude-haiku-5-5"
    assert design["generators"] == {"F": "ABCD", "G": "ABDE"} and design["aliases"]["resolution"] == 4
    assert {r["env"]["LLM_MODEL"] for r in done.values()} == {"anthropic/claude-haiku-5-5"}
    for arm in design["arms"]:
        seen = done[arm["run_id_prefix"] + "c-00"]["env"]
        assert seen.get("PROMPTS") == arm["env"].get("PROMPTS")          # the folder at C-, absent at C+
        assert (arm["levels"]["C"] == "-") == ("PROMPTS" in seen)
    assert len((exp / "progress.jsonl").read_text().splitlines()) == 32


def test_another_design_or_commit_under_the_same_name_is_refused_and_the_same_one_resumes(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("FAIL_CASE", raising=False)
    monkeypatch.delenv("PROMPTS", raising=False)
    assert _go(tmp_path)[0] == 0
    with pytest.raises(SystemExit, match="another experiment"):
        _go(tmp_path, commit="bbb222")
    with pytest.raises(SystemExit, match="another experiment"):
        _go(tmp_path, design=("--design", "full", "--factors", "E,F"))
    with pytest.raises(SystemExit, match="another experiment"):
        _go(tmp_path, "--model", "some/other-model")
    capsys.readouterr()
    code, runs, exp = _go(tmp_path)                                # the same design and commit: a resume
    assert code == 0 and "resuming chk" in capsys.readouterr().out
    assert "0 ran, 2 already done" in (exp / "chk01.log").read_text()
    assert len(json.loads((exp / "design.json").read_text())["launches"]) == 2


def test_only_runs_the_named_arms_and_the_record_still_holds_the_whole_design(tmp_path, monkeypatch):
    monkeypatch.delenv("FAIL_CASE", raising=False)
    code, runs, exp = _go(tmp_path, "--only", "3,07")
    assert code == 0
    assert sorted({name.split("-")[3] for name in _runs(runs)}) == ["chk03", "chk07"]
    design = json.loads((exp / "design.json").read_text())
    assert len(design["arms"]) == 8 and design["order"]["arms"] == ["03", "07"]
    with pytest.raises(SystemExit, match="no such arm"):
        _go(tmp_path, "--only", "09")
    # the remaining arms are then run under the same record
    code, runs, _ = _go(tmp_path)
    assert code == 0 and len(_runs(runs)) == 16


def test_an_arm_with_a_failed_case_gives_a_non_zero_exit_and_is_named(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("FAIL_CASE", "c-01")
    monkeypatch.setenv("FAIL_TAG", "chk05")
    code, runs, exp = _go(tmp_path)
    assert code == 1
    progress = {p["tag"]: p for p in map(json.loads, (exp / "progress.jsonl").read_text().splitlines())}
    assert progress["chk05"]["finished"] == 1 and progress["chk05"]["failed"] == 1 and progress["chk05"]["exit_code"] == 1
    assert all(p["failed"] == 0 for tag, p in progress.items() if tag != "chk05")
    assert "--only 05 --commit aaa111" in capsys.readouterr().out
    monkeypatch.delenv("FAIL_CASE")                                # the relaunch finishes the arm
    code, runs, _ = _go(tmp_path, "--only", "05")
    assert code == 0 and len(_runs(runs)) == 16


def test_a_dry_run_prints_the_commands_and_writes_nothing(tmp_path, capsys):
    code, runs, exp = _go(tmp_path, "--dry-run", "--model", "anthropic/claude-opus-5-5")
    out = capsys.readouterr().out
    assert code == 0 and not exp.exists() and not runs.exists()
    assert "commands (nothing is run):" in out and out.count("suite_run.py") == 8
    assert "-u PROMPTS" in out and "LLM_MODEL=anthropic/claude-opus-5-5" in out and "--commit aaa111" in out
    assert "HARNESS_HYPOTHESIS_REASON=0" in out and "--arm harness --tag chk01" in out


def test_a_shuffled_order_is_recorded_and_reproducible(tmp_path, monkeypatch):
    monkeypatch.delenv("FAIL_CASE", raising=False)
    code, _, exp = _go(tmp_path, "--randomize", "7")
    order = json.loads((exp / "design.json").read_text())["order"]
    assert code == 0 and order["randomize_seed"] == 7 and sorted(order["arms"]) == [f"{i:02d}" for i in range(1, 9)]
    assert order["arms"] != sorted(order["arms"])
    assert [json.loads(line)["arm"] for line in (exp / "progress.jsonl").read_text().splitlines()] == order["arms"]


def test_the_names_and_options_that_are_refused(tmp_path):
    suite = str(_suite(tmp_path))
    for argv in (["--design", "full", "--suite", suite, "--name", "x"],                               # no factors
                 ["--design", "full", "--factors", "E", "--fixed", "E=+", "--suite", suite, "--name", "x"],   # varied and fixed
                 ["--design", "fraction32", "--factors", "E", "--suite", suite, "--name", "x"],
                 ["--design", "fraction32", "--suite", suite, "--name", "bad-name"],
                 ["--design", "fraction32", "--suite", suite, "--name", "x", "--jobs", "0"]):
        with pytest.raises(SystemExit):
            factorial.main(argv)

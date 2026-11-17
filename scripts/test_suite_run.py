"""The suite runner's logic, with a fake one-case command in place of Docker and the model."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import suite_run  # noqa: E402

# A stand-in for `make baseline`: writes a finished run.json, or fails for the case named in FAIL_CASE.
FAKE_SOURCE = """
import json, os, pathlib, sys
case, run, runs = sys.argv[1:4]
if pathlib.Path(case).name == os.environ.get("FAIL_CASE"):
    sys.exit(3)
d = pathlib.Path(runs) / run
d.mkdir(parents=True, exist_ok=True)
(d / "run.json").write_text(json.dumps(dict(run_id=run, status="done")))
"""


def _launcher(tmp_path: Path, runs: Path) -> str:
    script = tmp_path / "fake_one_case.py"
    script.write_text(FAKE_SOURCE)
    return f"{sys.executable} {script} {{case}} {{run_id}} {runs}"


def _suite(tmp_path: Path, n: int = 3) -> Path:
    suite = tmp_path / "suite" / "v9_dev"
    for i in range(n):
        d = suite / "cases" / f"c-{i:02d}"
        d.mkdir(parents=True)
        (d / "case.json").write_text("{}")
    (suite / "cases" / "not-a-case").mkdir()  # no case.json: ignored
    return suite


def _run(tmp_path, suite, *extra, monkeypatch=None, fail=None):
    runs = tmp_path / "runs"
    if monkeypatch is not None:
        if fail:
            monkeypatch.setenv("FAIL_CASE", fail)
        else:
            monkeypatch.delenv("FAIL_CASE", raising=False)
    code = suite_run.main(["--suite", str(suite), "--arm", "baseline", "--tag", "t1", "--runs-dir", str(runs),
                           "--launcher", _launcher(tmp_path, runs), "--jobs", "2", *extra])
    return code, runs


def test_three_cases_write_three_run_folders(tmp_path, monkeypatch):
    suite = _suite(tmp_path)
    code, runs = _run(tmp_path, suite, monkeypatch=monkeypatch)
    assert code == 0
    assert sorted(p.name for p in runs.iterdir()) == [f"r-v9dev-baseline-t1-c-{i:02d}" for i in range(3)]
    assert all(json.loads((p / "run.json").read_text())["status"] == "done" for p in runs.iterdir())
    assert all((p / "launch.log").exists() for p in runs.iterdir())


def test_one_failed_case_gives_a_non_zero_exit(tmp_path, monkeypatch):
    suite = _suite(tmp_path)
    code, runs = _run(tmp_path, suite, monkeypatch=monkeypatch, fail="c-01")
    assert code == 1
    assert (runs / "r-v9dev-baseline-t1-c-00" / "run.json").exists()
    assert not (runs / "r-v9dev-baseline-t1-c-01" / "run.json").exists()
    assert (runs / "r-v9dev-baseline-t1-c-02" / "run.json").exists()


def test_finished_runs_are_skipped_and_failed_ones_resume(tmp_path, monkeypatch, capsys):
    suite = _suite(tmp_path)
    _run(tmp_path, suite, monkeypatch=monkeypatch, fail="c-01")
    capsys.readouterr()
    code, runs = _run(tmp_path, suite, monkeypatch=monkeypatch)  # second pass: c-01 now succeeds
    out = capsys.readouterr().out
    assert code == 0
    assert out.count("skipped") == 2 and "1 ran, 2 already done, 0 failed" in out
    assert (runs / "r-v9dev-baseline-t1-c-01" / "run.json").exists()


def test_an_unfinished_run_json_is_not_overwritten_without_the_flag(tmp_path, monkeypatch):
    suite = _suite(tmp_path, n=1)
    stale = tmp_path / "runs" / "r-v9dev-baseline-t1-c-00"
    stale.mkdir(parents=True)
    (stale / "run.json").write_text(json.dumps({"status": "timeout"}))
    code, _ = _run(tmp_path, suite, monkeypatch=monkeypatch)
    assert code == 1 and json.loads((stale / "run.json").read_text())["status"] == "timeout"
    code, _ = _run(tmp_path, suite, "--retry-failed", monkeypatch=monkeypatch)
    assert code == 0 and json.loads((stale / "run.json").read_text())["status"] == "done"


def test_limit_case_filter_and_tag_rules(tmp_path, monkeypatch):
    import pytest

    suite = _suite(tmp_path)
    code, runs = _run(tmp_path, suite, "--limit", "1", monkeypatch=monkeypatch)
    assert code == 0 and [p.name for p in runs.iterdir()] == ["r-v9dev-baseline-t1-c-00"]
    code, runs = _run(tmp_path, suite, "--case", "c-02", monkeypatch=monkeypatch)
    assert code == 0 and (runs / "r-v9dev-baseline-t1-c-02").exists()
    with pytest.raises(SystemExit):
        _run(tmp_path, suite, "--case", "c-99", monkeypatch=monkeypatch)
    with pytest.raises(SystemExit):
        suite_run.main(["--suite", str(suite), "--arm", "baseline", "--tag", "bad-tag"])
    assert suite_run.run_id_for(Path("data/suite/v3_dev"), "harness", "opus55", "c-abc") == "r-v3dev-harness-opus55-c-abc"


def test_every_case_of_an_arm_gets_the_same_commit(tmp_path, monkeypatch):
    """The commit is read once per arm and handed to every case, so a commit made while the arm runs
    cannot split it into two comparability keys."""
    suite, runs = _suite(tmp_path), tmp_path / "runs"
    script = tmp_path / "echo_commit.py"
    script.write_text("import json, pathlib, sys\ncase, run, runs, commit = sys.argv[1:5]\n"
                      "d = pathlib.Path(runs) / run\nd.mkdir(parents=True, exist_ok=True)\n"
                      "(d / 'run.json').write_text(json.dumps(dict(status='done', code_commit=commit)))\n")
    calls = iter(["aaa111", "bbb222", "ccc333"])
    monkeypatch.setattr(suite_run, "head_commit", lambda: next(calls))
    code = suite_run.main(["--suite", str(suite), "--arm", "baseline", "--tag", "t1", "--runs-dir", str(runs),
                           "--launcher", f"{sys.executable} {script} {{case}} {{run_id}} {runs} {{commit}}"])
    assert code == 0
    assert {json.loads((p / "run.json").read_text())["code_commit"] for p in runs.iterdir()} == {"aaa111"}
    assert "GIT_COMMIT={commit}" in suite_run.DEFAULT_LAUNCHER


def test_a_cases_file_selects_the_listed_cases(tmp_path, monkeypatch):
    import pytest

    suite = _suite(tmp_path)
    listed = tmp_path / "cases.txt"
    listed.write_text("c-02\n\nc-00\n")
    code, runs = _run(tmp_path, suite, "--cases-file", str(listed), monkeypatch=monkeypatch)
    assert code == 0 and sorted(p.name for p in runs.iterdir()) == ["r-v9dev-baseline-t1-c-00", "r-v9dev-baseline-t1-c-02"]
    empty = tmp_path / "empty.txt"
    empty.write_text("\n")
    with pytest.raises(SystemExit):
        _run(tmp_path, suite, "--cases-file", str(empty), monkeypatch=monkeypatch)

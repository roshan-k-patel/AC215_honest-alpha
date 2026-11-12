#!/usr/bin/env python3
"""Run one arm over every case of a suite, several cases at a time.

    python3 scripts/suite_run.py --suite data/suite/v3_dev --arm baseline --tag gpt61 --jobs 4

An arm is a make target that runs one case (`baseline`, the free agent; `harness`, the pipeline).
The model, the reasoning effort and the brief framing of the arm come from the environment and the
flags, exactly as for a single `make baseline`:

    LLM_MODEL=anthropic/claude-haiku-5-5 python3 scripts/suite_run.py --suite ... --arm baseline --tag haiku55

Run ids are r-<suite>-<arm>-<tag>-<case id>, so one arm's runs share a prefix the scorer can glob
(`data/runs/r-v3dev-baseline-gpt61-*`). A case whose run folder already holds a finished run is
skipped, so an interrupted arm resumes where it stopped. The exit status is non-zero when any case
failed. Standard library only; the script never reads a key or an env file.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FINISHED = ("done",)  # run.json statuses that count as a finished run
# GIT_COMMIT is fixed once per arm: the code commit is part of the comparability key, so an arm whose
# cases were launched before and after a commit would otherwise split into two keys.
DEFAULT_LAUNCHER = "make --no-print-directory {arm} CASE={case} RUN_ID={run_id} FRAMING={framing} GIT_COMMIT={commit}{smoke}"


def head_commit() -> str:
    out = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else ""


def suite_label(suite: Path) -> str:
    """v3_dev -> v3dev: the suite's folder name without characters that would split the run id."""
    return re.sub(r"[^A-Za-z0-9]", "", suite.name)


def run_id_for(suite: Path, arm: str, tag: str, case_id: str) -> str:
    return f"r-{suite_label(suite)}-{arm}-{tag}-{case_id}"


def case_dirs(suite: Path, limit: int | None = None, only: list[str] | None = None) -> list[Path]:
    cases = sorted(p for p in (suite / "cases").iterdir() if (p / "case.json").is_file())
    if only:
        missing = sorted(set(only) - {p.name for p in cases})
        if missing:
            raise SystemExit(f"not in {suite}/cases: {', '.join(missing)}")
        cases = [p for p in cases if p.name in set(only)]
    return cases[:limit] if limit else cases


def finished(run_dir: Path) -> bool:
    try:
        return json.loads((run_dir / "run.json").read_text()).get("status") in FINISHED
    except (OSError, ValueError):
        return False


def run_one(case: Path, run_id: str, runs_dir: Path, launcher: str, arm: str, framing: str, smoke: bool,
            retry_failed: bool, commit: str = "") -> dict:
    run_dir = runs_dir / run_id
    if finished(run_dir):
        return {"run_id": run_id, "case_id": case.name, "result": "skipped", "status": "done", "seconds": 0.0}
    if (run_dir / "run.json").exists() and not retry_failed:
        return {"run_id": run_id, "case_id": case.name, "result": "failed", "seconds": 0.0,
                "status": "earlier attempt did not finish (use --retry-failed)"}
    cmd = launcher.format(arm=arm, case=shlex.quote(str(case)), run_id=shlex.quote(run_id), framing=shlex.quote(framing),
                          commit=shlex.quote(commit), smoke=" SMOKE=1" if smoke else "")
    run_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    with (run_dir / "launch.log").open("w") as log:
        code = subprocess.run(cmd, shell=True, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    seconds = round(time.time() - started, 1)
    ok = code == 0 and finished(run_dir)
    status = "done" if ok else f"exit {code}" if code else "no finished run.json"
    return {"run_id": run_id, "case_id": case.name, "result": "ok" if ok else "failed", "status": status, "seconds": seconds}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suite", type=Path, required=True, help="suite folder, e.g. data/suite/v3_dev")
    ap.add_argument("--arm", required=True, help="make target that runs one case: baseline or harness")
    ap.add_argument("--tag", required=True, help="label of this configuration in the run ids, e.g. gpt61 or opus55-low")
    ap.add_argument("--framing", default="neutral")
    ap.add_argument("--jobs", type=int, default=4, help="cases run at the same time")
    ap.add_argument("--limit", type=int, default=None, help="only the first N cases (sorted by id)")
    ap.add_argument("--case", action="append", default=None, help="only this case id (repeatable)")
    ap.add_argument("--cases-file", type=Path, default=None, help="only the case ids listed in this file, one per line")
    ap.add_argument("--smoke", action="store_true", help="stub model, no key")
    ap.add_argument("--retry-failed", action="store_true", help="run again the cases whose earlier attempt did not finish")
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "data" / "runs")
    ap.add_argument("--commit", default=None, help="code commit recorded for every run of this arm (default: HEAD now); "
                                                   "pass the arm's original commit when resuming after later commits")
    ap.add_argument("--print-prefix", action="store_true", help="print this arm's run-id prefix and exit")
    ap.add_argument("--launcher", default=os.environ.get("SUITE_RUN_LAUNCHER", DEFAULT_LAUNCHER),
                    help="command template for one case; fields {arm} {case} {run_id} {framing} {smoke}")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.]*", a.tag):
        raise SystemExit("--tag: letters, digits and dots only")
    if a.jobs < 1:
        raise SystemExit("--jobs must be at least 1")
    suite = a.suite if a.suite.is_absolute() else (ROOT / a.suite)
    if a.print_prefix:
        print(run_id_for(suite, a.arm, a.tag, ""))
        return 0
    only = list(a.case or [])
    if a.cases_file:
        only += [line.strip() for line in a.cases_file.read_text().splitlines() if line.strip()]
        if not only:
            raise SystemExit(f"{a.cases_file} lists no case")
    cases = case_dirs(suite, a.limit, only or None)
    if not cases:
        raise SystemExit(f"no cases under {suite}/cases")
    prefix = run_id_for(suite, a.arm, a.tag, "")
    commit = a.commit or head_commit()
    print(f"{len(cases)} cases, arm {a.arm}, tag {a.tag}, framing {a.framing}, {a.jobs} at a time, "
          f"code commit {commit[:12] or 'unknown'}; run ids {prefix}<case>", flush=True)

    def work(case: Path) -> dict:
        r = run_one(case, run_id_for(suite, a.arm, a.tag, case.name), a.runs_dir, a.launcher, a.arm, a.framing, a.smoke,
                    a.retry_failed, commit)
        print(f"  {r['result']:7s} {r['run_id']}  {r['status']}  {r['seconds']}s", flush=True)
        return r

    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        results = list(pool.map(work, cases))
    n = {k: sum(r["result"] == k for r in results) for k in ("ok", "skipped", "failed")}
    print(f"finished: {n['ok']} ran, {n['skipped']} already done, {n['failed']} failed; "
          f"score with RUNS='data/runs/{prefix}*'", flush=True)
    return 1 if n["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())

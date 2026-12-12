"""Research mode end to end on one uploaded dataset: look at it, upload it, run the harness, read the answer.

    make demo-upload                 # a fresh dataset, so its test count starts at zero
    make demo-upload SEED=7          # the same dataset again: its count carries over
    uv run --project src/generator python demo/run_demo.py --help

What it does:
  1. Writes a dataset (demo/make_dataset.py) and shows it with pandas.
  2. Uploads it to the API, which checks it and prepares it.
  3. Runs our harness on it with the locked settings. Every test goes through the test service,
     which counts it and writes it to the log before it answers.
  4. Prints what happened at each of the seven steps, and the finding with the researcher's own
     variable names.
  5. Runs the harness a second time, to show that the count belongs to the dataset.

Needs the stack up (`make up`) and a model key in ../secrets/honest-alpha.env. The model comes from
DEMO_MODEL (default anthropic/claude-haiku-5-5, about a fifth of a cent a run).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
API = os.environ.get("API_URL", "http://localhost:8000")
MODEL = os.environ.get("DEMO_MODEL", "anthropic/claude-haiku-5-5")


def say(title: str) -> None:
    print(f"\n{'=' * 78}\n{title}\n{'=' * 78}")


def get(path: str):
    with urllib.request.urlopen(API + path, timeout=60) as r:
        return json.loads(r.read())


def look(data_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(data_dir / "panel.csv")
    say("1. The dataset, as a researcher would see it in pandas")
    print(f"{len(df):,} rows: {df['firm'].nunique()} firms, {df['month'].nunique()} months, {df['month'].min()} to {df['month'].max()}")
    print("\nFirst rows:")
    print(df.head(5).to_string(index=False))
    candidates = [c for c in df.columns if c not in ("firm", "month", "ret_next")]
    print("\nEach variable (one row per firm and month):")
    print(df[candidates + ["ret_next"]].describe().T[["count", "mean", "std", "min", "max"]].round(3).to_string())
    print(f"\nThe question: which of these {len(candidates) - 1} candidate variables predict next month's return (ret_next)?")
    return df


def upload(data_dir: Path) -> dict:
    say("2. Upload: the API checks the table and prepares it")
    cmd = ["curl", "-sS", "-X", "POST", f"{API}/datasets", "-F", f"data=@{data_dir / 'panel.csv'}",
           "-F", f"dictionary=@{data_dir / 'dictionary.csv'}", "-F", f"hypotheses=@{data_dir / 'hypotheses.yaml'}",
           "-F", "uploaded_by=demo"]
    out = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)
    if "dataset_hash" not in out:
        raise SystemExit(f"upload refused: {json.dumps(out)[:500]}")
    split = out["prepare_manifest"]["split"]
    print(f"dataset id      {out['case_id']}  ({'already uploaded before' if out['existing'] else 'new upload'})")
    print(f"months to test  {split['train'][0]} to {split['train'][1]} ({split['train'][2]} months)")
    print(f"months kept back {split['holdout'][0]} to {split['holdout'][1]} ({split['holdout'][2]} months): no run can test on these")
    print("The columns are relabelled V1, V2, ... The model is told what each one measures and never sees the numbers.")
    return out


def history(dataset_hash: str) -> dict:
    try:
        return get(f"/datasets/{dataset_hash}/history")
    except Exception:  # noqa: BLE001  (no test yet: the API has no history to show)
        return {"count_now": 0, "bar_now": None, "runs": []}


def run_harness(up: dict, run_id: str) -> Path:
    case = ROOT / "data" / "prepared" / up["dataset_hash"] / "cases" / up["case_id"]
    env = dict(os.environ, LLM_MODEL=MODEL)
    for line in (ROOT / "specs" / "harness_frozen.env").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k] = v
    r = subprocess.run(["make", "--no-print-directory", "harness", f"CASE={case}", f"RUN_ID={run_id}"],
                       cwd=ROOT, env=env, capture_output=True, text=True)
    run_dir = ROOT / "data" / "runs" / run_id
    if r.returncode != 0 or not (run_dir / "claim.json").exists():
        raise SystemExit(f"the harness did not finish:\n{(r.stdout + r.stderr)[-1500:]}")
    return run_dir


def story(run_dir: Path, names: dict[str, str]) -> None:
    stage = lambda n: json.loads((run_dir / "stages" / n).read_text())  # noqa: E731
    name = lambda v: f"{names.get(v, v)} ({v})"  # noqa: E731
    run = json.loads((run_dir / "run.json").read_text())

    ideas = stage("01_hypotheses.json")["output"]["hypotheses"]
    print(f"\nStep 1, ideas (model). {len(ideas)} ideas written before any data was seen:")
    for h in ideas:
        print(f"   {name(h['variable']):30s} expected {h['direction']}")

    print("\nSteps 2 and 3, plan and run tests. One locked test per idea, each run by the test service:")
    res = stage("03_results.json")
    print(f"   {'variable':30s} {'statistic':>9s}  {'tests so far':>12s}  {'pass mark':>9s}")
    for x in res["results"]:
        r = x["result"]
        for y in r["results"]:
            print(f"   {name(y['variable']):30s} {abs(y['t_stat']):9.2f}  {r['looks_so_far']:12d}  {r['hurdle']:9.2f}")
    audit = stage("04_audit.json")
    print(f"\n   Above the pass mark after {res['looks_so_far']} tests ({res['hurdle']:.2f}): "
          + (", ".join(name(v) for v in audit.get("candidates", [])) or "nothing"))

    print(f"\nStep 4, review (model). Kept: {', '.join(name(v) for v in audit['kept']) or 'none'}."
          f" Dropped: {', '.join(name(v) for v in audit['rejected']) or 'none'}.")

    rob = stage("05_robustness.json")
    if rob.get("decisions"):
        print("\nStep 5, extra checks (model picks, code runs, each one counted):")
        for d in rob["decisions"]:
            verdict = "keeps its direction" if d["survives_robustness"] else "fails"
            print(f"   {name(d['variable']):30s} {d['checks_run']} checks, {verdict}")

    cond = stage("06_conditional.json")
    if cond.get("decisions") and not cond.get("skipped_reason"):
        print("\nStep 6, re-test (code). Each finding tested again with the others held fixed:")
        for d in cond["decisions"]:
            net = d["net_signed_t"][-1] if d.get("net_signed_t") else None
            verdict = "stands on its own" if d["survives_conditional"] else "DROPPED: nothing left once the others are held fixed"
            print(f"   {name(d['variable']):30s} alone {d['signed_t']:5.2f}   with the others held fixed {net:5.2f}   {verdict}")

    claim = json.loads((run_dir / "claim.json").read_text())
    print(f"\nStep 7, answer (code). Tests counted in this run: {run['looks_counted']}. Final pass mark: {run['hurdle_applied']:.2f}.")
    if claim["claims"]:
        for c in claim["claims"]:
            print(f"   FINDING: {names.get(c['variable'], c['variable'])} predicts next month's return, {c['direction']}, statistic {c['t_stat']:.2f}")
    else:
        print("   No finding. Nothing cleared the pass mark, and that is an allowed answer.")
    usage = run.get("usage") or {}
    print(f"   Model {run['model_id']}, {run['wall_seconds']:.0f} seconds, model-call cost ${usage.get('cost_usd') or 0:.4f}.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=None, help="dataset seed; default is a new one, so the count starts at zero")
    ap.add_argument("--data", type=Path, default=None, help="a folder with panel.csv, dictionary.csv and hypotheses.yaml to use as it is")
    ap.add_argument("--once", action="store_true", help="skip the second run")
    a = ap.parse_args()

    data_dir = a.data or ROOT / "demo" / "data"
    if a.data is None:
        seed = a.seed if a.seed is not None else int(time.time()) % 100000
        subprocess.run([sys.executable, str(ROOT / "demo" / "make_dataset.py"), "--seed", str(seed), "--out", str(data_dir)], check=True)
    look(data_dir)
    up = upload(data_dir)
    case = json.loads((ROOT / "data" / "prepared" / up["dataset_hash"] / "cases" / up["case_id"] / "case.json").read_text())
    names = {c["variable"]: c["name"] for c in case["candidates"]}
    before = history(up["dataset_hash"])
    stamp = time.strftime("%H%M%S")

    say("3. Run our harness on it")
    print(f"Tests already counted on this dataset before this run: {before['count_now']}")
    run_dir = run_harness(up, f"r-demo-{up['case_id'][2:]}-{stamp}a")
    story(run_dir, names)

    after = history(up["dataset_hash"])
    say("4. The log: the count belongs to the dataset")
    print(f"Tests counted on this dataset so far: {after['count_now']}. Pass mark now: {after['bar_now']}. Pass mark for one test: 1.96.")

    if not a.once:
        say("5. A second run on the same dataset")
        run2 = run_harness(up, f"r-demo-{up['case_id'][2:]}-{stamp}b")
        r2 = json.loads((run2 / "run.json").read_text())
        c2 = json.loads((run2 / "claim.json").read_text())
        again = history(up["dataset_hash"])
        last = again["runs"][-1] if again["runs"] else {}
        print(f"It started from a count of {last.get('count_before', after['count_now'])}, where the first run stopped.")
        print(f"New tests counted: {last.get('looks_added', r2['looks_counted'])}. Repeats of earlier tests, returned from the log and not counted again: {last.get('n_repeats', 0)}.")
        print(f"Count now: {again['count_now']}. Pass mark now: {again['bar_now']}.")
        print("Finding: " + (", ".join(f"{names.get(c['variable'], c['variable'])} ({c['direction']})" for c in c2["claims"]) or "none"))

    say("Where to look")
    print(f"Run folder, one file per step:  {run_dir.relative_to(ROOT)}/stages/")
    print(f"Console, this dataset's count:  {API}/console.html  (Your data, then Test counts)")
    print(f"Every test of the first run:    {API}/runs/{run_dir.name}/tests")
    return 0


if __name__ == "__main__":
    sys.exit(main())

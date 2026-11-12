#!/usr/bin/env python3
"""Run a set of harness arms that differ in several two-level settings, and record the design first.

The 32-arm screen of all seven settings, on Haiku, eight cases at a time:

    python3 scripts/factorial.py --design fraction32 --suite data/suite/v3_dev --name screen \\
        --model anthropic/claude-haiku-5-5 --jobs 8

The 8-arm check of three settings in every combination, the other four at today's kept values:

    python3 scripts/factorial.py --design full --factors E,F,G --fixed A=+,B=+,C=+,D=+ \\
        --suite data/suite/v3_dev --name opuscheck --model anthropic/claude-opus-5-5 --jobs 4

Add --dry-run to print the table and the exact commands without running anything.

Factors. The low level (-) comes first and the high level (+) second; + is today's kept value.

    A  direction rule         pre_registered / two_sided         HARNESS_DIRECTION_RULE
    B  conditional check      off / on                           HARNESS_NET_OF_CLAIMS
    C  audit wording          doubt_on_sign / neutral            PROMPTS (a prompt folder, or unset)
    D  hypotheses             5 / 10                             HARNESS_MAX_HYPOTHESES
    E  reasoning effort       low / medium                       LLM_REASONING_EFFORT
    F  what the audit sees    count / full                       HARNESS_AUDIT_VIEW
    G  hypothesis reason      absent / present                   HARNESS_HYPOTHESIS_REASON

Every setting is written out for every arm, including the ones at their default, so a value left in
the shell or in .env cannot reach an arm. The one exception is PROMPTS: the baseline prompts are used
when it is absent, so the + level removes it from the arm's environment.

Designs.
    fraction32  The 2^(7-2) fraction with generators F = ABCD and G = ABDE: 32 arms for seven factors.
                Its defining relation is I = ABCDF = ABDEG = CEFG, so it has resolution IV: no main
                effect shares a column with a two-factor interaction. Three pairs of two-factor
                interactions share a column (CE with FG, CF with EG, CG with EF); the script prints
                every alias.
    full        Every combination of the factors named in --factors, the others fixed by --fixed
                (a factor named in neither is fixed at +).

What is recorded. Before any arm starts, data/runs/experiments/<name>/design.json is written: the
design, its generators and aliases, the factor table, and for every arm its tag, levels, settings,
environment, run-id prefix, the suite, the model and ONE code commit for the whole experiment. If the
file exists with another design or commit the script refuses to start; with the same one it resumes,
and scripts/suite_run.py skips the cases that already finished. After each arm one line is appended
to progress.jsonl. Nothing is scored here: scoring happens once, after every arm has finished.

Arms are tagged <name>NN, NN from 01 in standard order (A changes fastest). Each arm is one call of
scripts/suite_run.py with --arm harness. The exit status is non-zero when any arm has a case that did
not finish. Standard library only; the script never reads a key or an env file, and sets none.
"""

from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import os
import random
import re
import shlex
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import suite_run  # noqa: E402  the arm runner; also the one place that knows how a run id is built

ROOT = Path(__file__).resolve().parents[1]
ARM = "harness"
FACTORS = "ABCDEFG"
UNSET = None      # a setting that must be absent from the arm's environment

# letter: (name, description, {level: label}, {level: {variable: value or UNSET}})
FACTOR_TABLE = {
    "A": ("direction_rule", "whether a result counts only in the direction stated before the data",
          {"-": "pre_registered", "+": "two_sided"},
          {"-": {"HARNESS_DIRECTION_RULE": "pre_registered"}, "+": {"HARNESS_DIRECTION_RULE": "two_sided"}}),
    "B": ("net_of_claims", "the conditional check: each surviving claim tested net of the others",
          {"-": "off", "+": "on"},
          {"-": {"HARNESS_NET_OF_CLAIMS": "0"}, "+": {"HARNESS_NET_OF_CLAIMS": "1"}}),
    "C": ("audit_wording", "whether the audit prompt calls an opposite-sign result a reason for doubt",
          {"-": "doubt_on_sign", "+": "neutral"},
          {"-": {"PROMPTS": "src/harness/prompt_variants/doubt_on_sign"}, "+": {"PROMPTS": UNSET}}),
    "D": ("max_hypotheses", "how many ideas the hypothesis step may write",
          {"-": "5", "+": "10"},
          {"-": {"HARNESS_MAX_HYPOTHESES": "5"}, "+": {"HARNESS_MAX_HYPOTHESES": "10"}}),
    "E": ("reasoning_effort", "the model's reasoning effort",
          {"-": "low", "+": "medium"},
          {"-": {"LLM_REASONING_EFFORT": "low"}, "+": {"LLM_REASONING_EFFORT": "medium"}}),
    "F": ("audit_view", "whether the audit sees every test of the run or only the count",
          {"-": "count", "+": "full"},
          {"-": {"HARNESS_AUDIT_VIEW": "count"}, "+": {"HARNESS_AUDIT_VIEW": "full"}}),
    "G": ("hypothesis_reason", "whether a hypothesis carries a reason field",
          {"-": "absent", "+": "present"},
          {"-": {"HARNESS_HYPOTHESIS_REASON": "0"}, "+": {"HARNESS_HYPOTHESIS_REASON": "1"}}),
}
FRACTION32_BASE = "ABCDE"
FRACTION32_GENERATORS = {"F": "ABCD", "G": "ABDE"}


# ---- word algebra: a word is a set of factor letters, and a product is the symmetric difference ----

def multiply(*words: str) -> str:
    out: set[str] = set()
    for w in words:
        out ^= set(w)
    return "".join(sorted(out))


def defining_relation(generators: dict[str, str]) -> list[str]:
    """Every word equal to the identity: the generator words and all their products."""
    base = [multiply(f, word) for f, word in generators.items()]          # F = ABCD  ->  I = ABCDF
    words = set()
    for n in range(1, len(base) + 1):
        for combo in itertools.combinations(base, n):
            words.add(multiply(*combo))
    return sorted(words, key=lambda w: (len(w), w))


def aliases_of(effect: str, relation: list[str]) -> list[str]:
    return sorted({multiply(effect, w) for w in relation}, key=lambda w: (len(w), w))


def alias_report(generators: dict[str, str], factors: str = FACTORS) -> dict:
    rel = defining_relation(generators)
    mains = {f: aliases_of(f, rel) for f in factors}
    twos = {a + b: aliases_of(a + b, rel) for a, b in itertools.combinations(factors, 2)}
    return {"defining_relation": ["I"] + rel, "resolution": min(len(w) for w in rel),
            "main_effects": mains, "two_factor_interactions": twos,
            "two_factor_pairs_sharing_a_column": sorted({tuple(sorted([k, w])) for k, v in twos.items() for w in v if len(w) == 2})}


# ---- the designs ----

def sign(levels: dict[str, str], word: str) -> str:
    return "+" if sum(levels[f] == "-" for f in word) % 2 == 0 else "-"


def full_rows(varied: str) -> list[dict[str, str]]:
    """Standard order: the first factor changes fastest."""
    rows = []
    for i in range(2 ** len(varied)):
        rows.append({f: "+" if (i >> k) & 1 else "-" for k, f in enumerate(varied)})
    return rows


def fraction32() -> list[dict[str, str]]:
    rows = full_rows(FRACTION32_BASE)
    for r in rows:
        for f, word in FRACTION32_GENERATORS.items():
            r[f] = sign(r, word)
    return [{f: r[f] for f in FACTORS} for r in rows]


def full_design(varied: str, fixed: dict[str, str]) -> list[dict[str, str]]:
    rows = full_rows(varied)
    return [{f: (r[f] if f in r else fixed.get(f, "+")) for f in FACTORS} for r in rows]


def parse_factors(text: str) -> str:
    letters = [x.strip().upper() for x in text.split(",") if x.strip()]
    bad = [x for x in letters if x not in FACTORS]
    if bad or len(set(letters)) != len(letters) or not letters:
        raise SystemExit(f"--factors: a comma-separated list of distinct letters from {FACTORS} (got {text!r})")
    return "".join(letters)


def parse_fixed(text: str | None) -> dict[str, str]:
    out = {}
    for part in (text or "").split(","):
        if not part.strip():
            continue
        m = re.fullmatch(r"\s*([A-Ga-g])\s*=\s*([+-])\s*", part)
        if not m:
            raise SystemExit(f"--fixed: entries look like A=+ or C=- (got {part!r})")
        out[m.group(1).upper()] = m.group(2)
    return out


# ---- arms ----

def arm_environment(levels: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """(variables to set, variables to remove) for one arm. Every factor contributes, at either level."""
    setv, unset = {}, []
    for f in FACTORS:
        for var, value in FACTOR_TABLE[f][3][levels[f]].items():
            if value is UNSET:
                unset.append(var)
            else:
                setv[var] = value
    return setv, sorted(unset)


def build_arms(rows: list[dict[str, str]], name: str, suite: Path) -> list[dict]:
    arms = []
    for i, levels in enumerate(rows, start=1):
        number = f"{i:02d}"
        tag = f"{name}{number}"
        setv, unset = arm_environment(levels)
        arms.append({"arm": number, "tag": tag, "levels": levels,
                     "settings": {FACTOR_TABLE[f][0]: FACTOR_TABLE[f][2][levels[f]] for f in FACTORS},
                     "env": setv, "unset": unset,
                     # the prefix scripts/suite_run.py --print-prefix prints for this arm
                     "run_id_prefix": suite_run.run_id_for(suite, ARM, tag, "")})
    return arms


def identity(design: dict) -> dict:
    """The part of design.json that makes two launches the same experiment."""
    return {k: design[k] for k in ("name", "design", "varied", "fixed", "generators", "suite", "model", "commit")} | {
        "arms": [{k: a[k] for k in ("arm", "tag", "levels", "env", "unset", "run_id_prefix")} for a in design["arms"]]}


def command(arm: dict, suite: Path, jobs: int, commit: str, runs_dir: Path | None, launcher: str | None,
            runner: list[str]) -> list[str]:
    cmd = [*runner, "--suite", str(suite), "--arm", ARM, "--tag", arm["tag"], "--jobs", str(jobs), "--commit", commit]
    if runs_dir is not None:
        cmd += ["--runs-dir", str(runs_dir)]
    if launcher is not None:
        cmd += ["--launcher", launcher]
    return cmd


def child_environment(arm: dict, model: str | None, base: dict | None = None) -> dict:
    env = dict(os.environ if base is None else base)
    for var in arm["unset"]:
        env.pop(var, None)
    env.update(arm["env"])
    if model:
        env["LLM_MODEL"] = model
    return env


def shown(arm: dict, model: str | None, cmd: list[str]) -> str:
    parts = [f"{k}={shlex.quote(v)}" for k, v in sorted(arm["env"].items())]
    if model:
        parts.append(f"LLM_MODEL={shlex.quote(model)}")
    removed = "".join(f"-u {v} " for v in arm["unset"])
    return f"env {removed}{' '.join(parts)} {' '.join(shlex.quote(c) for c in cmd)}"


def finished_cases(runs_dir: Path, prefix: str) -> int:
    return sum(suite_run.finished(p) for p in runs_dir.glob(prefix + "*") if p.is_dir())


def print_table(design: dict) -> None:
    print(f"experiment {design['name']}: design {design['design']}, {len(design['arms'])} arms, suite {design['suite']}, "
          f"model {design['model'] or '(LLM_MODEL from the environment or .env)'}, commit {design['commit'][:12] or 'unknown'}")
    for f in FACTORS:
        name, about, labels, _ = FACTOR_TABLE[f]
        role = "varied" if f in design["varied"] else f"fixed at {design['fixed'].get(f, '+')}"
        print(f"  {f}  {name:18s} - {labels['-']:15s} + {labels['+']:10s} {role:11s} {about}")
    if design["generators"]:
        rep = design["aliases"]
        print("  generators: " + ", ".join(f"{f} = {w}" for f, w in design["generators"].items()))
        print("  defining relation: " + " = ".join(rep["defining_relation"]) + f"   (resolution {rep['resolution']})")
        print("  main effects are aliased with: " + "; ".join(f"{f} = {' = '.join(v)}" for f, v in rep["main_effects"].items()))
        print("  two-factor interactions and their aliases:")
        for k, v in rep["two_factor_interactions"].items():
            print(f"    {k} = {' = '.join(v)}")
        pairs = rep["two_factor_pairs_sharing_a_column"]
        print("  two-factor interactions that share a column: " + (", ".join(f"{a} with {b}" for a, b in pairs) or "none"))
    print("  arm  " + " ".join(FACTORS) + "   tag")
    for a in design["arms"]:
        print(f"  {a['arm']}   " + " ".join(a["levels"][f] for f in FACTORS) + f"   {a['tag']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--design", required=True, choices=("fraction32", "full"))
    ap.add_argument("--factors", default=None, help="full design: the factors to vary, e.g. E,F,G")
    ap.add_argument("--fixed", default=None, help="full design: levels of the other factors, e.g. A=+,B=+,C=+,D=+ (default +)")
    ap.add_argument("--suite", type=Path, required=True, help="suite folder, e.g. data/suite/v3_dev")
    ap.add_argument("--name", required=True, help="experiment name; arms are tagged <name>01, <name>02, ...")
    ap.add_argument("--model", default=None, help="LLM_MODEL for every arm, e.g. anthropic/claude-haiku-5-5")
    ap.add_argument("--jobs", type=int, default=4, help="cases run at the same time within one arm")
    ap.add_argument("--arms-at-once", type=int, default=1, help="arms run at the same time")
    ap.add_argument("--dry-run", action="store_true", help="print the table and the exact commands, and exit")
    ap.add_argument("--only", default=None, help="run only these arms, e.g. 03,07 (for relaunches)")
    ap.add_argument("--randomize", type=int, default=None, metavar="SEED", help="shuffle the run order with this seed")
    ap.add_argument("--commit", default=None, help="the one code commit recorded for every arm (default: HEAD now); "
                                                   "pass the experiment's commit when resuming after later commits")
    ap.add_argument("--experiments-dir", type=Path, default=ROOT / "data" / "runs" / "experiments")
    ap.add_argument("--runs-dir", type=Path, default=None, help="passed to suite_run.py (default: its own, data/runs)")
    ap.add_argument("--launcher", default=None, help="passed to suite_run.py: the command template for one case")
    a = ap.parse_args(argv)

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.]*", a.name):
        raise SystemExit("--name: letters, digits and dots only, because it starts every arm's tag")
    if a.jobs < 1 or a.arms_at_once < 1:
        raise SystemExit("--jobs and --arms-at-once must be at least 1")
    suite = a.suite if a.suite.is_absolute() else (ROOT / a.suite)

    if a.design == "fraction32":
        if a.factors or a.fixed:
            raise SystemExit("--factors and --fixed belong to --design full; fraction32 varies all seven")
        rows, varied, fixed, generators = fraction32(), FACTORS, {}, dict(FRACTION32_GENERATORS)
    else:
        if not a.factors:
            raise SystemExit("--design full needs --factors, e.g. --factors E,F,G")
        varied = parse_factors(a.factors)
        given = parse_fixed(a.fixed)
        clash = sorted(set(given) & set(varied))
        if clash:
            raise SystemExit(f"--fixed names a varied factor: {', '.join(clash)}")
        fixed = {f: given.get(f, "+") for f in FACTORS if f not in varied}
        rows, generators = full_design(varied, fixed), {}

    commit = a.commit or suite_run.head_commit()
    arms = build_arms(rows, a.name, suite)
    design = {
        "name": a.name, "design": a.design, "varied": varied, "fixed": fixed, "generators": generators,
        "aliases": alias_report(generators) if generators else None,
        "factors": {f: {"name": FACTOR_TABLE[f][0], "about": FACTOR_TABLE[f][1], "levels": FACTOR_TABLE[f][2],
                        "environment": FACTOR_TABLE[f][3]} for f in FACTORS},
        "suite": str(suite), "model": a.model, "commit": commit, "arm_target": ARM, "arms": arms,
    }

    todo = arms
    if a.only:
        wanted = [x.strip().zfill(2) for x in a.only.split(",") if x.strip()]
        missing = [x for x in wanted if x not in {m["arm"] for m in arms}]
        if missing:
            raise SystemExit(f"--only: no such arm: {', '.join(missing)}")
        todo = [m for m in arms if m["arm"] in wanted]
    if a.randomize is not None:
        todo = list(todo)
        random.Random(a.randomize).shuffle(todo)
    design["order"] = {"randomize_seed": a.randomize, "arms": [m["arm"] for m in todo]}

    runner = [sys.executable, str(Path(__file__).resolve().parent / "suite_run.py")]
    commands = {m["arm"]: command(m, suite, a.jobs, commit, a.runs_dir, a.launcher, runner) for m in arms}
    print_table(design)
    if a.dry_run:
        print("commands (nothing is run):")
        for m in todo:
            print("  " + shown(m, a.model, commands[m["arm"]]))
        return 0

    out = a.experiments_dir / a.name
    path = out / "design.json"
    if path.exists():
        earlier = json.loads(path.read_text())
        if identity(earlier) != identity(design):
            keys = [k for k in identity(design) if identity(earlier).get(k) != identity(design)[k]]
            raise SystemExit(f"{path} records another experiment under this name (differs in: {', '.join(keys)}). "
                             "Use another --name, or pass the recorded --commit to resume.")
        print(f"resuming {a.name}: the recorded design and commit match; finished cases are skipped")
        design["created"] = earlier.get("created")
        design["launches"] = earlier.get("launches", []) + [{"at": _now(), "order": design["order"], "jobs": a.jobs}]
    else:
        design["created"] = _now()
        design["launches"] = [{"at": design["created"], "order": design["order"], "jobs": a.jobs}]
    out.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(design, indent=1))      # written before the first arm starts
    print(f"design recorded in {path}")

    runs_dir = a.runs_dir if a.runs_dir is not None else ROOT / "data" / "runs"
    n_cases = len(suite_run.case_dirs(suite))
    progress = out / "progress.jsonl"

    def one(m: dict) -> dict:
        started = time.time()
        with (out / f"{m['tag']}.log").open("a") as log:
            code = subprocess.run(commands[m["arm"]], cwd=ROOT, env=child_environment(m, a.model),
                                  stdout=log, stderr=subprocess.STDOUT).returncode
        done = finished_cases(runs_dir, m["run_id_prefix"])
        rec = {"at": _now(), "arm": m["arm"], "tag": m["tag"], "finished": done, "failed": n_cases - done,
               "cases": n_cases, "seconds": round(time.time() - started, 1), "exit_code": code}
        with progress.open("a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        print(f"  arm {m['arm']} {m['tag']}: {done} of {n_cases} finished, {rec['failed']} failed, {rec['seconds']}s", flush=True)
        return rec

    with ThreadPoolExecutor(max_workers=a.arms_at_once) as pool:
        results = list(pool.map(one, todo))
    bad = [r for r in results if r["failed"] or r["exit_code"]]
    print(f"{len(results) - len(bad)} of {len(results)} arms finished every case. Nothing is scored yet: "
          f"score once every arm is done, with RUNS='data/runs/{suite_run.run_id_for(suite, ARM, a.name, '').rstrip('-')}*'")
    if bad:
        print("arms with cases that did not finish: " + ", ".join(r["arm"] for r in bad) +
              f"   (relaunch with --only {','.join(r['arm'] for r in bad)} --commit {commit})")
    return 1 if bad else 0


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


if __name__ == "__main__":
    sys.exit(main())

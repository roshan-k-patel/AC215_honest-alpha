"""Shared pieces of the two analysis scripts (factorial_analysis.py, confirm_analysis.py).

Everything here works on scored run folders: `run.json` and `outcome.json` side by side. The case is
the unit of analysis, and a case is named by its suite build and its case id together, so the same
id in two suites is two cases. Nothing in this module writes a case id or a variable name to an
output file; the scripts keep those to their private `--out` file or leave them out.

Run in the scorer's environment, which supplies numpy, scipy and the scorer package:

    uv run --project src/scorer --frozen python scripts/<script>.py ...
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from scorer.compare import mcnemar_exact, newcombe_paired
from scorer.scorecard import clopper_pearson

ROOT = Path(__file__).resolve().parents[1]

NO_SIGNAL, PADDING = 0, 4
PLANTED_1_TO_3 = (1, 2, 3)
PROVIDERS = ("anthropic/", "openai/")


@dataclass(frozen=True)
class Run:
    """One scored run, reduced to what the analyses use."""
    run_id: str
    case_id: str
    tier: int
    valid: bool
    false_claim: bool                         # at least one false claim, as claimed
    false_claim_after_holdout: bool | None    # the same after the scorer's holdout replay; None when the replay was not done
    n_planted: int                            # planted signals in the case
    n_found: int                              # planted signals found, as claimed
    cost_usd: float | None
    seconds: float | None
    suite_build_id: str = ""                  # the suite the case belongs to
    model_id: str | None = None               # from run.json
    code_commit: str | None = None            # from run.json

    @property
    def key(self) -> tuple[str, str]:
        """What names a case: the suite build and the case id."""
        return (self.suite_build_id, self.case_id)

    @property
    def detection_share(self) -> float | None:
        return self.n_found / self.n_planted if self.n_planted else None

    @property
    def found_all(self) -> bool:
        return self.n_planted > 0 and self.n_found == self.n_planted


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def load_run(folder: Path) -> Run | None:
    """A scored run, or None when the folder has no readable outcome.json (not scored yet)."""
    o = read_json(folder / "outcome.json")
    if not o or "tier" not in o or "case_id" not in o:
        return None
    r = read_json(folder / "run.json") or {}
    per = o.get("per_candidate") or []
    planted = [e for e in per if e.get("planted")]
    valid = bool(o.get("valid_claim"))
    usage = r.get("usage") or {}
    after = o.get("false_claims_after_holdout")
    return Run(
        run_id=str(o.get("run_id") or folder.name), case_id=str(o["case_id"]), tier=int(o["tier"]), valid=valid,
        false_claim=valid and (o.get("false_claims") or 0) > 0,
        # a valid run with no replay recorded is unknown here; it is never read as "no false claim left"
        false_claim_after_holdout=(None if after is None else after > 0) if valid else False,
        n_planted=len(planted),
        n_found=sum(e.get("outcome") == "detection" for e in planted) if valid else 0,
        cost_usd=usage.get("cost_usd"), seconds=r.get("wall_seconds"),
        suite_build_id=str(r.get("suite_build_id") or o.get("suite_build_id") or ""),
        model_id=r.get("model_id"), code_commit=r.get("code_commit"),
    )


def run_folders(runs_dir: Path, prefix: str) -> list[Path]:
    return sorted(p for p in runs_dir.glob(prefix + "*") if p.is_dir())


def load_prefix(runs_dir: Path, prefix: str) -> tuple[list[Run], int]:
    """(scored runs, run folders found) for one run-id prefix. A folder without outcome.json is
    found and unscored."""
    folders = run_folders(runs_dir, prefix)
    runs = [r for r in (load_run(f) for f in folders) if r is not None]
    return runs, len(folders)


def check_prefixes(entries: list[tuple[str, str]], runs_dir: Path) -> None:
    """entries: (what the prefix is for, prefix). Refuses, by SystemExit, a prefix that does not end
    with a dash, a prefix that is listed twice, and any run folder that two entries would both read.
    A prefix without its dash also matches the folders of another arm whose tag starts the same way."""
    undashed = [f"{what}: {p}" for what, p in entries if not p.endswith("-")]
    if undashed:
        raise SystemExit("every run-id prefix must end with '-':\n  " + "\n  ".join(undashed))
    seen: dict[str, str] = {}
    twice = []
    for what, p in entries:
        if p in seen:
            twice.append(f"{p}  ({seen[p]}; {what})")
        seen.setdefault(p, what)
    if twice:
        raise SystemExit("a run-id prefix is listed more than once:\n  " + "\n  ".join(twice))
    owner: dict[Path, tuple[str, str]] = {}
    clashes = set()
    for what, p in entries:
        for folder in run_folders(runs_dir, p):
            if folder in owner:
                clashes.add(f"{owner[folder][1]}  ({owner[folder][0]})  and  {p}  ({what})")
            owner.setdefault(folder, (what, p))
    if clashes:
        raise SystemExit("run folders are matched by more than one prefix:\n  " + "\n  ".join(sorted(clashes)))


def one_per_case(runs: list[Run], prefix_of: dict[str, str], what: str) -> dict[tuple[str, str], Run]:
    """{case key: run}. Two run folders for one case in the same replicate of an arm stop the
    analysis: a relaunch goes into the same run folder, so this means two arms or two attempts were
    listed together. The message names the prefixes and no case."""
    out: dict[tuple[str, str], Run] = {}
    clash: set[str] = set()
    n = 0
    for r in sorted(runs, key=lambda r: r.run_id):
        if r.key in out:
            n += 1
            clash |= {prefix_of.get(r.run_id, "?"), prefix_of.get(out[r.key].run_id, "?")}
        else:
            out[r.key] = r
    if n:
        raise SystemExit(f"{what}: {n} case(s) have more than one run folder, under the prefix(es) {', '.join(sorted(clash))}. "
                         "List one run folder per case in each replicate of an arm.")
    return out


def bare_model(model: str | None) -> str | None:
    """The model id without a leading provider name, so 'anthropic/x' and 'x' are the same model."""
    if model is None:
        return None
    for p in PROVIDERS:
        if model.startswith(p):
            return model[len(p):]
    return model


def holm(pvalues: dict[str, float | None]) -> dict[str, float | None]:
    """Holm's step-down adjustment. Keys with no p-value keep None and do not count as a test."""
    items = sorted(((k, p) for k, p in pvalues.items() if p is not None), key=lambda kp: kp[1])
    m, out, running = len(items), {k: None for k in pvalues}, 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out


def paired_binary(pairs: list[tuple[bool, bool]]) -> dict:
    """pairs: (baseline event, variant event), one per case. Rates, the paired difference
    (variant minus baseline), its Newcombe 95% interval and the exact McNemar test. The p-value is
    rounded for display; a decision uses exact_p(), which works from the counts."""
    n = len(pairs)
    both = sum(b and v for b, v in pairs)
    v_only = sum(v and not b for b, v in pairs)
    b_only = sum(b and not v for b, v in pairs)
    neither = n - both - v_only - b_only
    return {
        "n_pairs": n,
        "baseline_events": both + b_only, "variant_events": both + v_only,
        "baseline_rate": rnd((both + b_only) / n) if n else None,
        "variant_rate": rnd((both + v_only) / n) if n else None,
        "difference": rnd((v_only - b_only) / n) if n else None,
        "difference_ci95": newcombe_paired(both, v_only, b_only, neither),
        "both": both, "variant_only": v_only, "baseline_only": b_only, "neither": neither,
        "mcnemar_p": rnd(mcnemar_exact(v_only, b_only), 6),
    }


def exact_p(c: dict) -> float:
    """The exact McNemar p of a paired comparison, from its counts (never from the rounded value)."""
    return mcnemar_exact(c["variant_only"], c["baseline_only"])


def rate(k: int, n: int) -> dict:
    return {"k": k, "n": n, "rate": rnd(k / n) if n else None, "ci95": clopper_pearson(k, n)}


def rnd(x: float | None, nd: int = 4) -> float | None:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return None
    return round(float(x), nd)


def pct(x: float | None, signed: bool = False) -> str:
    if x is None:
        return "n/a"
    return f"{100 * x:+.1f}%" if signed else f"{100 * x:.1f}%"


def interval(ci: list | tuple | None, signed: bool = True) -> str:
    if not ci or ci[0] is None or ci[1] is None:
        return "n/a"
    return f"{pct(ci[0], signed)} to {pct(ci[1], signed)}"


def pval(p: float | None) -> str:
    if p is None:
        return "n/a"
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def forbidden_from_suites(suites: list[Path]) -> list[str]:
    """Strings from the answer keys that must never be logged (real signal names, human case ids,
    case seeds), for the check done before anything is sent to W&B."""
    from scorer import tracking

    keys = []
    for suite in suites:
        for p in sorted((suite / "answer_keys").glob("*/answer_key.json")):
            k = read_json(p)
            if k:
                keys.append(k)
    return tracking.forbidden_strings(keys)

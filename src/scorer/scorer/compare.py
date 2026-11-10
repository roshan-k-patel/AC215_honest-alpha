"""Paired comparison of a variant configuration against a baseline on the cases both ran.

Unit of pairing: the case (opaque id). Both arms ran the same case, so their outcomes are paired
and the comparison removes case-to-case difficulty. Per tier, two binary outcomes:
    false_positive   the run made at least one false claim (family-wise, as in the scorecard)
    detection        the planted signal was detected (planted tiers; one pair per planted signal)
A pair counts only when both runs have a valid claim; pairs dropped for invalid claims are
counted. If an arm ran a case more than once, its first run by run id is used and the rest are
counted as duplicates.

For each outcome: both rates, difference = variant - baseline, a 95% interval for the paired
difference (Newcombe 1998, method 10: Wilson score limits for each margin combined with the
phi correlation of the pairs, phi shrunk when ad > bc), and the exact McNemar test on the discordant pairs (two-sided
binomial test of variant_only vs baseline_only at p = 1/2).

Tuning is multiple testing. Every comparison is appended to a ledger (JSON lines), and each
result carries n_variants_vs_baseline, the number of distinct variants compared against that
baseline so far including this one, and a Bonferroni-adjusted McNemar p (p times that count).
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from scipy.stats import binom, norm

from .scorecard import KEY_FIELDS, key_id

Z95 = float(norm.ppf(0.975))


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (c - h, c + h)


def newcombe_paired(both: int, v_only: int, b_only: int, neither: int, z: float = Z95) -> list[float] | None:
    """95% interval for p_variant - p_baseline from paired binary outcomes (Newcombe method 10)."""
    n = both + v_only + b_only + neither
    if n == 0:
        return None
    p1, p2 = (both + v_only) / n, (both + b_only) / n         # variant, baseline
    l1, u1 = wilson(both + v_only, n, z)
    l2, u2 = wilson(both + b_only, n, z)
    den = (both + v_only) * (b_only + neither) * (both + b_only) * (v_only + neither)
    # phi of the 2x2 table; when ad > bc, ad - bc is shrunk by n/2 (Newcombe's adjustment), which keeps
    # the interval from collapsing to zero width when there are no discordant pairs
    num = both * neither - v_only * b_only
    if num > 0:
        num = max(num - n / 2, 0.0)
    phi = num / math.sqrt(den) if den > 0 else 0.0
    d = p1 - p2
    lo = d - math.sqrt(max((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2, 0.0))
    hi = d + math.sqrt(max((u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2, 0.0))
    return [round(max(lo, -1.0), 4), round(min(hi, 1.0), 4)]


def mcnemar_exact(v_only: int, b_only: int) -> float:
    m = v_only + b_only
    if m == 0:
        return 1.0
    return float(min(1.0, 2 * binom.cdf(min(v_only, b_only), m, 0.5)))


def _paired_stats(pairs: list[tuple[bool, bool]], n_variants: int) -> dict:
    """pairs: (baseline event, variant event)."""
    both = sum(b and v for b, v in pairs)
    v_only = sum(v and not b for b, v in pairs)
    b_only = sum(b and not v for b, v in pairs)
    neither = len(pairs) - both - v_only - b_only
    n = len(pairs)
    p = mcnemar_exact(v_only, b_only)
    return {
        "n_pairs": n,
        "baseline_rate": round((both + b_only) / n, 4) if n else None,
        "variant_rate": round((both + v_only) / n, 4) if n else None,
        "difference": round((v_only - b_only) / n, 4) if n else None,
        "difference_ci95": newcombe_paired(both, v_only, b_only, neither),
        "both": both, "variant_only": v_only, "baseline_only": b_only, "neither": neither,
        "mcnemar_p": round(p, 6), "mcnemar_p_bonferroni": round(min(1.0, p * n_variants), 6),
    }


def _by_case(outs: list[dict]) -> tuple[dict[str, dict], int]:
    first, dup = {}, 0
    for o in sorted(outs, key=lambda o: str(o.get("run_id"))):
        if o["case_id"] in first:
            dup += 1
        else:
            first[o["case_id"]] = o
    return first, dup


def paired_compare(baseline: list[dict], variant: list[dict], n_variants: int = 1) -> dict:
    """Per-tier paired false-positive and detection comparisons on the shared cases."""
    b, b_dup = _by_case(baseline)
    v, v_dup = _by_case(variant)
    shared = sorted(set(b) & set(v))
    tiers: dict[str, dict] = {}
    dropped = defaultdict(int)
    for tier in sorted({b[c]["tier"] for c in shared}):
        cases = [c for c in shared if b[c]["tier"] == tier]
        valid = [c for c in cases if b[c]["valid_claim"] and v[c]["valid_claim"]]
        dropped[str(tier)] = len(cases) - len(valid)
        fp = [(b[c]["false_claims"] > 0, v[c]["false_claims"] > 0) for c in valid]
        det = []
        for c in valid:
            bd = {e["variable"]: e["outcome"] == "detection" for e in b[c]["per_candidate"] if e["planted"]}
            vd = {e["variable"]: e["outcome"] == "detection" for e in v[c]["per_candidate"] if e["planted"]}
            det += [(bd[x], vd[x]) for x in sorted(bd) if x in vd]
        tiers[str(tier)] = {"false_positive": _paired_stats(fp, n_variants)}
        if det:
            tiers[str(tier)]["detection"] = _paired_stats(det, n_variants)
    return {"n_shared_cases": len(shared), "n_baseline_only_cases": len(set(b) - set(v)),
            "n_variant_only_cases": len(set(v) - set(b)), "duplicates_ignored": {"baseline": b_dup, "variant": v_dup},
            "pairs_dropped_invalid": dict(dropped), "tiers": tiers}


# --- ledger: every comparison we make is counted ---------------------------------------------

def ledger_entries(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def record_comparison(path: Path, baseline_id: str, variant_id: str, suite_build_ids: list[str], n_shared: int) -> int:
    """Append this comparison; return the number of distinct variants compared against the baseline
    so far, this one included."""
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "baseline_key_id": baseline_id,
             "variant_key_id": variant_id, "suite_build_ids": suite_build_ids, "n_shared_cases": n_shared}
    with path.open("a") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    return variants_tried(path, baseline_id)


def variants_tried(path: Path, baseline_id: str) -> int:
    return len({e["variant_key_id"] for e in ledger_entries(path) if e["baseline_key_id"] == baseline_id})


def resolve_key(spec: str, keys: dict[str, dict]) -> str:
    """A key id or a unique prefix of one (at least 4 characters)."""
    if len(spec) < 4:
        raise ValueError(f"key id prefix {spec!r} is too short (use at least 4 characters)")
    hits = [k for k in keys if k.startswith(spec)]
    if len(hits) != 1:
        avail = ", ".join(f"{k} ({keys[k].get('model_id')}, {keys[k].get('brief_framing')})" for k in sorted(keys))
        raise ValueError(f"{'no' if not hits else 'ambiguous'} comparability key matches {spec!r}; available: {avail}")
    return hits[0]


def group_by_key(outcomes: list[dict]) -> tuple[dict[str, list[dict]], dict[str, dict]]:
    by, keys = defaultdict(list), {}
    for o in outcomes:
        k = {f: (o.get("_key") or {}).get(f) for f in KEY_FIELDS}
        kid = key_id(k)
        by[kid].append(o)
        keys[kid] = k
    return dict(by), keys

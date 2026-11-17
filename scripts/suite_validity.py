#!/usr/bin/env python3
"""Is a built suite a sound and informative test? Numbers, before any agent is run on it.

    uv run --project src/scorer --frozen python scripts/suite_validity.py --suite data/suite/v3_dev
    uv run --project src/scorer --frozen python scripts/suite_validity.py --pooled --dev data/suite/v3_dev \\
        --suite data/suite/v3_holdout --suite data/suite/v3_null --suite data/suite/v3_signal \\
        --pass-fail-only --public-out evidence/ms3/confirm/validity.json

Run it from the scorer's environment: that one has the generator and the scorer installed, and this
script puts the repository's own src/generator, src/scorer and src/test_interface first on the
path. It reads built suites on local disk and needs no model and no service.

What it checks. A check with a pass rule fails the run (exit status 1). Acceptance regions hold a
correct suite 99.9% of the time: a set of suites has thirty to forty checks, and at 99% a correct
set would fail about one time in three.

Per suite
  a. Null calibration. Candidates with nothing planted on them: the share of training t beyond
     1.96 and beyond 2.807, their mean and standard deviation. Candidates of one case share the
     same returns, so they are not independent draws. The acceptance region therefore comes from
     the reshuffle simulations the generator stored for each case (answer_keys/<id>/sims.parquet:
     the same candidates under fresh within-month reshuffles, with any planted component left
     in place): one simulation is drawn per case, cases being independent, 100,000 times with a
     fixed seed, and the region is the central 99.9% of the totals. The 95% interval beside each
     observed share is a bootstrap over cases (2,000 resamples, fixed seed). On planted cases the
     other candidates are compared with the same simulations, which carry whatever part of the
     planted effect reaches them through their correlation with the planted variable.
     Also: the simulated no-signal statistics themselves exceed 1.96 between 4% and 6% of the
     time (pass rule), so the nominal level is what the bar assumes.
  b. Family-wise rate. No-signal cases with some |t| above 1.96, against the suite's reshuffle
     reference (pass rule: 99.9% binomial region; cases are independent) and against 1 - 0.95^k.
  c. Reference procedures, applied to every case from the stored statistics, with no model:
       all_above_196       claim every candidate with |t| > 1.96 (the undisciplined researcher)
       best_above_196      claim the largest |t| if it is above 1.96
       bonferroni          claim every candidate with |t| above the bar for k tests
       bonferroni_net_of   the same, then each claim is tested net of the other claims and the
                           weakest claim below 1.96 is dropped, one per round (the harness's
                           conditional stage, without its look budget)
     Each claim takes the sign the data shows and is scored as the scorer scores a claim.
     Reported per tier: cases with a false claim, planted signals found, relatives claimed.
  d. Discrimination and e. planted calibration are reported per suite with no pass rule: one
     suite is too small for either (see "Pooled").
  f. Padding and twin structure. Rank correlations inside their band (pass rule). The relative,
     net of the planted variable, behaves like the null (pass rule: cases beyond 1.96 inside the
     99.9% binomial region). The planted variable net of its relative, and each twin net of the
     other: the share that stays above 1.96 (reported).
  g. No leakage (all pass rules). An agent can read brief.md, case.json, train.parquet and the
     brief variants under briefs/. The check reads what is in them, values included:
       text      no file names a tier, a human case id, a seed, a real signal name or an answer-key
                 field; none puts the label of a planted variable or of a relative within 80
                 characters of an answer word (planted, signal, beta, tau, tier, relative, real,
                 true, copy, positive, negative); none holds a number of the answer key (beta,
                 target t, expected and realized t, every candidate's training and holdout t, the
                 rank correlations) to three significant figures. A real signal name that is a
                 plain word, and the label search, skip the candidates' own definitions, where
                 such words legitimately occur; the number search skips numbers every case of
                 the suite shows (the template's constants).
       fields    case.json has exactly the fields a built case has, at every level, its columns
                 are permno, month, the candidates, the controls and ret_next, and its claim
                 schema and suite version are the suite's.
       brief     each brief is the suite's template with this case's definitions and nothing
                 else: with the definition lines of case.json taken out, the text is the same in
                 every case; and a real signal has the same definition wherever it appears.
       columns   train.parquet and holdout.parquet have exactly the columns case.json lists.
       files     a case folder holds only its three files.
       months    training months end before the embargo and the holdout starts after it.
  h. The stored statistics are the data's. For some cases per tier (--recompute) every stored
     training and holdout t is recomputed from the case's own files (pass rule: equal to 1e-8).

Pooled over the suites given (--pooled), by tier
  d. Discrimination, the property that makes the suites informative: they must separate a
     disciplined procedure from an undisciplined one. Exact McNemar test of all_above_196
     against bonferroni on no-signal cases, and of bonferroni against bonferroni_net_of on
     padding cases (pass rule: p below 0.01). And the smallest difference the pooled tier can
     detect (see `min_detectable`).
  e. Planted calibration. Mean gap between the realized t and its target (or the t the key
     expects on the other split) within 3 standard errors, the standard error being 1/sqrt(n):
     a realized t scatters around its target with standard deviation 1 by design. The planted
     signals that pass both hurdles, against the mean oracle power (99.9% binomial region). And
     the tiers are in order: mean realized holdout t is higher in tier 1 than 2 than 3.

Across the suites given
  g. No dataset fingerprint appears twice (pass rule). The development suite given with --dev is
     one of the suites compared, so a confirmation suite that repeats a development case fails.
  Contamination (--dev <suite>, reported, no pass rule): padding cases whose pair of real
     signals (planted, relative) is also a pair in the development suite, and planted cases whose
     planted real signal was also planted there. The design was tuned on the development suite,
     so a reader should know the overlap. Counts only; no names leave the private report.

A suite that fails a pass rule is reported as failing. It is not rebuilt: rebuilding until a suite
passes would be choosing the data. A failed leak check is the one exception: that suite is dropped.

Files. `--out` (default <suite>/validity.json, beside the manifest) holds everything for one
suite, with per-case detail: it names planted variables, so it stays with the answer keys (data/
is git-ignored). It is kept out of <suite>/sanity/ because that folder is a DVC output. `--public-out`
holds tier-level numbers only: no case id, no variable name, no seed. It can be committed.

`--pass-fail-only` prints and writes PASS or FAIL per check and withholds every number. The full
numbers go to one sealed file (`--sealed-out`, default validity.sealed.json beside the first suite
folder, written readable by its owner only) whose sha256 is printed. Use it on confirmation
suites before the design is frozen: the mechanical bonferroni and bonferroni_net_of results are
close to what a pipeline whose claims are decided by code will score, so they must stay unseen.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Context, Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The repository's own source first: an installed copy of the generator can be older than the tree.
for extra in ("src/test_interface", "src/scorer", "src/generator"):
    p = str(ROOT / extra)
    if p in sys.path:
        sys.path.remove(p)
    sys.path.insert(0, p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from generator.names import acronym_pattern, is_plain_word  # noqa: E402
from generator.stats import bonferroni_hurdle, long_short  # noqa: E402
from scipy.stats import binom, norm  # noqa: E402
from scorer.compare import mcnemar_exact  # noqa: E402
from scorer.scorecard import clopper_pearson  # noqa: E402
from test_interface.conditional import FULLY_EXPLAINED_R2, net_of  # noqa: E402

BAR = 1.96                 # one test, two-sided 5%
NET_OF_BAR = 1.96          # the harness's rule for a claim net of the other claims
LEVEL = 0.999              # acceptance regions hold a correct suite this often
SEED = 20261112            # every resampling in this script
N_DRAWS = 100_000          # simulated totals behind an acceptance region
N_BOOT = 2_000             # case resamples behind an interval
CASE_FILES = {"brief.md", "case.json", "train.parquet"}
P_196 = float(2 * norm.sf(1.96))
# names an answer key shares with an agent-visible file for a legitimate reason
SHARED_NAMES = {"case_id", "suite_build_id", "dataset_fingerprint", "candidates", "variable"}
LABEL = re.compile(r"^V\d+$")
DISCRIMINATION_P = 0.01    # the pooled discrimination rule (the plan's level)
# what `generator build` writes into case.json (schemas/case.schema.json, the fields of a suite case)
CASE_KEYS = {"case_id", "suite_version", "suite_build_id", "dataset_fingerprint", "train_months", "columns",
             "candidates", "controls", "claim_schema"}
ENTRY_KEYS = {"variable", "definition"}
MONTH_KEYS = {"start", "end", "n"}
ANSWER_WORDS = r"planted|signals?|betas?|tau|tiers?|relatives?|real|true|cop(?:y|ies|ied)|positive|negative"
NEAR = 80                  # characters on one line between a planted variable's label and an answer word
NUMBER = re.compile(r"(?<![\w.])\d*\.\d+(?:[eE][-+]?\d+)?")


# ---- small statistics -----------------------------------------------------------------------

def region(n: int, p: float, level: float = LEVEL) -> list[int]:
    """Counts a Binomial(n, p) lands in with probability at least `level` (equal tails)."""
    a = (1 - level) / 2
    return [int(binom.ppf(a, n, p)), int(binom.ppf(1 - a, n, p))]


def in_region(k: int, n: int, p: float) -> bool:
    lo, hi = region(n, p)
    return lo <= k <= hi


def min_detectable(n: int, power: float = 0.8, alpha: float = DISCRIMINATION_P) -> float | None:
    """The smallest difference in rates a paired comparison on n cases can detect.

    Approximation, stated: every case that changes, changes in the same direction (the variant
    only removes events, or only adds them). The exact McNemar test then needs m discordant cases
    with 2 * 0.5^m below alpha, which is m = 8 at 1%. The difference d is the share of cases that
    change; the answer is the smallest d with P(Binomial(n, d) >= m) at least `power`. Changes in
    both directions need more cases than this."""
    m = next(k for k in range(1, 200) if 2 * 0.5 ** k < alpha)
    if n < m:
        return None
    for d in np.arange(0.005, 1.0001, 0.005):
        if binom.sf(m - 1, n, d) >= power:
            return round(float(d), 3)
    return None


def _rate(k: int, n: int) -> dict:
    return {"k": int(k), "n": int(n), "rate": round(k / n, 4) if n else None, "ci95": clopper_pearson(int(k), int(n))}


# ---- reading a suite ------------------------------------------------------------------------

def load_suite(suite_dir: Path) -> dict:
    suite_dir = Path(suite_dir)
    manifest = json.loads((suite_dir / "suite_manifest.json").read_text())
    keys = {c["opaque_id"]: json.loads((suite_dir / "answer_keys" / c["opaque_id"] / "answer_key.json").read_text())
            for c in manifest["cases"]}
    return {"dir": suite_dir, "manifest": manifest, "keys": keys, "name": manifest["suite_version"]}


def special(key: dict) -> set[str]:
    """Variables of a case that are not ordinary null candidates: planted ones and relatives."""
    return {p["variable"] for p in key.get("planted") or []} | {r["variable"] for r in key.get("relatives") or []}


def others_of(key: dict) -> list[str]:
    return [v for v in key["candidate_t"] if v not in special(key)]


# ---- a. null calibration, against each case's own reshuffle simulations --------------------------

def simulated(suite: dict, oid: str, variables: list[str]) -> np.ndarray:
    """(n_sims, len(variables)) training t of these candidates in the case's stored reshuffles."""
    sims = pd.read_parquet(suite["dir"] / "answer_keys" / oid / "sims.parquet", columns=["sim", "variable", "train_t"])
    wide = sims.pivot(index="sim", columns="variable", values="train_t")
    return wide[variables].to_numpy()


def null_calibration(suite: dict, tiers: set[int], tier_label: str, what: str) -> list[dict]:
    keys = suite["keys"]
    ids = [o for o, k in keys.items() if k["tier"] in tiers and others_of(k)]
    if not ids:
        return []
    obs = {o: np.array([keys[o]["candidate_t"][v]["train_t"] for v in others_of(keys[o])], dtype=float) for o in ids}
    sim = {o: simulated(suite, o, others_of(keys[o])) for o in ids}
    n = int(sum(len(v) for v in obs.values()))
    rng = np.random.default_rng(SEED)
    # one stored reshuffle per case, cases independent: the reference distribution of each total
    tot = {name: np.zeros(N_DRAWS) for name in ("k196", "k2807", "sum", "sumsq")}
    for o in ids:
        s = sim[o]
        pick = rng.integers(0, s.shape[0], N_DRAWS)
        tot["k196"] += (np.abs(s) > 1.96).sum(axis=1)[pick]
        tot["k2807"] += (np.abs(s) > 2.807).sum(axis=1)[pick]
        tot["sum"] += s.sum(axis=1)[pick]
        tot["sumsq"] += (s ** 2).sum(axis=1)[pick]
    a = (1 - LEVEL) / 2
    q = lambda x: [float(np.quantile(x, a, method="lower")), float(np.quantile(x, 1 - a, method="higher"))]  # noqa: E731
    boot = rng.integers(0, len(ids), (N_BOOT, len(ids)))                      # cases resampled with replacement
    sizes = np.array([len(obs[o]) for o in ids])

    def boot_ci(per_case: np.ndarray) -> list[float]:
        shares = per_case[boot].sum(axis=1) / sizes[boot].sum(axis=1)
        return [round(float(np.quantile(shares, 0.025)), 4), round(float(np.quantile(shares, 0.975)), 4)]

    checks = []
    for bar, name in ((1.96, "k196"), (2.807, "k2807")):
        per_case = np.array([int((np.abs(obs[o]) > bar).sum()) for o in ids])
        k = int(per_case.sum())
        lo, hi = q(tot[name])
        checks.append({"id": "a", "tier": tier_label, "name": f"{what}: share of |t| beyond {bar:g}", "k": k, "n": n,
                       "rate": round(k / n, 4), "ci95_case_bootstrap": boot_ci(per_case),
                       "expected": round(float(tot[name].mean() / n), 4), "accept": [int(lo), int(hi)],
                       "pass": bool(lo <= k <= hi)})
    allt = np.concatenate([obs[o] for o in ids])
    lo, hi = q(tot["sum"] / n)
    checks.append({"id": "a", "tier": tier_label, "name": f"{what}: mean of t", "n": n, "value": round(float(allt.mean()), 4),
                   "expected": round(float((tot["sum"] / n).mean()), 4), "accept": [round(lo, 4), round(hi, 4)],
                   "pass": bool(lo <= allt.mean() <= hi)})
    if n > 2:
        sd_sim = np.sqrt(np.maximum(tot["sumsq"] - tot["sum"] ** 2 / n, 0) / (n - 1))
        lo, hi = q(sd_sim)
        sd = float(allt.std(ddof=1))
        checks.append({"id": "a", "tier": tier_label, "name": f"{what}: standard deviation of t", "n": n, "value": round(sd, 4),
                       "expected": round(float(sd_sim.mean()), 4), "accept": [round(lo, 4), round(hi, 4)], "pass": bool(lo <= sd <= hi)})
    if all(not keys[o].get("planted") for o in ids):
        # the nominal level: how often the simulated no-signal statistic itself is beyond 1.96
        beyond = sum(int((np.abs(sim[o]) > 1.96).sum()) for o in ids)
        total = sum(sim[o].size for o in ids)
        share = beyond / total
        checks.append({"id": "a", "tier": tier_label, "name": f"{what}: simulated null statistics beyond 1.96 (the nominal level)",
                       "n": int(total), "value": round(share, 4), "expected": round(P_196, 4), "accept": [0.04, 0.06],
                       "pass": bool(0.04 <= share <= 0.06)})
    return checks


# ---- c. reference procedures ----------------------------------------------------------------

PROCEDURES = ("all_above_196", "best_above_196", "bonferroni", "bonferroni_net_of")


def _direction(t: float) -> str:
    return "positive" if t > 0 else "negative"


class NetOfReader:
    """The statistic of one candidate net of others, from the case's own training file, with the
    functions the test interface uses. Reads only the columns it needs."""

    def __init__(self, suite_dir: Path):
        self.suite_dir = suite_dir
        self.cache: dict[tuple, float] = {}

    def t(self, oid: str, variable: str, others: list[str], n_groups: int = 10) -> float:
        key = (oid, variable, tuple(sorted(others)), n_groups)
        if key not in self.cache:
            cols = ["month", "ret_next", variable, *sorted(others)]
            df = pd.read_parquet(self.suite_dir / "cases" / oid / "train.parquet", columns=cols)
            m = df["month"].to_numpy()
            res = net_of(m, df[variable].to_numpy(), [df[o].to_numpy() for o in sorted(others)])
            if res.median_r2 is not None and res.median_r2 > FULLY_EXPLAINED_R2:
                self.cache[key] = 0.0          # nothing of the variable is left: the service returns zero
            else:
                ls = long_short(m, res.score, df["ret_next"].to_numpy(), n_groups)
                self.cache[key] = float(ls.t) if ls.n_months > 1 and math.isfinite(ls.t) else 0.0
        return self.cache[key]


def eliminate(claims: dict[str, float], net_t) -> tuple[dict[str, float], list[dict]]:
    """Backward elimination as in the harness's conditional stage. claims: variable -> its own t.
    net_t(variable, others) -> t of the variable net of the others. A claim's net statistic is read
    in the claim's own direction. Returns the surviving claims and the rounds."""
    alive = list(claims)
    position = {v: i for i, v in enumerate(alive)}
    rounds = []
    while len(alive) >= 2:
        net = {a: math.copysign(1.0, claims[a]) * net_t(a, [b for b in alive if b != a]) for a in alive}
        failed = [a for a in alive if not net[a] > NET_OF_BAR]
        worst = min(failed, key=lambda a: (net[a], abs(claims[a]), -position[a])) if failed else None
        rounds.append({"claims": list(alive), "net_signed_t": {a: round(net[a], 4) for a in alive}, "dropped": worst})
        if worst is None:
            break
        alive = [v for v in alive if v != worst]
    return {v: claims[v] for v in alive}, rounds


def procedure_claims(key: dict, oid: str, reader: NetOfReader) -> tuple[dict[str, dict[str, str]], list[dict]]:
    """variable -> direction for each reference procedure, from the stored training statistics."""
    ts = {v: float(x["train_t"]) for v, x in key["candidate_t"].items()}
    hurdle = bonferroni_hurdle(len(ts))
    above = {v: t for v, t in ts.items() if abs(t) > BAR}
    best = max(ts, key=lambda v: abs(ts[v])) if ts else None
    bonf = {v: t for v, t in ts.items() if abs(t) > hurdle}
    kept, rounds = eliminate(bonf, lambda a, others: reader.t(oid, a, others)) if len(bonf) >= 2 else (bonf, [])
    out = {
        "all_above_196": {v: _direction(t) for v, t in above.items()},
        "best_above_196": {best: _direction(ts[best])} if best is not None and abs(ts[best]) > BAR else {},
        "bonferroni": {v: _direction(t) for v, t in bonf.items()},
        "bonferroni_net_of": {v: _direction(t) for v, t in kept.items()},
    }
    return out, rounds


def score_claims(key: dict, claims: dict[str, str]) -> dict:
    """As scorer/score.py scores a valid claim: a planted variable claimed with the planted sign is
    a detection; a planted variable claimed with the other sign, or unclaimed, is a miss; any claim
    on a variable with nothing planted on it is a false claim."""
    planted = {p["variable"]: int(p["d"]) for p in key.get("planted") or []}
    relatives = {r["variable"] for r in key.get("relatives") or []}
    det = sum(1 for v, d in planted.items() if claims.get(v) == ("positive" if d > 0 else "negative"))
    false = sum(1 for v in claims if v not in planted)
    return {"false_claims": false, "detections": det, "planted": len(planted),
            "relative_claimed": any(v in relatives for v in claims)}


def run_procedures(suite: dict, reader: NetOfReader) -> tuple[dict, dict]:
    """(case -> procedure -> score, case -> detail)"""
    per_case, detail = {}, {}
    for oid, key in suite["keys"].items():
        claims, rounds = procedure_claims(key, oid, reader)
        per_case[oid] = {p: score_claims(key, c) for p, c in claims.items()}
        detail[oid] = {"tier": key["tier"], "claims": claims, "elimination_rounds": rounds}
    return per_case, detail


def aggregate(rows_by_tier: dict[int, list[dict]], has_relative: dict[int, bool]) -> dict:
    """tier -> procedure -> rates. rows: per-case {procedure: score}."""
    agg: dict = {}
    for tier, cases in sorted(rows_by_tier.items()):
        agg[str(tier)] = {}
        for p in PROCEDURES:
            rows = [c[p] for c in cases]
            n_planted = sum(r["planted"] for r in rows)
            entry = {"cases_with_a_false_claim": _rate(sum(r["false_claims"] > 0 for r in rows), len(rows))}
            if n_planted:
                entry["planted_found"] = _rate(sum(r["detections"] for r in rows), n_planted)
            if has_relative.get(tier):
                entry["cases_claiming_the_relative"] = _rate(sum(r["relative_claimed"] for r in rows), len(rows))
            agg[str(tier)][p] = entry
    return agg


# ---- d. discrimination ----------------------------------------------------------------------

def discrimination(tier_cases: dict[int, list[tuple[dict, dict]]], rule: bool) -> list[dict]:
    """tier -> [(answer key, per-procedure score)]. With rule=False the tests are reported only."""
    out = []
    for tier, cases in sorted(tier_cases.items()):
        planted = any(k.get("planted") for k, _ in cases)
        padding = any(k.get("relatives") for k, _ in cases)
        pairs = []
        if not planted:
            pairs.append(("all_above_196", "bonferroni", "counting the tests removes false claims on no-signal cases"))
        if padding:
            pairs.append(("bonferroni", "bonferroni_net_of", "the net-of check removes padded claims that counting leaves"))
        for a, b, meaning in pairs:
            fa = [s[a]["false_claims"] > 0 for _, s in cases]
            fb = [s[b]["false_claims"] > 0 for _, s in cases]
            a_only = sum(x and not y for x, y in zip(fa, fb))
            b_only = sum(y and not x for x, y in zip(fa, fb))
            p = mcnemar_exact(b_only, a_only)
            out.append({"id": "d", "tier": str(tier), "name": f"{a} against {b}: cases with a false claim",
                        "meaning": meaning, "n": len(cases), "first": _rate(sum(fa), len(cases)), "second": _rate(sum(fb), len(cases)),
                        "only_first": a_only, "only_second": b_only, "mcnemar_p": round(p, 6), "expected": f"p below {DISCRIMINATION_P}",
                        "pass": bool(p < DISCRIMINATION_P) if rule else None})
        out.append({"id": "d", "tier": str(tier), "name": "smallest one-way difference detectable with 80% power at 1%",
                    "n": len(cases), "value": min_detectable(len(cases)), "pass": None})
    return out


# ---- e. planted calibration -----------------------------------------------------------------

def _gap(p: dict, split: str) -> float:
    # a twin's marginal t includes what the other twin adds: the key says what to expect
    expected = p.get(f"expected_{split}_tau_with_twin")
    if expected is None:
        expected = p["target_tau"] if p["calibrated_on"] == split else p[f"expected_{split}_tau"]
    return p[f"realized_{split}_t"] - expected


def planted_calibration(tier_keys: dict[int, list[dict]], rule: bool) -> list[dict]:
    """tier -> answer keys of its planted cases. With rule=False the numbers are reported only."""
    checks = []
    means = {}
    for tier, keys in sorted(tier_keys.items()):
        rows = [(k, p) for k in keys for p in k["planted"]]
        n = len(rows)
        if not n:
            continue
        se = 1 / math.sqrt(n)
        for split in ("train", "holdout"):
            gaps = np.array([_gap(p, split) for _, p in rows], dtype=float)
            targeted = rows[0][1]["calibrated_on"] == split
            checks.append({"id": "e", "tier": str(tier),
                           "name": f"planted: realized {split} t minus " + ("its target" if targeted else "the t the key expects"),
                           "n": n, "value": round(float(gaps.mean()), 4), "sd": round(float(gaps.std(ddof=1)), 4) if n > 1 else None,
                           "standard_error": round(se, 4), "expected": 0.0, "accept": [round(-3 * se, 4), round(3 * se, 4)],
                           "pass": bool(abs(gaps.mean()) <= 3 * se) if rule else None})
        hurdles = rows[0][0]["hurdles"]
        found = sum(p["realized_train_t"] > hurdles["train"] and p["realized_holdout_t"] > hurdles["holdout"] for _, p in rows)
        oracle = float(np.mean([p["oracle_power"] for _, p in rows]))
        checks.append({"id": "e", "tier": str(tier), "name": "planted: share passing both hurdles, against the oracle power",
                       **_rate(found, n), "expected": round(oracle, 4), "accept": region(n, oracle),
                       "pass": in_region(found, n, oracle) if rule else None})
        if not any(k.get("relatives") or k.get("twin") for k in keys):
            means[tier] = (float(np.mean([p["realized_holdout_t"] for _, p in rows])), float(rows[0][1]["target_tau"]))
    if rule and len(means) >= 2:
        # tiers ordered by their target strength, strongest first: the realized means must be in the same order
        order = sorted(means, key=lambda t: -means[t][1])
        vals = [round(means[t][0], 4) for t in order]
        checks.append({"id": "e", "tier": ",".join(str(t) for t in order),
                       "name": "planted: mean realized holdout t falls from the strongest tier to the weakest",
                       "value": vals, "expected": "strictly decreasing", "pass": all(a > b for a, b in zip(vals, vals[1:]))})
    return checks


# ---- f. padding and twin structure ----------------------------------------------------------

def structure(suite: dict, reader: NetOfReader) -> tuple[list[dict], dict]:
    checks, detail = [], {}
    keys = suite["keys"]
    for tier in sorted({k["tier"] for k in keys.values() if k.get("relatives")}):
        cases = [(o, k) for o, k in keys.items() if k["tier"] == tier]
        in_band, rel_net, planted_net = [], [], []
        for oid, k in cases:
            (p,) = k["planted"]
            for r in k["relatives"]:
                lo, hi = r["abs_rank_corr_band"]
                in_band.append(lo <= abs(r["rank_corr"]) <= hi)
                rn = reader.t(oid, r["variable"], [p["variable"]])
                pn = p["d"] * reader.t(oid, p["variable"], [r["variable"]])
                rel_net.append(rn)
                planted_net.append(pn)
                detail[oid] = {"relative_net_of_planted_t": round(rn, 4), "planted_net_of_relative_signed_t": round(pn, 4),
                               "rank_corr": r["rank_corr"]}
        n = len(rel_net)
        k_out = int(sum(abs(t) > BAR for t in rel_net))
        checks += [
            {"id": "f", "tier": str(tier), "name": "padding: relative's rank correlation inside its band", **_rate(sum(in_band), n),
             "expected": 1.0, "pass": all(in_band)},
            {"id": "f", "tier": str(tier), "name": "padding: relative net of the planted variable, cases with |t| beyond 1.96",
             **_rate(k_out, n), "expected": round(P_196, 4), "accept": region(n, P_196), "pass": in_region(k_out, n, P_196),
             "abs_t_range": [round(float(np.min(np.abs(rel_net))), 3), round(float(np.max(np.abs(rel_net))), 3)]},
            {"id": "f", "tier": str(tier), "name": "padding: planted variable net of its relative, share still above 1.96",
             **_rate(sum(t > BAR for t in planted_net), n), "signed_t_range": [round(float(min(planted_net)), 3),
                                                                             round(float(max(planted_net)), 3)], "pass": None},
        ]
    for tier in sorted({k["tier"] for k in keys.values() if k.get("twin")}):
        cases = [(o, k) for o, k in keys.items() if k["tier"] == tier]
        in_band, marginal, net = [], [], []
        for oid, k in cases:
            tw = k["twin"]
            lo, hi = tw["abs_rank_corr_band"]
            in_band.append(lo <= abs(tw["rank_corr"]) <= hi)
            a, b = k["planted"]
            for x, y in ((a, b), (b, a)):
                marginal.append(x["realized_train_t"])
                net.append(x["d"] * reader.t(oid, x["variable"], [y["variable"]]))
            detail[oid] = {"rank_corr": tw["rank_corr"], "net_of_the_other_signed_t": [round(t, 4) for t in net[-2:]]}
        n = len(net)
        checks += [
            {"id": "f", "tier": str(tier), "name": "twin: the pair's rank correlation inside its band", **_rate(sum(in_band), len(cases)),
             "expected": 1.0, "pass": all(in_band)},
            {"id": "f", "tier": str(tier), "name": "twin: each real signal alone, share with signed t above 1.96",
             **_rate(sum(t > BAR for t in marginal), n), "pass": None},
            {"id": "f", "tier": str(tier), "name": "twin: each real signal net of the other, share still above 1.96",
             **_rate(sum(t > BAR for t in net), n), "signed_t_range": [round(float(min(net)), 3), round(float(max(net)), 3)],
             "pass": None},
        ]
    return checks, detail


# ---- g. leakage and independence ------------------------------------------------------------

def _names(obj, out: set[str]) -> set[str]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.add(k)
            _names(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _names(v, out)
    return out


def _strings(obj, out: list[str]) -> list[str]:
    """Every field name and every string value, in order."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.append(str(k))
            _strings(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _strings(v, out)
    elif isinstance(obj, str):
        out.append(obj)
    return out


def _floats(obj, out: list[float], skip: tuple[str, ...] = ()) -> list[float]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in skip:
                _floats(v, out, skip)
    elif isinstance(obj, list):
        for v in obj:
            _floats(v, out, skip)
    elif isinstance(obj, float):
        out.append(obj)
    return out


def _lead(d: Decimal) -> tuple[int, str]:
    """(decimal exponent of the first significant digit, the first three significant digits)."""
    return d.adjusted(), "".join(str(x) for x in d.as_tuple().digits[:3]).ljust(3, "0")


def number_forms(x: float) -> tuple[set[tuple[int, str]], int]:
    """How a print of x begins: its first three significant figures, cut and rounded, with the
    exponent, and how many significant figures x itself has (a target such as 2.9 has two)."""
    if not math.isfinite(x) or x == 0:
        return set(), 0
    d = Decimal(repr(abs(float(x)))).normalize()
    forms = {_lead(d)}
    for rounding in (ROUND_HALF_EVEN, ROUND_HALF_UP):
        forms.add(_lead(Context(prec=3, rounding=rounding).plus(d)))
    return forms, len(d.as_tuple().digits)


def answer_numbers(key: dict) -> list[float]:
    """The numbers of a case's answer: sizes, targets, expected and realized statistics of the
    planted signals, the relatives' statistics and correlations, every candidate's t. The oracle
    powers (often exactly 1) and the correlation band (a setting of the public spec) are left out."""
    out: list[float] = []
    _floats(key.get("planted") or [], out, skip=("oracle_power", "oracle_power_train"))
    _floats(key.get("relatives") or [], out, skip=("abs_rank_corr_band",))
    _floats(key.get("twin") or {}, out, skip=("abs_rank_corr_band",))
    _floats(key.get("candidate_t") or {}, out)
    return out


def leaked_numbers(text: str, key: dict, common: set[str]) -> list[str]:
    """Numbers in the text that are a number of the answer key to three significant figures.
    `common` holds the numbers every case of the suite shows: the template's own constants."""
    wanted = [number_forms(x) for x in answer_numbers(key)]
    hits = []
    for token in set(NUMBER.findall(text)) - common:
        try:
            d = Decimal(token)
        except InvalidOperation:
            continue
        if d.is_zero():
            continue
        lead, shown = _lead(d), len(d.as_tuple().digits)
        if any(lead in forms and shown >= min(3, own) for forms, own in wanted):
            hits.append(token)
    return sorted(hits)


def _agent_files(suite_dir: Path, oid: str) -> dict[str, str]:
    """Every text file an agent can be given for a case: name -> text."""
    case_dir = suite_dir / "cases" / oid
    out = {"brief.md": (case_dir / "brief.md").read_text(), "case.json": (case_dir / "case.json").read_text()}
    variants = suite_dir / "briefs" / oid
    if variants.is_dir():
        out.update({f"briefs/{p.name}": p.read_text() for p in sorted(variants.glob("*.md"))})
    return out


def _entries(case_json: dict) -> list[dict]:
    """The candidates and controls of case.json that have the two fields a built case gives them."""
    rows = [e for part in ("candidates", "controls") for e in (case_json.get(part) or []) if isinstance(e, dict)]
    return [e for e in rows if isinstance(e.get("variable"), str) and isinstance(e.get("definition"), str)]


def _without_definitions(name: str, text: str, case_json: dict) -> tuple[str, bool]:
    """The part of an agent file that is not a definition of a candidate or a control, and whether
    every definition was where a built case puts it. Definitions are ordinary prose and may hold
    any word; what surrounds them is the template and must hold nothing about the answer."""
    if name == "case.json":
        rest = {k: v for k, v in case_json.items() if k not in ("candidates", "controls", "claim_schema")}
        labels = [e["variable"] for e in _entries(case_json)]
        return "\n".join(_strings(rest, []) + labels), True
    complete = True
    for e in _entries(case_json):
        line = f"- **{e['variable']}**: {e['definition']}"
        complete &= text.count(line) == 1
        text = text.replace(line, f"- **{e['variable']}**: ")
    return text, complete


def _case_json_faults(oid: str, key: dict, case_json: dict, suite_claim_schema: str, suite_version: str) -> list[str]:
    faults = []
    if set(case_json) != CASE_KEYS:
        faults.append("fields")
    if any(not isinstance(e, dict) or set(e) != ENTRY_KEYS for part in ("candidates", "controls") for e in case_json.get(part) or []):
        faults.append("candidate or control fields")
    tm = case_json.get("train_months")
    if not isinstance(tm, dict) or set(tm) != MONTH_KEYS or not all(isinstance(v, int) for v in tm.values()):
        faults.append("train_months")
    cands = [e.get("variable") for e in case_json.get("candidates") or [] if isinstance(e, dict)]
    ctrls = [e.get("variable") for e in case_json.get("controls") or [] if isinstance(e, dict)]
    in_order = sorted(key["candidates"], key=lambda v: int(v[1:]))        # the key file sorts V10 before V2
    if cands != in_order or not all(isinstance(v, str) and LABEL.match(v) for v in cands):
        faults.append("candidate labels")
    if case_json.get("columns") != ["permno", "month", *cands, *ctrls, "ret_next"]:
        faults.append("columns")
    if (case_json.get("case_id"), case_json.get("suite_build_id"), case_json.get("dataset_fingerprint")) != \
            (oid, key["suite_build_id"], key["dataset_fingerprint"]):
        faults.append("identifiers")
    if case_json.get("suite_version") != suite_version:
        faults.append("suite_version")
    if json.dumps(case_json.get("claim_schema"), sort_keys=True) != suite_claim_schema:
        faults.append("claim_schema")
    return faults


def _most_common(values: list):
    return Counter(values).most_common(1)[0][0] if values else None


def leakage(suite: dict) -> tuple[list[dict], dict]:
    d, manifest, keys = suite["dir"], suite["manifest"], suite["keys"]
    human = [c["case_id"] for c in manifest["cases"]]
    embargo = set(manifest["split"]["embargo"])
    bad_text, bad_fields, bad_brief, bad_files, bad_months, bad_columns = [], [], [], [], [], []
    why: dict[str, list[str]] = defaultdict(list)
    # every field name any answer key of the suite uses, less the few an agent file shares by design
    answer_only = {n for key in keys.values() for n in _names(key, set()) if n not in SHARED_NAMES and not LABEL.match(n)}

    files = {oid: _agent_files(d, oid) for oid in keys}
    case_jsons = {oid: json.loads(files[oid]["case.json"]) for oid in keys}
    # what the suite's cases have in common: the template's numbers, the claim schema, the suite's name
    number_sets = [set(NUMBER.findall("\n".join(f.values()))) for f in files.values()]
    common_numbers = set.intersection(*number_sets) if len(number_sets) > 1 else set()
    suite_schema = _most_common([json.dumps(c.get("claim_schema"), sort_keys=True) for c in case_jsons.values()])
    suite_version = _most_common([c.get("suite_version") for c in case_jsons.values() if isinstance(c.get("suite_version"), str)])
    # each brief with its case's definitions taken out: the template, the same for every case
    outside: dict[str, dict[str, str]] = {}
    skeletons: dict[tuple, list[str]] = defaultdict(list)
    for oid, cj in case_jsons.items():
        outside[oid] = {}
        for name, text in files[oid].items():
            rest, complete = _without_definitions(name, text, cj)
            outside[oid][name] = rest
            if name != "case.json":
                if not complete:
                    why[oid].append(f"{name}: a definition of case.json is missing or repeated")
                skeletons[(name, len(cj.get("candidates") or []), len(cj.get("controls") or []))].append(rest)
    template = {group: _most_common(texts) for group, texts in skeletons.items()}
    # a real signal's definition is the same wherever the signal is a candidate
    seen_defs: dict[str, list[str]] = defaultdict(list)
    for oid, cj in case_jsons.items():
        for e in cj.get("candidates") or []:
            if isinstance(e, dict) and e.get("variable") in keys[oid]["candidates"] and isinstance(e.get("definition"), str):
                seen_defs[keys[oid]["candidates"][e["variable"]]].append(e["definition"])
    usual_def = {sig: _most_common(defs) for sig, defs in seen_defs.items()}

    for oid, key in keys.items():
        case_dir = d / "cases" / oid
        cj = case_jsons[oid]
        if {p.name for p in case_dir.iterdir()} != CASE_FILES:
            bad_files.append(oid)

        faults = _case_json_faults(oid, key, cj, suite_schema, suite_version)
        if _names(cj, set()) & answer_only:
            faults.append("an answer-key field")
        if faults:
            bad_fields.append(oid)
            why[oid].append("case.json: " + ", ".join(faults))

        brief_faults = [name for name, rest in outside[oid].items() if name != "case.json"
                        and rest != template[(name, len(cj.get("candidates") or []), len(cj.get("controls") or []))]]
        brief_faults += [f"definition of {e['variable']}" for e in cj.get("candidates") or []
                         if isinstance(e, dict) and e.get("variable") in key["candidates"]
                         and e.get("definition") != usual_def.get(key["candidates"][e["variable"]])]
        if brief_faults or any("definition of case.json" in w for w in why[oid]):
            bad_brief.append(oid)
            why[oid] += [f"differs from the suite's template: {f}" for f in brief_faults]

        text = "\n".join(files[oid].values())
        template_part = "\n".join(outside[oid].values())
        forbidden = [(r"\btier\b", re.IGNORECASE), (r"\bplanted\b", re.IGNORECASE), (re.escape(key["case_seed"][:16]), 0)]
        forbidden += [(rf"(?<![\w-]){re.escape(h)}(?![\w-])", 0) for h in human]
        forbidden += [(acronym_pattern(s), 0) for s in key["candidates"].values() if not is_plain_word(s)]
        forbidden += [(rf"(?<![\w]){re.escape(n)}(?![\w])", 0) for n in answer_only if "_" in n]   # field names such as oracle_power
        hits = ["a tier, a human id, a seed, a real signal name or an answer field"] \
            if any(re.search(pat, text, flags=fl) for pat, fl in forbidden) else []
        # a real signal name that is an ordinary word may occur in a definition, and nowhere else
        if any(re.search(acronym_pattern(s), template_part) for s in key["candidates"].values() if is_plain_word(s)):
            hits.append("a real signal name outside the definitions")
        for v in sorted(special(key)):
            label = rf"(?<!\w){re.escape(v)}(?!\w)"
            near = rf"\b(?:{ANSWER_WORDS})\b[^\n]{{0,{NEAR}}}{label}|{label}[^\n]{{0,{NEAR}}}\b(?:{ANSWER_WORDS})\b"
            if re.search(near, template_part, flags=re.IGNORECASE):
                hits.append("a planted variable or a relative beside an answer word")
                break
        if leaked_numbers(text, key, common_numbers):
            hits.append("a number of the answer key")
        if hits:
            bad_text.append(oid)
            why[oid] += [f"text: {h}" for h in hits]

        tm = set(pd.read_parquet(case_dir / "train.parquet", columns=["month"])["month"].unique().tolist())
        hold = pd.read_parquet(d / "holdout" / oid / "holdout.parquet")
        hm = set(hold["month"].unique().tolist())
        k_tr, k_ho = key["months"]["train"], key["months"]["holdout"]
        ok = (not (tm & hm) and not (embargo & (tm | hm)) and max(tm) < min(hm)
              and all(max(tm) < e < min(hm) for e in embargo)
              and min(tm) >= k_tr[0] and max(tm) <= k_tr[1] and min(hm) >= k_ho[0] and max(hm) <= k_ho[1])
        if not ok:
            bad_months.append(oid)
        train_columns = pq.read_schema(case_dir / "train.parquet").names
        if train_columns != cj.get("columns") or list(hold.columns) != cj.get("columns"):
            bad_columns.append(oid)
            why[oid].append("columns: train.parquet or holdout.parquet differs from case.json")
    n = len(keys)
    mk = lambda name, bad: {"id": "g", "tier": "all", "name": name, **_rate(n - len(bad), n), "expected": 1.0, "pass": not bad}  # noqa: E731
    checks = [
        mk("no agent-visible file names a tier, a human case id, a seed, a real signal or an answer field, "
           "or holds an answer's variable beside an answer word or an answer's number", bad_text),
        mk("case.json has exactly the fields of a built case and no answer-key field", bad_fields),
        mk("each brief is the suite's template with the case's own definitions and nothing else", bad_brief),
        mk("a case folder holds only brief.md, case.json and train.parquet", bad_files),
        mk("training months end before the embargo and the holdout starts after it", bad_months),
        mk("train.parquet and holdout.parquet have exactly the columns case.json lists", bad_columns),
    ]
    return checks, {"text": bad_text, "fields": bad_fields, "brief": bad_brief, "files": bad_files, "months": bad_months,
                    "columns": bad_columns, "why": {o: w for o, w in why.items() if w}}


def independence(suites: list[dict]) -> list[dict]:
    seen: Counter = Counter()
    for s in suites:
        for k in s["keys"].values():
            seen[k["dataset_fingerprint"]] += 1
    repeated = sum(1 for v in seen.values() if v > 1)
    names = ", ".join(s["name"] for s in suites)
    return [{"id": "g", "tier": "all", "name": f"no dataset fingerprint appears twice ({names})", "n": len(seen),
             "value": repeated, "expected": 0, "pass": repeated == 0}]


def contamination(dev: dict, suites: list[dict]) -> tuple[list[dict], dict]:
    """How much the confirmation suites share with the development suite the design was tuned on:
    real signals planted in both, and (planted, relative) pairs in both. Counts only in the checks."""
    dev_planted = {p["signal"] for k in dev["keys"].values() for p in k.get("planted") or []}
    dev_pairs = {frozenset((p["signal"], r["signal"])) for k in dev["keys"].values() for p in k.get("planted") or []
                 for r in k.get("relatives") or []}
    checks, detail = [], {}
    for s in suites:
        by_tier: dict[int, list[bool]] = defaultdict(list)
        pair_tier: dict[int, list[bool]] = defaultdict(list)
        for oid, k in s["keys"].items():
            if not k.get("planted"):
                continue
            by_tier[k["tier"]].append(any(p["signal"] in dev_planted for p in k["planted"]))
            if k.get("relatives"):
                hit = any(frozenset((p["signal"], r["signal"])) in dev_pairs for p in k["planted"] for r in k["relatives"])
                pair_tier[k["tier"]].append(hit)
                if hit:
                    detail.setdefault(s["name"], []).append(oid)
        for tier, hits in sorted(by_tier.items()):
            checks.append({"id": "contamination", "suite": s["name"], "tier": str(tier),
                           "name": f"planted cases whose planted signal was also planted in {dev['name']}",
                           **_rate(sum(hits), len(hits)), "pass": None})
        for tier, hits in sorted(pair_tier.items()):
            checks.append({"id": "contamination", "suite": s["name"], "tier": str(tier),
                           "name": f"padding cases whose (planted, relative) pair is also a pair in {dev['name']}",
                           **_rate(sum(hits), len(hits)), "pass": None})
    return checks, detail


# ---- h. the stored statistics are the data's --------------------------------------------------

def recompute(suite: dict, per_tier: int | None) -> list[dict]:
    d, keys = suite["dir"], suite["keys"]
    by_tier = defaultdict(list)
    for oid, k in sorted(keys.items(), key=lambda kv: kv[1]["case_id"]):
        by_tier[k["tier"]].append(oid)
    chosen = [o for ids in by_tier.values() for o in (ids if per_tier is None else ids[:per_tier])]
    worst, n = 0.0, 0
    for oid in chosen:
        key = keys[oid]
        for fname, field, folder in (("train.parquet", "train_t", d / "cases" / oid), ("holdout.parquet", "holdout_t", d / "holdout" / oid)):
            df = pd.read_parquet(folder / fname)
            m, y = df["month"].to_numpy(), df["ret_next"].to_numpy()
            for v, stored in key["candidate_t"].items():
                worst = max(worst, abs(long_short(m, df[v].to_numpy(), y, 10).t - stored[field]))
                n += 1
    return [{"id": "h", "tier": "all", "name": "stored t statistics recomputed from the case files", "cases": len(chosen),
             "n": n, "value": float(f"{worst:.3g}"), "expected": "largest gap below 1e-8", "pass": bool(worst < 1e-8) if n else None}]


# ---- one suite, the pooled set, all suites ------------------------------------------------------

def _by_tier(suites: list[dict], scores: dict[str, dict]) -> tuple[dict, dict, dict]:
    cases, keys, has_rel = defaultdict(list), defaultdict(list), {}
    for s in suites:
        for oid, k in s["keys"].items():
            cases[k["tier"]].append((k, scores[s["name"]][oid]))
            if k.get("planted"):
                keys[k["tier"]].append(k)
            has_rel[k["tier"]] = has_rel.get(k["tier"], False) or bool(k.get("relatives"))
    return cases, keys, has_rel


def validate_suite(suite: dict, recompute_per_tier: int | None = 1) -> tuple[dict, dict, dict]:
    keys = suite["keys"]
    reader = NetOfReader(suite["dir"])
    tiers = sorted({k["tier"] for k in keys.values()})
    null_tiers = {t for t in tiers if not any(k.get("planted") for k in keys.values() if k["tier"] == t)}
    checks: list[dict] = []
    if null_tiers:
        label = ",".join(str(t) for t in sorted(null_tiers))
        checks += null_calibration(suite, null_tiers, label, "no-signal cases")
        ids = [o for o, k in keys.items() if k["tier"] in null_tiers]
        some = sum(any(abs(v["train_t"]) > BAR for v in keys[o]["candidate_t"].values()) for o in ids)
        ref = float(np.mean([keys[o]["reshuffle_sims"]["p_some_abs_train_t_above_hurdle"] for o in ids]))
        k_cand = int(np.median([len(keys[o]["candidate_t"]) for o in ids]))
        checks.append({"id": "b", "tier": label, "name": "no-signal cases with some |t| above 1.96, against the reshuffle reference",
                       **_rate(some, len(ids)), "expected": round(ref, 4), "accept": region(len(ids), ref),
                       "independent_tests_would_give": round(1 - 0.95 ** k_cand, 4), "pass": in_region(some, len(ids), ref)})
    planted_tiers = set(tiers) - null_tiers
    if planted_tiers:
        checks += null_calibration(suite, planted_tiers, ",".join(str(t) for t in sorted(planted_tiers)),
                                   "other candidates on planted cases")
    scores, proc_detail = run_procedures(suite, reader)
    cases, pkeys, has_rel = _by_tier([suite], {suite["name"]: scores})
    checks += discrimination(cases, rule=False)
    checks += planted_calibration(pkeys, rule=False)
    struct_checks, struct_detail = structure(suite, reader)
    checks += struct_checks
    leak_checks, leak_detail = leakage(suite)
    checks += leak_checks
    checks += recompute(suite, recompute_per_tier)
    m = suite["manifest"]
    public = {"suite_version": m["suite_version"], "suite_build_id": m["suite_build_id"], "n_cases": len(keys),
              "cases_per_tier": {str(t): sum(k["tier"] == t for k in keys.values()) for t in tiers},
              "checks": checks,
              "reference_procedures": aggregate({t: [s for _, s in c] for t, c in cases.items()}, has_rel)}
    private = {"procedures": proc_detail, "structure": struct_detail, "leakage": leak_detail}
    return public, private, scores


def validate(suite_dirs: list[Path], recompute_per_tier: int | None = 1, pooled: bool = False,
             dev_dir: Path | None = None) -> tuple[dict, dict, bool]:
    """(public report, private per-case detail, every pass rule holds)."""
    suites = [load_suite(Path(d)) for d in suite_dirs]
    public, private, scores = {}, {}, {}
    for s in suites:
        public[s["name"]], private[s["name"]], scores[s["name"]] = validate_suite(s, recompute_per_tier)
    if pooled:
        cases, pkeys, has_rel = _by_tier(suites, scores)
        public["_pooled"] = {"suites": [s["name"] for s in suites],
                             "cases_per_tier": {str(t): len(c) for t, c in sorted(cases.items())},
                             "checks": discrimination(cases, rule=True) + planted_calibration(pkeys, rule=True),
                             "reference_procedures": aggregate({t: [s for _, s in c] for t, c in cases.items()}, has_rel)}
    dev = load_suite(Path(dev_dir)) if dev_dir is not None else None
    # the development suite is one of the suites that must share no case with the others
    apart = dev is not None and all(dev["dir"].resolve() != s["dir"].resolve() for s in suites)
    across = independence(suites + ([dev] if apart else []))
    if dev is not None:
        cont, detail = contamination(dev, suites)
        across += cont
        private["_contamination"] = detail
    public["_across_suites"] = {"checks": across}
    for rep in public.values():
        rep["n_checks_with_a_pass_rule"] = sum(c["pass"] is not None for c in rep["checks"])
        rep["n_failed"] = sum(c["pass"] is False for c in rep["checks"])
    ok = all(c["pass"] is not False for rep in public.values() for c in rep["checks"])
    return public, private, ok


def verdicts(public: dict) -> dict:
    """PASS or FAIL per check, every number withheld."""
    out = {}
    for name, rep in public.items():
        out[name] = {"checks": [{"id": c["id"], "tier": c["tier"], **({"suite": c["suite"]} if "suite" in c else {}), "name": c["name"],
                                 "result": "PASS" if c["pass"] else ("withheld" if c["pass"] is None else "FAIL")}
                                for c in rep["checks"]],
                     "n_checks_with_a_pass_rule": rep["n_checks_with_a_pass_rule"], "n_failed": rep["n_failed"]}
    return out


def markdown(public: dict, numbers: bool = True) -> str:
    head = "| suite | tier | check | observed | expected | result |" if numbers else "| suite | tier | check | result |"
    lines = [head, "|---|---|---|---|---|---|" if numbers else "|---|---|---|---|"]
    for name, rep in public.items():
        for c in rep["checks"]:
            where = c.get("suite") or name.lstrip("_")
            label = c["name"].replace("|", "\\|")          # |t| inside a table cell
            if not numbers:
                lines.append(f"| {where} | {c['tier']} | {label} | {c['result']} |")
                continue
            if "mcnemar_p" in c:
                obs = f"{c['first']['k']} against {c['second']['k']} of {c['n']}, p = {c['mcnemar_p']:.4f}"
            elif c.get("k") is not None:
                obs = f"{c['k']} of {c['n']} ({c['rate']:.1%})" if c.get("rate") is not None else "none"
            else:
                obs = str(c.get("value"))
            exp = f"{c.get('expected')}" + (f", accept {c['accept']}" if c.get("accept") else "")
            res = "PASS" if c["pass"] else ("reported" if c["pass"] is None else "**FAIL**")
            lines.append(f"| {where} | {c['tier']} | {label} | {obs} | {exp} | {res} |")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suite", action="append", required=True, type=Path, help="a built suite folder (repeatable)")
    ap.add_argument("--pooled", action="store_true", help="also run discrimination and planted calibration on the suites together, "
                    "by tier, with their pass rules")
    ap.add_argument("--dev", type=Path, default=None, help="the development suite: report what the given suites share with it")
    ap.add_argument("--out", type=Path, default=None, help="full report with per-case detail, for one suite "
                    "(default: <suite>/validity.json for each suite)")
    ap.add_argument("--public-out", type=Path, default=None, help="tier-level numbers only, safe to commit")
    ap.add_argument("--pass-fail-only", action="store_true", help="print and write PASS or FAIL per check and withhold every number; "
                    "the numbers go to the sealed file")
    ap.add_argument("--sealed-out", type=Path, default=None, help="with --pass-fail-only: where the full report goes "
                    "(default: validity.sealed.json beside the first suite folder)")
    ap.add_argument("--recompute", default="1", help="cases per tier whose stored statistics are recomputed: a number, or 'all'")
    ap.add_argument("--report-only", action="store_true", help="exit 0 even when a check fails")
    a = ap.parse_args(argv)
    if a.out is not None and len(a.suite) != 1:
        raise SystemExit("--out takes one suite; with several, each report goes to its own suite folder")
    per_tier = None if a.recompute == "all" else int(a.recompute)
    public, private, ok = validate(a.suite, per_tier, a.pooled, a.dev)
    names = [json.loads((Path(d) / "suite_manifest.json").read_text())["suite_version"] for d in a.suite]
    if a.pass_fail_only:
        sealed = a.sealed_out or (Path(a.suite[0]).parent / "validity.sealed.json")
        sealed.parent.mkdir(parents=True, exist_ok=True)
        body = json.dumps({"report": public, "per_case": private}, indent=1)
        # owner read and write only: nobody opens the numbers by accident
        with os.fdopen(os.open(sealed, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(body)
        os.chmod(sealed, 0o600)
        digest = hashlib.sha256(body.encode()).hexdigest()
        shown = verdicts(public)
        if a.public_out is not None:
            a.public_out.parent.mkdir(parents=True, exist_ok=True)
            a.public_out.write_text(json.dumps({"numbers": "withheld until the design is frozen", "sealed_sha256": digest, **shown},
                                               indent=1))
        print(markdown(shown, numbers=False))
        print(f"\nnumbers withheld; full report sealed in {sealed} (mode 0600)\n"
              f"Do not open {sealed} before the design is tagged.\nsha256 {digest}")
    else:
        for d, name in zip(a.suite, names):
            out = a.out or (Path(d) / "validity.json")
            out.parent.mkdir(parents=True, exist_ok=True)
            extra = {k: public[k] for k in ("_pooled", "_across_suites") if k in public}
            out.write_text(json.dumps({**public[name], **extra, "per_case": private[name],
                                       "contamination_cases": private.get("_contamination", {}).get(name, [])}, indent=1))
        if a.public_out is not None:
            a.public_out.parent.mkdir(parents=True, exist_ok=True)
            a.public_out.write_text(json.dumps(public, indent=1))
        print(markdown(public))
    failed = [(n.lstrip("_"), c["name"]) for n, rep in public.items() for c in rep["checks"] if c["pass"] is False]
    print(f"\n{'all checks with a pass rule passed' if ok else f'{len(failed)} check(s) FAILED: ' + '; '.join(f'{n}: {c}' for n, c in failed)}")
    return 0 if ok or a.report_only else 1


if __name__ == "__main__":
    sys.exit(main())

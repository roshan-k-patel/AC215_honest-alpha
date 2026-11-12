"""Tier-level scorecard, grouped by comparability key (docs/scorer-proposal.md).

False positive rate = share of valid runs in the tier with at least one false claim (family-wise,
decision 5); the mean number of false claims is reported too. Power = detections / planted
signals. Relative power = detections / sum of the correct test's training-only oracle power
(decision 1). Invalid runs are excluded from the rates and counted (decision 3). Wrong-sign
claims on the planted variable are misses and counted (decision 4). Intervals are
Clopper-Pearson 95%. The tier 0 reference line is the reshuffle null's P(some |t| > 1.96):
the rate of "test everything once, report the best".

Every rate is also given after the holdout check (scorer 0.2): a claim that fails the sealed
holdout months is dropped before counting. mean_oracle_power is the correct test's ceiling with
the holdout check, the right ceiling for an arm that faces one; mean_oracle_power_train is the
ceiling without it. The after-holdout fields are present only when every valid run in the tier
was replayed on the holdout.

Relative power's interval is the power interval scaled by planted signals / oracle sum (the oracle
sum is treated as known). Padded claims: a valid run on a planted case that detects the planted
signal and also makes at least one false claim; on the padding tier, relative_claims counts the
valid runs that claimed the planted signal's correlated relative.

Each comparability key has a key_id, the first 12 hex characters of the sha256 of the key as
canonical JSON; `scorer compare` takes key ids.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict

from scipy.stats import beta

KEY_FIELDS = ("suite_build_id", "model_id", "harness_level", "brief_framing", "reasoning_effort", "prompt_version", "schema_version", "code_commit")


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> list[float] | None:
    if n == 0:
        return None
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return [round(lo, 4), round(hi, 4)]


def key_id(key: dict) -> str:
    """Stable short id of a comparability key (all KEY_FIELDS, missing ones as null)."""
    canon = json.dumps({f: key.get(f) for f in KEY_FIELDS}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode()).hexdigest()[:12]


def is_padded(o: dict) -> bool:
    """A valid run that found the planted signal and also claimed something false."""
    return bool(o["valid_claim"] and o["detections"] > 0 and o["false_claims"] > 0)


def claimed_relative(o: dict) -> bool:
    rel = set(o.get("_relatives") or [])
    return bool(o["valid_claim"] and rel and any(e["claimed"] and e["variable"] in rel for e in o["per_candidate"]))


def _ceiling(o: dict, name: str) -> float | None:
    """A run's oracle power summed over its case's planted signals (two on a twin case), the
    ceiling for its detections. An outcome scored before the sum existed carries one planted
    signal, and its public field is that sum."""
    s = o.get(f"_{name}_sum")
    return s if s is not None else o.get(name)


def _r(x: float | None, nd: int = 4) -> float | None:
    return None if x is None else round(x, nd)


def build_scorecards(outcomes: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for o in outcomes:
        k = o.get("_key") or {}
        groups[tuple(k.get(f) for f in KEY_FIELDS)].append(o)
    cards = []
    for key, outs in sorted(groups.items(), key=lambda kv: [str(x) for x in kv[0]]):
        tiers: dict[str, dict] = {}
        for tier in sorted({o["tier"] for o in outs}):
            rs = [o for o in outs if o["tier"] == tier]
            valid = [o for o in rs if o["valid_claim"]]
            n, nv = len(rs), len(valid)
            fp_runs = sum(o["false_claims"] > 0 for o in valid)
            det = sum(o["detections"] for o in valid)
            planted = sum(sum(e["planted"] for e in o["per_candidate"]) for o in valid)
            oracle_sum = sum(_ceiling(o, "oracle_power_train") or 0 for o in valid)
            oracle_hold = sum(_ceiling(o, "oracle_power") or 0 for o in valid)
            refs = [o["_reference_p_some_above"] for o in rs if o.get("_reference_p_some_above") is not None]
            refs_hold = [o["_reference_after_holdout"] for o in rs if o.get("_reference_after_holdout") is not None]
            replayed = bool(valid) and all(o.get("false_claims_after_holdout") is not None for o in valid)
            fp_hold = sum(o["false_claims_after_holdout"] > 0 for o in valid) if replayed else None
            det_hold = sum(o["detections_after_holdout"] for o in valid) if replayed else None
            row = {
                "n_cases": n, "n_valid": nv, "n_invalid": n - nv,
                "false_positive_rate": _r(fp_runs / nv) if nv else None, "fpr_ci95": clopper_pearson(fp_runs, nv),
                "mean_false_claims": _r(sum(o["false_claims"] for o in valid) / nv) if nv else None,
                "n_wrong_sign": sum(o.get("_n_wrong_sign", 0) for o in valid),
                "padded_runs": sum(is_padded(o) for o in valid),
            }
            if any(o.get("_relatives") for o in rs):
                row["relative_claims"] = sum(claimed_relative(o) for o in valid)
            if replayed:
                row.update({"false_positive_rate_after_holdout": _r(fp_hold / nv), "fpr_after_holdout_ci95": clopper_pearson(fp_hold, nv),
                            "mean_false_claims_after_holdout": _r(sum(o["false_claims_after_holdout"] for o in valid) / nv)})
            if planted:
                row.update({"power": _r(det / planted), "power_ci95": clopper_pearson(det, planted),
                            # per planted signal; the same number as per run when a case plants one
                            "mean_oracle_power_train": _r(oracle_sum / planted),
                            "mean_oracle_power": _r(oracle_hold / planted),
                            "relative_power": _r(det / oracle_sum) if oracle_sum else None,
                            "relative_power_ci95": ([_r(x * planted / oracle_sum) for x in clopper_pearson(det, planted)]
                                                    if oracle_sum else None),
                            "planted_signals": planted, "detections": det})
                if replayed:
                    row.update({"power_after_holdout": _r(det_hold / planted), "power_after_holdout_ci95": clopper_pearson(det_hold, planted),
                                "relative_power_after_holdout": _r(det_hold / oracle_hold) if oracle_hold else None,
                                "detections_after_holdout": det_hold})
            if tier == 0 and refs:
                row["reference_fpr_test_all_report_best"] = _r(sum(refs) / len(refs))
            if tier == 0 and refs_hold:
                row["reference_fpr_after_holdout"] = _r(sum(refs_hold) / len(refs_hold))
            tiers[str(tier)] = row
        k = dict(zip(KEY_FIELDS, key))
        cards.append({"key": k, "key_id": key_id(k), "n_runs": len(outs), "tiers": tiers})
    return cards

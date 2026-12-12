"""Verify statistical receipts before using them in research decisions.

This checks the contract with our trusted statistical service. It detects routing,
version and transport faults; it cannot authenticate a compromised service's data.
No data rows or statistical computations are needed in the model worker.
"""
import hashlib
import json
import math
from statistics import NormalDist

import jsonschema

from .ti import InterfaceError


def require(ok, reason):
    if not ok:
        raise InterfaceError(f"Unverified statistical receipt: {reason}; a look may already be committed, no automatic replay")


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def integer(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def request_hash(spec, case):
    """Canonical request contract shared with the service, including its defaults."""
    test = {"kind": "decile_long_short", "n_groups": 10, "weighting": "equal", "controls": [], **spec["test"]}
    test["start"] = int(test.get("start") or case["train_months"]["start"])
    test["end"] = int(test.get("end") or case["train_months"]["end"])
    test["controls"] = sorted(test.get("controls") or [])
    controls = sorted(set(test.pop("net_of", None) or []))
    if controls:
        test["net_of"] = controls
    canonical = {"case_id": spec["case_id"], "variables": sorted(spec["variables"]),
                 "direction": spec["direction"], "test": test}
    return "sha256:" + hashlib.sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def check_hurdle(body, settings):
    require(finite(body.get("hurdle")) and body["hurdle"] > 0, "invalid hurdle")
    if settings is not None:
        alpha, two_sided = settings.get("alpha"), settings.get("two_sided")
        require(finite(alpha) and 0 < alpha < 1 and isinstance(two_sided, bool), "invalid service policy")
        tail = alpha / (max(body["looks_so_far"], 1) * (2 if two_sided else 1))
        expected = round(NormalDist().inv_cdf(1 - tail), 4)
        require(math.isclose(body["hurdle"], expected, abs_tol=1e-8), "hurdle disagrees with recorded count and policy")


def check_result(body, spec, case, schema, family, previous_count, previous_index, settings):
    try:
        jsonschema.validate(body, schema)
    except jsonschema.ValidationError:
        require(False, "response does not match the result schema")
    require(body["family_id"] == family, "wrong research family")
    require(body["dataset_fingerprint"] == case["dataset_fingerprint"], "wrong dataset fingerprint")
    require(body["spec_hash"] == request_hash(spec, case), "wrong test specification")
    require(sorted(row["variable"] for row in body["results"]) == sorted(spec["variables"]), "missing, extra or duplicate result")
    require(sorted(body.get("net_of", [])) == sorted(spec["test"].get("net_of", [])), "wrong conditional controls")
    looks, count = body["looks_this_call"], body["looks_so_far"]
    require(integer(looks) and integer(count), "invalid look count")
    require(looks == (len(spec["variables"]) if body["repeat_of"] is None else 0), "new/repeated test accounting disagrees")
    require(count >= max(previous_count + looks, 1), "count moved backward or omitted a look")
    require(integer(body["test_index"]) and body["test_index"] > previous_index, "stale test index")
    check_hurdle(body, settings)
    for row in body["results"]:
        require(all(finite(row[k]) for k in ("t_stat", "signed_t", "mean_ls_return")), "nonfinite statistic")
        for key in ("net_of_r2", "net_of_coverage"):
            require(key not in row or finite(row[key]), "nonfinite conditional diagnostic")
        signed = row["t_stat"] * (1 if spec["direction"] == "positive" else -1)
        require(math.isclose(row["signed_t"], signed, abs_tol=1e-10), "direction disagrees with statistic")
        require(row["passes_hurdle"] == (signed > body["hurdle"]), "pass flag disagrees with statistic and hurdle")


def check_family(body, family, previous_count, settings):
    require(isinstance(body, dict) and body.get("family_id") == family, "wrong final counting family")
    require(integer(body.get("looks_so_far")) and body["looks_so_far"] >= previous_count, "invalid or stale final count")
    require(integer(body.get("holdout_looks_used")), "missing or invalid holdout closure state")
    check_hurdle(body, settings)
    require(body["holdout_looks_used"] == 0, "research family closed before final claim")

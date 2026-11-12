"""The Log page's data: counted tests grouped into counting groups, each with its running count and
bar, so a reader can check a claim's test count and the bar it faced without reading the schema.

A counting group is the set of tests that share one count (the test interface's family):
  * evaluation case: one run on one case, family id "<run_id>|<case_id>";
  * uploaded dataset: everything the team has tested on those returns, across runs and re-uploads,
    family id "<return_panel_id>|<team_id>".
The rows come from the `tests` table in insertion order. Each row is one of: counted (new tests,
added to the count), repeat (served from the stored result, nothing added), rejected (refused
before anything ran, nothing added). The bar after a counted row is the hurdle the interface
returned with it; a repeat carries the bar current at that moment; a rejected row leaves the bar
where it was.

`source` says where the case comes from, so interface self-tests on fixture cases can be shown
apart from real suite cases and uploads: a run folder under data/runs names the case -> "suite";
a prepared upload under data/prepared holds it -> "upload"; otherwise "self-test".
"""

from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from pathlib import Path


def group_id(family_id: str) -> str:
    return "g-" + hashlib.sha256(family_id.encode()).hexdigest()[:8]


def _case_ids_with_runs(runs_dir: Path) -> set[str]:
    out: set[str] = set()
    if not runs_dir.is_dir():
        return out
    for p in runs_dir.iterdir():
        try:
            out.add(json.loads((p / "run.json").read_text()).get("case_id", ""))
        except (OSError, ValueError):
            continue
    return out


def _prepared_case_ids(prepared_dir: Path) -> set[str]:
    if not prepared_dir.is_dir():
        return set()
    return {p.name for p in prepared_dir.glob("*/cases/*") if (p / "case.json").exists()}


def build_groups(rows: list[dict], runs_dir: Path, prepared_dir: Path) -> list[dict]:
    """rows: tests rows (dicts with the TEST_FIELDS) in any order; grouped by family_id, ordered by id."""
    by_family: "OrderedDict[str, list[dict]]" = OrderedDict()
    for r in sorted(rows, key=lambda r: r.get("id") or 0):
        by_family.setdefault(r.get("family_id") or "", []).append(r)
    suite_cases = _case_ids_with_runs(runs_dir)
    upload_cases = _prepared_case_ids(prepared_dir)
    groups = []
    for fam, rs in by_family.items():
        count, bar = 0, None
        tests, run_ids = [], []
        for r in rs:
            spec = r.get("spec") or {}
            result = r.get("result") or {}
            status = r.get("status")
            repeat_of = r.get("repeat_of")
            looks = int(r.get("looks") or 0)
            if status == "rejected":
                kind = "rejected"
            elif repeat_of:
                kind = "repeat"
            else:
                kind = "counted"
                count = int(r.get("family_seq") or (count + looks))
            if kind != "rejected" and result.get("hurdle") is not None:
                bar = float(result["hurdle"])
            results = []
            for x in result.get("results") or []:
                st = x.get("signed_t")
                results.append({"variable": x.get("variable"), "signed_t": None if st is None else round(float(st), 2),
                                "passes": (bar is not None and st is not None and float(st) > bar)})
            if r.get("run_id") and r["run_id"] not in run_ids:
                run_ids.append(r["run_id"])
            tests.append({
                "id": r.get("id"), "run_id": r.get("run_id"), "case_id": r.get("case_id"),
                "variables": list(spec.get("variables") or []), "kind": kind,
                "reason": "; ".join(spec.get("_errors") or []) if kind == "rejected" else None,
                "repeat_of": repeat_of, "looks": looks, "count_after": count, "bar_after": bar,
                "results": results, "created": r.get("created"),
            })
        case_id = next((r.get("case_id") for r in rs if r.get("case_id")), None) or ""
        research = fam.startswith("rp1:")
        if research:
            team = fam.split("|", 1)[1] if "|" in fam else ""
            scope = f"dataset {case_id} for team {team}, across runs"
            source = "upload" if case_id in upload_cases else "self-test"
        else:
            scope = f"run {run_ids[0] if run_ids else '?'} on test case {case_id}"
            source = "suite" if case_id in suite_cases else "self-test"
        groups.append({
            "group_id": group_id(fam), "family_id": fam, "kind": "research" if research else "eval",
            "scope": scope, "source": source, "case_id": case_id, "run_ids": run_ids,
            "n_tests": len(tests), "n_counted": sum(t["kind"] == "counted" for t in tests),
            "n_repeats": sum(t["kind"] == "repeat" for t in tests), "n_rejected": sum(t["kind"] == "rejected" for t in tests),
            "count_now": count, "bar_now": bar,
            "first_at": tests[0]["created"] if tests else None, "last_at": tests[-1]["created"] if tests else None,
            "tests": tests,
        })
    groups.sort(key=lambda g: (str(g["last_at"] or ""), g["tests"][-1]["id"] or 0 if g["tests"] else 0), reverse=True)
    return groups


def summary_line(counts: dict, groups: list[dict]) -> dict:
    """The few numbers the page states in one line; MS3 tables that are empty by design are left out."""
    return {"runs": counts.get("runs"), "tests": counts.get("tests"), "groups": len(groups),
            "transcript_steps": counts.get("events"), "verdicts": counts.get("outcomes"), "datasets": counts.get("datasets")}

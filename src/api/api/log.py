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


def _run_index(runs_dir: Path) -> tuple[set[str], dict[str, str]]:
    """(case ids that have a run folder, {id a run used at the test interface or its own id: its run folder}),
    in one pass over the run folders."""
    cases: set[str] = set()
    folders: dict[str, str] = {}
    if not runs_dir.is_dir():
        return cases, folders
    for p in runs_dir.iterdir():
        try:
            run = json.loads((p / "run.json").read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(run, dict):
            continue
        cases.add(run.get("case_id", ""))
        folders.setdefault(p.name, p.name)
        if run.get("test_interface_run_id"):
            folders[str(run["test_interface_run_id"])] = p.name
    return cases, folders


def _prepared_case_ids(prepared_dir: Path) -> set[str]:
    if not prepared_dir.is_dir():
        return set()
    return {p.name for p in prepared_dir.glob("*/cases/*") if (p / "case.json").exists()}


def build_groups(rows: list[dict], runs_dir: Path, prepared_dir: Path) -> list[dict]:
    """rows: tests rows (dicts with the TEST_FIELDS) in any order; grouped by family_id, ordered by id."""
    by_family: "OrderedDict[str, list[dict]]" = OrderedDict()
    for r in sorted(rows, key=lambda r: r.get("id") or 0):
        by_family.setdefault(r.get("family_id") or "", []).append(r)
    suite_cases, folders = _run_index(runs_dir)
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
            # the run folder a reader can open for each id in the tests table, where one exists
            "run_folders": {rid: folders[rid] for rid in run_ids if rid in folders},
            "n_tests": len(tests), "n_counted": sum(t["kind"] == "counted" for t in tests),
            "n_repeats": sum(t["kind"] == "repeat" for t in tests), "n_rejected": sum(t["kind"] == "rejected" for t in tests),
            "count_now": count, "bar_now": bar,
            "first_at": tests[0]["created"] if tests else None, "last_at": tests[-1]["created"] if tests else None,
            "tests": tests,
        })
    groups.sort(key=lambda g: (str(g["last_at"] or ""), g["tests"][-1]["id"] or 0 if g["tests"] else 0), reverse=True)
    return groups


FIRST_LOOK_BAR = 1.96     # the two-sided 5% bar of a single test: what a first look at any data faces


def dataset_history(dataset: dict, family_id: str, rows: list[dict], runs_dir: Path, prepared_dir: Path,
                    bar_for=None) -> dict:
    """Every counted look at one dataset's returns, run by run.

    `rows` are the tests of the dataset's counting family (the return panel and the team), which
    a re-upload of the same returns shares. A run's entry says how many looks it added, the count
    and the bar before and after it, and what it claimed. `bar_for(count)` gives the bar at a count
    (the interface's rule); it is used only for the bar the NEXT new test would face.
    """
    group = (build_groups(rows, runs_dir, prepared_dir) or [None])[0] if rows else None
    runs: "OrderedDict[str, dict]" = OrderedDict()
    count = 0
    for t in (group or {}).get("tests", []):
        rid = t.get("run_id") or "(no run id)"
        r = runs.get(rid)
        if r is None:
            r = runs[rid] = {"run_id": rid, "first_at": t.get("created"), "last_at": t.get("created"), "case_ids": [],
                             "count_before": count, "looks_added": 0, "n_calls": 0, "n_repeats": 0, "n_rejected": 0,
                             "count_after": count, "bar_after": None}
        r["n_calls"] += 1
        r["last_at"] = t.get("created")
        if t.get("case_id") and t["case_id"] not in r["case_ids"]:
            r["case_ids"].append(t["case_id"])
        if t["kind"] == "counted":
            r["looks_added"] += t["count_after"] - count
            count = t["count_after"]
        elif t["kind"] == "repeat":
            r["n_repeats"] += 1
        else:
            r["n_rejected"] += 1
        r["count_after"] = count
        if t.get("bar_after") is not None:
            r["bar_after"] = t["bar_after"]
    own_case = dataset.get("case_id")
    folders = run_folders_by_interface_id(runs_dir, {c for r in runs.values() for c in r["case_ids"]})
    for r in runs.values():
        r["interface_run_id"] = r["run_id"]                 # the id in the tests table
        r["run_id"] = folders.get(r["run_id"], r["run_id"])  # the run folder a reader can open
        r["on_this_upload"] = own_case in r["case_ids"]
        r["other_uploads"] = [c for c in r["case_ids"] if c != own_case]
        r["claims"] = _claimed_variables(runs_dir / r["run_id"])
    count_now = int((group or {}).get("count_now") or 0)
    bar_now = (group or {}).get("bar_now")
    return {
        "dataset_hash": dataset.get("dataset_hash"), "case_id": own_case, "family_id": family_id,
        "group_id": group_id(family_id),
        "count_now": count_now, "bar_now": bar_now, "bar_first_look": FIRST_LOOK_BAR,
        "bar_next": round(float(bar_for(count_now + 1)), 4) if bar_for else None,
        "n_calls": int((group or {}).get("n_tests") or 0), "n_repeats": int((group or {}).get("n_repeats") or 0),
        "n_rejected": int((group or {}).get("n_rejected") or 0),
        "first_at": (group or {}).get("first_at"), "last_at": (group or {}).get("last_at"),
        "runs": list(runs.values()),
    }


def run_folders_by_interface_id(runs_dir: Path, case_ids: set[str]) -> dict[str, str]:
    """{id a run used at the test interface: its run folder}, for runs on the given cases.

    A pipeline run sends the interface an id of its own for each launch and records it in run.json
    as `test_interface_run_id`. The tests table holds that id, so it is mapped back to the run a
    reader can open. A run whose folder name is the id it sent needs no entry."""
    out: dict[str, str] = {}
    if not runs_dir.is_dir():
        return out
    for p in runs_dir.iterdir():
        try:
            run = json.loads((p / "run.json").read_text())
        except (OSError, ValueError):
            continue
        sent = run.get("test_interface_run_id")
        if sent and sent != p.name and run.get("case_id") in case_ids:
            out[str(sent)] = p.name
    return out


def _claimed_variables(run_dir: Path) -> list[str] | None:
    """The variables a run claimed; None when the run left no readable claim file."""
    try:
        claim = json.loads((run_dir / "claim.json").read_text())
        return [c.get("variable") for c in claim.get("claims") or [] if c.get("variable")]
    except (OSError, ValueError, AttributeError):
        return None


def summary_line(counts: dict, groups: list[dict]) -> dict:
    """The few numbers the page states in one line; MS3 tables that are empty by design are left out."""
    return {"runs": counts.get("runs"), "tests": counts.get("tests"), "groups": len(groups),
            "transcript_steps": counts.get("events"), "verdicts": counts.get("outcomes"), "datasets": counts.get("datasets")}

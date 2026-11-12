"""Read-only views for experiments: paired comparisons and the stage files of a pipeline run.

Comparisons. `scorer compare` appends one line per invocation to the ledger
`<runs>/comparisons.jsonl` (at, baseline_key_id, variant_key_id, suite_build_ids, n_shared_cases)
and, with `--out`, writes the full result as JSON. The convention is one result file per pair:
`<runs>/comparisons/<baseline_key_id>-vs-<variant_key_id>.json`. This module joins the two, one
entry per (baseline, variant) pair. A pair that is only in the ledger has `result: null`; a result
file with no ledger line is listed with `in_ledger: false`.

`variants_tried` is the number of distinct variants the ledger holds for that baseline today, and
`variant_index` is this variant's position among them by first appearance. The result file carries
the Bonferroni-adjusted p as it stood when the comparison ran; `mcnemar_p_bonferroni_current`
applies today's count, so an early comparison does not keep a lighter correction than a late one.

Stages. A pipeline run writes `<runs>/<run_id>/stages/*.json` (prompts, parameters, then one file
per step). `run_stages` returns them by file name, in name order. Nothing here calls a model or
writes a file.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

LEDGER_FILE = "comparisons.jsonl"
RESULTS_DIR = "comparisons"
STAGES_DIR = "stages"
MAX_STAGE_BYTES = 2_000_000
_KEY_ID = re.compile(r"^[0-9a-f]{4,64}$")
_PAIR_FILE = re.compile(r"^([0-9a-f]{4,64})-vs-([0-9a-f]{4,64})\.json$")


def _read_json(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def ledger_entries(runs_dir: Path) -> tuple[list[dict], int]:
    """The readable ledger lines in file order, and the number of lines that could not be read."""
    path = runs_dir / LEDGER_FILE
    entries, unreadable = [], 0
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return entries, unreadable
    for line in lines:
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except ValueError:
            unreadable += 1
            continue
        if not (isinstance(e, dict) and isinstance(e.get("baseline_key_id"), str) and isinstance(e.get("variant_key_id"), str)):
            unreadable += 1
            continue
        entries.append(e)
    return entries, unreadable


def _result_files(runs_dir: Path) -> dict[tuple[str, str], tuple[str, dict]]:
    """(baseline id, variant id) -> (file name, content). The ids come from the content when it
    names them, else from a `<baseline>-vs-<variant>.json` file name."""
    out: dict[tuple[str, str], tuple[str, dict]] = {}
    folder = runs_dir / RESULTS_DIR
    if not folder.is_dir():
        return out
    for p in sorted(folder.glob("*.json")):
        res = _read_json(p)
        if not isinstance(res, dict):
            continue
        b = (res.get("baseline") or {}).get("key_id") if isinstance(res.get("baseline"), dict) else None
        v = (res.get("variant") or {}).get("key_id") if isinstance(res.get("variant"), dict) else None
        if not (isinstance(b, str) and isinstance(v, str)):
            m = _PAIR_FILE.match(p.name)
            if not m:
                continue
            b, v = m.group(1), m.group(2)
        out[(b, v)] = (p.name, res)
    return out


def _with_current_adjustment(result: dict, variants_tried: int) -> dict:
    """A copy of the result whose metrics also carry the McNemar p adjusted for today's variant count."""
    tiers = {}
    for tier, metrics in (result.get("tiers") or {}).items():
        if not isinstance(metrics, dict):
            continue
        tiers[tier] = {}
        for name, r in metrics.items():
            if not isinstance(r, dict):
                continue
            r = dict(r)
            p = r.get("mcnemar_p")
            if isinstance(p, (int, float)) and not isinstance(p, bool):
                r["mcnemar_p_bonferroni_current"] = round(min(1.0, p * max(variants_tried, 1)), 6)
            tiers[tier][name] = r
    return {**result, "tiers": tiers}


def comparisons(runs_dir: Path) -> dict:
    entries, unreadable = ledger_entries(runs_dir)
    files = _result_files(runs_dir)
    variants_by_baseline: dict[str, list[str]] = {}
    pairs: dict[tuple[str, str], dict] = {}
    for e in entries:
        b, v = e["baseline_key_id"], e["variant_key_id"]
        order = variants_by_baseline.setdefault(b, [])
        if v not in order:
            order.append(v)
        row = pairs.setdefault((b, v), {"baseline_key_id": b, "variant_key_id": v, "first_at": e.get("at"), "times_run": 0, "in_ledger": True})
        row["times_run"] += 1
        row["last_at"] = e.get("at")
        row["suite_build_ids"] = e.get("suite_build_ids")
        row["n_shared_cases"] = e.get("n_shared_cases")
    for (b, v), (_name, res) in files.items():
        if (b, v) not in pairs:
            pairs[(b, v)] = {"baseline_key_id": b, "variant_key_id": v, "first_at": None, "last_at": None, "times_run": 0, "in_ledger": False,
                             "suite_build_ids": None, "n_shared_cases": res.get("n_shared_cases")}
    out = []
    for (b, v), row in pairs.items():
        order = variants_by_baseline.get(b, [])
        tried = len(order)
        row["variants_tried"] = tried
        row["variant_index"] = order.index(v) + 1 if v in order else None
        name, res = files.get((b, v), (None, None))
        row["result_file"] = name
        row["result"] = _with_current_adjustment(res, tried) if res is not None else None
        out.append(row)
    out.sort(key=lambda r: (r.get("last_at") or "", r["baseline_key_id"], r["variant_key_id"]), reverse=True)
    return {"comparisons": out, "n_ledger_entries": len(entries), "n_unreadable_ledger_lines": unreadable,
            "ledger": LEDGER_FILE, "results_dir": RESULTS_DIR}


def run_stages(runs_dir: Path, run_id: str) -> dict:
    """{file name: parsed JSON} for every *.json file in the run's stages folder, in name order.
    Empty when the run has no stages folder. A file that is too large or is not valid JSON is kept
    in the listing with an `_error` field, so a damaged stage is visible."""
    folder = runs_dir / run_id / STAGES_DIR
    out: dict[str, object] = {}
    if not folder.is_dir():
        return out
    for p in sorted(folder.iterdir(), key=lambda p: p.name):
        if p.suffix != ".json" or not p.is_file() or p.name.startswith("."):
            continue
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if size > MAX_STAGE_BYTES:
            out[p.name] = {"_error": f"file is {size} bytes, above the {MAX_STAGE_BYTES} byte display limit"}
            continue
        try:
            out[p.name] = json.loads(p.read_text())
        except (OSError, ValueError) as e:
            out[p.name] = {"_error": f"could not be read as JSON: {type(e).__name__}"}
    return out

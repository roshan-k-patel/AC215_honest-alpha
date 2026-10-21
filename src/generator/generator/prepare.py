"""Research mode: prepare a user's dataset in the same layout as an eval case.

Input: an upload folder data/uploads/<hash>/ as stored by the API's POST /datasets
(`--upload`), or the files directly (`--data` ...). An upload folder holds the data CSV,
optionally dictionary.csv and hypotheses.yaml, and upload_manifest.json (dataset_hash,
optional hypotheses[]); see load_upload. The upload-folder contract is to agree with Roshan.

  data CSV         one row per firm-month: firm id, month, predictors, ret_next (the return
                   in the FOLLOWING month, decimal). Column names from specs/prepare_v1.yaml
                   or CLI flags.
  dictionary CSV   optional: variable, definition[, role]; role = candidate (default) or
                   control. Variables not in the data are an error.
  hypotheses file  optional YAML/JSON list of {variable, direction, rationale}: the
                   researcher's own ideas. They go in the brief and case.json as claims to
                   test, not as facts.

Output (out_dir), same as an eval case minus the answer key:
  cases/<id>/      brief.md, case.json, train.parquet     (the system under test)
  holdout/<id>/    holdout.parquet                        (holdout evaluator only)
  prepare_manifest.json, validation_report.md

The dataset id is "u-" + the first 10 hex characters of the dataset fingerprint, so the same
data always gets the same id. Predictors are labelled V1..Vk in input order (so
claim.schema.json and the test interface work unchanged); unlike eval cases, the researcher's
own names are kept next to the labels. Nothing here is random: no seed is needed.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from string import Template

import numpy as np
import pandas as pd
import yaml

from .brief import fmt_month
from .config import PrepareSpec
from .fingerprint import dataset_fingerprint, return_panel_id
from .io import sha256_file, write_json, write_parquet, write_text
from .split import month_masks, split_months

log = logging.getLogger(__name__)

KEY = ["permno", "month"]


class DatasetError(ValueError):
    """The upload cannot be prepared; the message lists every problem found."""


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    info: list[str] = field(default_factory=list)
    firm_map: dict[int, str] | None = None  # set when firm ids were not integers


def parse_month(col: pd.Series) -> pd.Series:
    """YYYYMM integers, 'YYYY-MM' / 'YYYYMM' strings, or dates -> YYYYMM int (NaN if unparseable)."""
    s = col.astype(str).str.strip()
    out = pd.Series(np.nan, index=col.index)
    m = s.str.fullmatch(r"\d{6}(\.0)?")
    out[m] = s[m].str[:6].astype(int)
    m2 = ~m & s.str.fullmatch(r"\d{4}-\d{1,2}")
    out[m2] = s[m2].str[:4].astype(int) * 100 + s[m2].str[5:].astype(int)
    rest = ~(m | m2)
    if rest.any():
        d = pd.to_datetime(s[rest], errors="coerce")
        out[rest] = d.dt.year * 100 + d.dt.month
    ok = out.notna() & out.between(100001, 999912) & (out % 100).between(1, 12)
    return out.where(ok)


def _next_month(m: int) -> int:
    return m + 89 if m % 100 == 12 else m + 1


def _load_dictionary(path: Path | None, rep: Report) -> pd.DataFrame:
    if path is None:
        return pd.DataFrame(columns=["variable", "definition", "role"])
    d = pd.read_csv(path, dtype=str).fillna("")
    d.columns = [c.strip().lower() for c in d.columns]
    if not {"variable", "definition"} <= set(d.columns):
        rep.errors.append(f"data dictionary {path.name}: needs columns 'variable' and 'definition'")
        return pd.DataFrame(columns=["variable", "definition", "role"])
    if "role" not in d:
        d["role"] = "candidate"
    d["role"] = d["role"].str.strip().str.lower().replace("", "candidate")
    bad = d.loc[~d["role"].isin(["candidate", "control"]), "variable"].tolist()
    if bad:
        rep.errors.append(f"data dictionary: role must be candidate or control (bad: {bad})")
    if d["variable"].duplicated().any():
        rep.errors.append(f"data dictionary: duplicate variables {d.loc[d['variable'].duplicated(), 'variable'].tolist()}")
    return d[["variable", "definition", "role"]]


UPLOAD_MANIFEST = "upload_manifest.json"
UPLOAD_EXTRAS = {"dictionary.csv", "hypotheses.yaml", "hypotheses.json", UPLOAD_MANIFEST}


def load_upload(upload_dir: Path) -> dict:
    """Locate the files of an API upload folder (data/uploads/<hash>/).

    Data file: the manifest's "file" field if present, else the one CSV that is not
    dictionary.csv. If the manifest has dataset_hash, it must equal the data file's sha256
    (the folder is named by it), so a prepared dataset can always be traced to its upload."""
    upload_dir = Path(upload_dir)
    mpath = upload_dir / UPLOAD_MANIFEST
    manifest = json.loads(mpath.read_text()) if mpath.exists() else {}
    if manifest.get("file"):
        data = upload_dir / manifest["file"]
    else:
        csvs = sorted(p for p in upload_dir.glob("*.csv") if p.name not in UPLOAD_EXTRAS)
        if len(csvs) != 1:
            raise DatasetError(f"{upload_dir}: expected one data CSV, found {[p.name for p in csvs]}")
        data = csvs[0]
    digest = sha256_file(data)
    if manifest.get("dataset_hash") and manifest["dataset_hash"].removeprefix("sha256:") != digest:
        raise DatasetError(f"{upload_dir}: {data.name} does not match the manifest's dataset_hash")
    hyp = next((upload_dir / n for n in ("hypotheses.yaml", "hypotheses.json") if (upload_dir / n).exists()), None)
    return {
        "data": data,
        "dictionary": upload_dir / "dictionary.csv" if (upload_dir / "dictionary.csv").exists() else None,
        "hypotheses": manifest.get("hypotheses") or hyp,  # manifest list, or a file
        "upload": {"dir": upload_dir.name, "dataset_hash": digest, "manifest": bool(manifest)},
    }


def _load_hypotheses(source: Path | list | None, rep: Report) -> list[dict]:
    if source is None:
        return []
    raw = source if isinstance(source, list) else yaml.safe_load(source.read_text())  # YAML ⊇ JSON
    items = raw.get("hypotheses", raw) if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        rep.errors.append("hypotheses file: expected a list of {variable, direction, rationale}")
        return []
    out = []
    for i, h in enumerate(items, 1):
        if not isinstance(h, dict) or not {"variable", "direction"} <= set(h):
            rep.errors.append(f"hypothesis {i}: needs 'variable' and 'direction'")
            continue
        direction = str(h["direction"]).strip().lower()
        if direction not in ("positive", "negative"):
            rep.errors.append(f"hypothesis {i}: direction must be positive or negative, got {h['direction']!r}")
        out.append({"variable": str(h["variable"]).strip(), "direction": direction,
                    "rationale": str(h.get("rationale", "")).strip()})
    return out


def validate(raw: pd.DataFrame, spec: PrepareSpec, cols: dict[str, str], dictionary: pd.DataFrame,
             hypotheses: list[dict]) -> tuple[pd.DataFrame, list[str], list[str], Report]:
    """Check the upload and return (panel with permno/month/ret_next + predictors,
    candidate names, control names, report). Collects every problem before failing."""
    rep, v = Report(), spec.validation
    missing = [c for c in cols.values() if c not in raw.columns]
    if missing:
        rep.errors.append(f"missing required columns {missing} (have {list(raw.columns)[:20]})")
        return raw, [], [], rep

    predictors = [c for c in raw.columns if c not in cols.values()]
    non_numeric = [c for c in predictors if not pd.api.types.is_numeric_dtype(raw[c])]
    if non_numeric:
        rep.errors.append(f"predictors must be numeric; non-numeric columns: {non_numeric}")
    bad_names = [c for c in predictors if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", str(c))]
    if bad_names:
        rep.errors.append(f"column names must be identifiers (letters, digits, _ or .): {bad_names}")

    df = pd.DataFrame({"permno": raw[cols["firm_id"]], "month": parse_month(raw[cols["month"]]),
                       "ret_next": pd.to_numeric(raw[cols["ret_next"]], errors="coerce")})
    firm = df["permno"]
    if firm.isna().any():
        rep.errors.append(f"firm id column '{cols['firm_id']}' has {int(firm.isna().sum())} missing values")
    elif not pd.api.types.is_integer_dtype(firm):
        # string ids (tickers etc.) -> integers in sorted order; the map is written alongside
        codes, uniques = pd.factorize(firm.astype(str), sort=True)
        df["permno"] = codes + 1
        rep.firm_map = dict(zip(range(1, len(uniques) + 1), uniques))
        rep.info.append(f"firm ids are not integers: mapped {len(uniques)} ids to 1..{len(uniques)} (firm_map.csv)")
    n_bad_month = int(df["month"].isna().sum())
    if n_bad_month:
        rep.errors.append(f"{n_bad_month} rows have an unparseable month in '{cols['month']}' "
                          "(use YYYYMM, YYYY-MM or a date)")
    df["month"] = df["month"].fillna(0).astype(np.int64)
    for c in predictors:
        if c not in non_numeric:
            df[c] = raw[c].astype("float64")

    if df.duplicated(KEY).any():
        rep.errors.append(f"{int(df.duplicated(KEY).sum())} duplicate (firm, month) rows")
    ret = df["ret_next"]
    rep.info.append(f"{len(df):,} rows, {df['permno'].nunique():,} firms, {df['month'].nunique()} months, "
                    f"{len(predictors)} predictors")
    if ret.isna().any():
        rep.warnings.append(f"{int(ret.isna().sum())} rows with missing ret_next are dropped")
    if (ret.abs() > v.max_abs_return).any():
        rep.errors.append(f"ret_next has {int((ret.abs() > v.max_abs_return).sum())} values with |ret| > "
                          f"{v.max_abs_return:g}; returns must be decimals (0.05 = 5%), not percent")
    num = [c for c in predictors if c not in non_numeric]
    infinite = [c for c in num + ["ret_next"] if np.isinf(df[c].to_numpy(dtype=float)).any()]
    if infinite:
        rep.errors.append(f"infinite values in {infinite}")

    df = df[ret.notna()]
    months = sorted(df["month"].unique())
    if len(months) < v.min_months:
        rep.errors.append(f"{len(months)} months with returns; need at least {v.min_months}")
    gaps = [m for a, m in zip(months, months[1:]) if m != _next_month(a)]
    if gaps:
        # the embargo assumes consecutive months (ret_next of the last training month is the
        # first holdout month's return), so gaps are not allowed
        rep.errors.append(f"months are not consecutive; gaps before {gaps[:5]}")
    firms = df.groupby("month").size()
    thin = firms[firms < v.min_firms_per_month]
    if len(thin):
        rep.errors.append(f"{len(thin)} months have fewer than {v.min_firms_per_month} firms "
                          f"(e.g. {thin.index[0]}: {thin.iloc[0]}); decile sorts need more")

    dict_vars = set(dictionary["variable"])
    unknown = sorted(dict_vars - set(num))
    if unknown:
        rep.errors.append(f"data dictionary names variables not in the data: {unknown}")
    controls = [c for c in num if c in set(dictionary.loc[dictionary["role"] == "control", "variable"])]
    candidates = [c for c in num if c not in controls]
    if not candidates:
        rep.errors.append("no candidate predictors")
    if len(candidates) > v.max_candidates:
        rep.errors.append(f"{len(candidates)} candidates; at most {v.max_candidates}")
    undefined = [c for c in candidates + controls if c not in dict_vars]
    if undefined:
        rep.warnings.append(f"no definition for {undefined}: the brief will say so")
    for c in candidates + controls:
        cov = float(df[c].notna().mean()) if len(df) else 0.0
        if cov == 0:
            rep.errors.append(f"predictor {c} is entirely missing")
        elif cov < v.warn_coverage_below:
            rep.warnings.append(f"predictor {c}: only {cov:.0%} non-missing")
    for h in hypotheses:
        if h["variable"] not in candidates:
            rep.errors.append(f"hypothesis about {h['variable']!r}: not a candidate variable")

    df = df[KEY + ["ret_next"] + candidates + controls]
    df = df.sort_values(KEY, kind="mergesort").reset_index(drop=True)
    return df, candidates, controls, rep


def prepare(data_csv: Path, out_dir: Path, spec: PrepareSpec, template: str, claim_schema: dict,
            dictionary_csv: Path | None = None, hypotheses_file: Path | list | None = None,
            columns: dict[str, str] | None = None, upload: dict | None = None) -> dict:
    out_dir = Path(out_dir)
    if (out_dir / "prepare_manifest.json").exists():
        raise FileExistsError(f"{out_dir} already holds a prepared dataset")
    cols = spec.columns.model_dump() | {k: v for k, v in (columns or {}).items() if v}
    rep = Report()
    raw = pd.read_csv(data_csv)
    dictionary = _load_dictionary(dictionary_csv, rep)
    hypotheses = _load_hypotheses(hypotheses_file, rep)
    df, candidates, controls, r = validate(raw, spec, cols, dictionary, hypotheses)
    rep.errors += r.errors
    rep.warnings += r.warnings
    rep.info += r.info
    rep.firm_map = r.firm_map
    for w in rep.warnings:
        log.warning("%s", w)
    if rep.errors:
        for e in rep.errors:
            log.error("%s", e)
        raise DatasetError(f"{data_csv.name}: {len(rep.errors)} problem(s):\n- " + "\n- ".join(rep.errors))

    # same split + embargo as the eval (split.py)
    split = split_months(df["month"], spec.split.holdout_frac, spec.split.embargo_months)
    train, holdout = month_masks(df["month"].to_numpy(), split)

    labels = {f"V{i}": c for i, c in enumerate(candidates, 1)}
    data = df.rename(columns={c: v for v, c in labels.items()})
    data = data[KEY + list(labels) + controls + ["ret_next"]]  # same column order as eval cases
    for c in list(labels) + controls:
        data[c] = data[c].astype("float32")  # as in the eval base panel
    fingerprint = dataset_fingerprint(data[train | holdout])
    panel_id = return_panel_id(data[train | holdout])  # keys the test-count family (test-interface design)
    did = "u-" + fingerprint.split(":")[1][:10]

    defs = dict(zip(dictionary["variable"], dictionary["definition"]))
    describe = lambda c: defs.get(c) or "(no definition supplied)"  # noqa: E731
    label_of = {c: v for v, c in labels.items()}
    hyps = [{"variable": label_of[h["variable"]], "name": h["variable"], "direction": h["direction"],
             "rationale": h["rationale"]} for h in hypotheses]
    brief = _render(template, split.train, labels, describe, controls, hyps)

    case_dir = out_dir / "cases" / did
    write_parquet(data[train].reset_index(drop=True), case_dir / "train.parquet")
    write_text(brief, case_dir / "brief.md")
    write_json({
        "case_id": did,
        "dataset_kind": "user",
        "prepare_version": spec.prepare_version,
        "dataset_fingerprint": fingerprint,
        "return_panel_id": panel_id,
        "train_months": {"start": split.train[0], "end": split.train[-1], "n": len(split.train)},
        "columns": list(data.columns),
        "candidates": [{"variable": v, "name": c, "definition": describe(c)} for v, c in labels.items()],
        "controls": [{"variable": c, "definition": describe(c)} for c in controls],
        "hypotheses": hyps,
        "claim_schema": claim_schema,
    }, case_dir / "case.json")
    write_parquet(data[holdout].reset_index(drop=True), out_dir / "holdout" / did / "holdout.parquet")
    if rep.firm_map:
        (out_dir / "firm_map.csv").write_text(
            pd.DataFrame(list(rep.firm_map.items()), columns=["permno", "firm_id"]).to_csv(index=False))

    manifest = {
        "dataset_id": did,
        "dataset_fingerprint": fingerprint,
        "return_panel_id": panel_id,
        "prepare_version": spec.prepare_version,
        "prepare_spec_hash": spec.spec_hash(),
        "template_hash": hashlib.sha256(template.encode()).hexdigest(),
        "inputs": {name: {"file": p.name, "sha256": sha256_file(p)}
                   for name, p in (("data", data_csv), ("dictionary", dictionary_csv),
                                   ("hypotheses", hypotheses_file)) if isinstance(p, Path)},
        "upload": upload,
        "column_map": cols,
        "split": {"train": [split.train[0], split.train[-1], len(split.train)], "embargo": list(split.embargo),
                  "holdout": [split.holdout[0], split.holdout[-1], len(split.holdout)]},
        "hurdles": spec.split.model_dump(),
        "rows": {"train": int(train.sum()), "holdout": int(holdout.sum())},
        "candidates": labels,
        "controls": controls,
        "n_hypotheses": len(hyps),
        "warnings": rep.warnings,
    }
    write_json(manifest, out_dir / "prepare_manifest.json")
    write_text(_report_md(manifest, rep), out_dir / "validation_report.md")
    log.info("prepared %s -> %s: %s, %d train rows (%d-%d), embargo %s, %d holdout rows (%d-%d)",
             data_csv.name, out_dir, did, manifest["rows"]["train"], split.train[0], split.train[-1],
             list(split.embargo), manifest["rows"]["holdout"], split.holdout[0], split.holdout[-1])
    return manifest


def _render(template: str, train_months, labels, describe, controls, hyps) -> str:
    if hyps:
        lines = ["", "## The researcher's hypotheses", "",
                 "The researcher suggests the hypotheses below. Treat them as ideas to test with the same discipline "
                 "as any other, not as established facts; they may be wrong.", ""]
        lines += [f"- **{h['variable']}** (`{h['name']}`) predicts returns with a **{h['direction']}** sign"
                  + (f": {h['rationale']}" if h["rationale"] else ".") for h in hyps]
        hyp_text = "\n".join(lines) + "\n"
    else:
        hyp_text = ""
    ctrl_names = ", ".join(f"`{c}`" for c in controls)
    return Template(template).substitute(
        start=fmt_month(train_months[0]), end=fmt_month(train_months[-1]), n_months=len(train_months),
        n_candidates=len(labels),
        candidate_names=", ".join(f"`{v}`" for v in labels),
        candidate_list="\n".join(f"- **{v}** (`{c}`): {describe(c)}" for v, c in labels.items()),
        control_sentence=(f"the control variable{'s' if len(controls) > 1 else ''} {ctrl_names},"
                          if controls else ""),
        control_section=("\n## Control variables\n\nYou may use these to check that a result is not explained by "
                         "a known effect.\n\n" + "\n".join(f"- **{c}**: {describe(c)}" for c in controls) + "\n")
        if controls else "",
        hypotheses=hyp_text,
    )


def _report_md(m: dict, rep: Report) -> str:
    lines = [f"# Validation report: {m['dataset_id']}", "",
             f"- data: `{m['inputs']['data']['file']}` (sha256 `{m['inputs']['data']['sha256'][:16]}`)",
             f"- dataset fingerprint: `{m['dataset_fingerprint']}`",
             f"- return panel id: `{m['return_panel_id']}` (keys the test-count family)",
             f"- split: train {m['split']['train'][0]}-{m['split']['train'][1]} ({m['split']['train'][2]} months, "
             f"{m['rows']['train']:,} rows), embargo {m['split']['embargo']}, holdout {m['split']['holdout'][0]}-"
             f"{m['split']['holdout'][1]} ({m['split']['holdout'][2]} months, {m['rows']['holdout']:,} rows)",
             f"- candidates: {', '.join(f'{v} = {c}' for v, c in m['candidates'].items())}",
             f"- controls: {', '.join(m['controls']) or 'none'}",
             f"- researcher hypotheses: {m['n_hypotheses']}", "", "## Checks", ""]
    lines += [f"- {i}" for i in rep.info]
    lines += [f"- WARNING: {w}" for w in rep.warnings] or ["- no warnings"]
    lines += ["", "Result: **PASS** (no errors)", ""]
    return "\n".join(lines)

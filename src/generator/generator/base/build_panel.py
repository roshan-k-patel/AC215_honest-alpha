"""Build data/base/ from the raw Chen–Zimmermann release (+ CRSP when available).

1. Read signed_predictors_dl_wide.csv from the zip in streaming batches, keeping only
   window months (the full file is several GB).
2. Un-sign: the file holds sign * original, with sign = +-1 from SignalDoc, so
   original = signed * sign. The brief's definitions describe the original variables.
   Steps 1-3 stay in Arrow (no pandas copy of the multi-GB panel).
3. Attach ret_next: simulated (returns_sim.py), or CRSP (returns_crsp.py).
4. Write the base-panel contract (see base/__init__.py).

Predictors are stored as float32: they come from a CSV with limited precision and are
only ever ranked; float32 halves the size of the base panel and of every case file.
"""

from __future__ import annotations

import io
import json
import logging
import zipfile
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv

from .. import seeds
from ..config import SuiteSpec
from ..io import sha256_file, write_json, write_parquet
from ..names import scrub_definition
from .returns_crsp import crsp_columns
from .returns_sim import simulate_returns

log = logging.getLogger(__name__)

ZIP_NAME = "signed_predictors_dl_wide.zip"
CZ_MONTH = "yyyymm"  # the release's month column; renamed to our `month` on read


def _definitions(raw: pd.DataFrame) -> pd.Series:
    """Brief text for each signal: "<short name>: <detailed definition>".

    LongDescription alone is 1-9 words ("Size", "Asset growth"), too thin for a hypothesis
    agent; Detailed Definition says how the variable is built. Paper citations such as
    "(Stattman 1980)" are removed so every variable is described the same way.
    """
    names = raw["Acronym"].astype(str).str.strip()
    short = raw["LongDescription"].astype(str).str.replace(r"\s*\([^()]*\d{4}[^()]*\)", "", regex=True).str.strip()
    if "Detailed Definition" not in raw:
        return short
    short_names = dict(zip(names, short))
    detail = raw["Detailed Definition"].fillna("").astype(str).str.split().str.join(" ")
    detail = pd.Series([scrub_definition(d, n, short_names) for d, n in zip(detail, names)], index=raw.index)
    return short.where(detail == "", short + ": " + detail)


def normalize_signal_doc(raw: pd.DataFrame) -> pd.DataFrame:
    """CZ SignalDoc.csv -> our signal_doc schema (signal, sign, form, definition, category)."""
    doc = pd.DataFrame({
        "signal": raw["Acronym"].astype(str).str.strip(),
        "sign": pd.to_numeric(raw["Sign"], errors="coerce"),
        "form": raw["Cat.Form"].astype(str).str.strip().str.lower() if "Cat.Form" in raw else "unknown",
        "definition": _definitions(raw),
        "category": raw["Cat.Data"].astype(str).str.strip() if "Cat.Data" in raw else "unknown",
    })
    doc = doc[doc["sign"].isin([1, -1])].astype({"sign": int})  # placebos/drops have no sign
    return doc.drop_duplicates("signal").reset_index(drop=True)


def read_cz_wide(zip_path: Path, start: int, end: int, signs: dict[str, int]) -> pa.Table:
    """Window rows of the signed wide file, un-signed, sorted by (month, permno).

    Columns without a documented sign are dropped; signals are in name order. Everything
    stays in Arrow, column by column, so peak memory is about two copies of the panel
    (~5 GB) rather than the four a pandas round trip needs (the Docker VM has ~8 GB)."""
    with zipfile.ZipFile(zip_path) as z:
        (name,) = [n for n in z.namelist() if n.endswith(".csv")]
        with z.open(name) as f:
            header = [c.strip().strip('"') for c in io.TextIOWrapper(f).readline().strip().split(",")]
        types = {c: pa.float32() for c in header} | {"permno": pa.int32(), CZ_MONTH: pa.int32()}
        with z.open(name) as f:
            reader = pacsv.open_csv(
                f,
                read_options=pacsv.ReadOptions(block_size=1 << 26),
                convert_options=pacsv.ConvertOptions(column_types=types, null_values=["", "NA", "NaN", "."]),
            )
            batches = []
            for b in reader:
                keep = pc.and_(pc.greater_equal(b[CZ_MONTH], start), pc.less_equal(b[CZ_MONTH], end))
                batches.append(b.filter(keep))
            table = pa.Table.from_batches(batches, schema=reader.schema)
            del batches
    table = table.rename_columns(["month" if c == CZ_MONTH else c for c in table.column_names])
    log.info("read %s: %d rows in window %d-%d, %d columns", name, table.num_rows, start, end, table.num_columns)
    undocumented = sorted(set(table.column_names) - {"permno", "month"} - set(signs))
    if undocumented:
        log.info("dropping %d columns without a documented +-1 sign (placebos, drops)", len(undocumented))
    keep = ["permno", "month"] + sorted(set(table.column_names) & set(signs))
    table = table.select(keep)
    for i, c in enumerate(keep[2:], start=2):  # un-sign: original = signed * sign
        if signs[c] == -1:
            table = table.set_column(i, c, pc.negate(table[c]))
    return table.sort_by([("month", "ascending"), ("permno", "ascending")])


def build_base(spec: SuiteSpec, raw_dir: str | Path, out_dir: str | Path, suite_seed: str | None,
               crsp_msf: str | Path | None = None) -> None:
    raw_dir, out = Path(raw_dir), Path(out_dir)
    doc = normalize_signal_doc(pd.read_csv(raw_dir / "SignalDoc.csv"))
    panel = read_cz_wide(raw_dir / ZIP_NAME, spec.window.start, spec.window.end, dict(zip(doc["signal"], doc["sign"])))
    doc = doc[doc["signal"].isin(panel.column_names)].sort_values("signal").reset_index(drop=True)

    meta: dict = {"returns_source": spec.returns_source, "window": [spec.window.start, spec.window.end]}
    if spec.returns_source == "simulated":
        if suite_seed is None:
            raise ValueError("simulated returns need the suite seed")
        ret = simulate_returns(panel["month"].to_numpy(), spec.simulation, seeds.rng(suite_seed, "base", "simulate"))
        panel = panel.add_column(2, "ret_next", pa.array(ret))
        meta["simulation"] = spec.simulation.model_dump()
        meta["seed_hash"] = seeds.seed_hash(suite_seed)
    else:
        if crsp_msf is None:
            raise ValueError("returns_source: crsp needs --crsp-msf")
        crsp = crsp_columns(pd.read_parquet(crsp_msf))
        if crsp.duplicated(["permno", "month"]).any():
            raise ValueError("CRSP extract has duplicate (permno, month) rows")
        crsp = pa.Table.from_pandas(crsp.astype({"permno": "int32", "month": "int32"}), preserve_index=False)
        panel = panel.join(crsp, keys=["permno", "month"], join_type="left outer")  # row order not kept
        cols = ["permno", "month", "ret_next", "prc", "me", "exchcd"]
        panel = panel.select(cols + [c for c in panel.column_names if c not in cols])
        panel = panel.sort_by([("month", "ascending"), ("permno", "ascending")])
        meta["crsp_msf_sha256"] = sha256_file(Path(crsp_msf))
        log.info("CRSP merge: ret_next present for %.1f%% of rows",
                 100 * (1 - panel["ret_next"].null_count / panel.num_rows))

    cz_meta = raw_dir / "cz_meta.json"
    meta["cz"] = json.loads(cz_meta.read_text()) if cz_meta.exists() else None
    meta["raw_hashes"] = {n: sha256_file(raw_dir / n) for n in ("SignalDoc.csv", ZIP_NAME)}
    meta["rows"], meta["signals"] = int(panel.num_rows), int(len(doc))

    write_parquet(panel, out / "panel.parquet")
    (out / "signal_doc.csv").write_text(doc.to_csv(index=False))
    write_json(meta, out / "base_meta.json")
    log.info("base panel: %d rows, %d signals, returns %s -> %s", panel.num_rows, len(doc), spec.returns_source, out)

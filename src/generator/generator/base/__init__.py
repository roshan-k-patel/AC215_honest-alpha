"""The base panel: the one input the suite build reads (data/base/).

Contract (written by `build-base` or `demo-base`, read by `build`):
  panel.parquet    permno, month (YYYYMM int), ret_next, [prc, me, exchcd], <signal columns...>
                   ret_next = return in the month after `month`; prc = price, me = market equity
                   (raw, for the universe filter only; optional).
  signal_doc.csv   signal, sign (+1/-1, published Chen–Zimmermann sign), form
                   (continuous|discrete), definition (plain language, goes in the brief),
                   category (Chen–Zimmermann Cat.Data: Accounting, Price, Trading, ...;
                   for reporting only, never shown to agents).
  base_meta.json   returns_source (simulated|crsp|synthetic), provenance.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from ..io import sha256_file

KEY_COLS = ["permno", "month"]
RAW_COLS = ["ret_next", "prc", "me", "exchcd"]  # never candidates
DOC_COLS = ["signal", "sign", "form", "definition", "category"]


@dataclass
class Base:
    """Not frozen on purpose: the suite build sets panel to None once the universe is
    filtered, so the full panel (~2.4 GB) is not held alongside the filtered copy."""
    panel: pd.DataFrame | None
    signal_doc: pd.DataFrame  # indexed by signal
    meta: dict
    hashes: dict[str, str]


def load_base(base_dir: str | Path, row_filter=None) -> Base:
    """row_filter: optional Arrow expression applied while reading (universe.arrow_prefilter)."""
    base_dir = Path(base_dir)
    files = {name: base_dir / name for name in ("panel.parquet", "signal_doc.csv", "base_meta.json")}
    # Filtering in Arrow and converting with self_destruct keeps peak memory near one copy of
    # the rows actually used (full panel 2.4 GB; pd.read_parquet peaked at 5.3 GB, measured).
    panel = pq.read_table(files["panel.parquet"], filters=row_filter).to_pandas(self_destruct=True)
    doc = pd.read_csv(files["signal_doc.csv"])
    if list(doc.columns) != DOC_COLS:
        raise ValueError(f"signal_doc.csv columns must be {DOC_COLS}, got {list(doc.columns)}")
    if not doc["sign"].isin([1, -1]).all():
        raise ValueError("signal_doc.csv: sign must be +1 or -1")
    missing = set(KEY_COLS + ["ret_next"]) - set(panel.columns)
    if missing:
        raise ValueError(f"panel.parquet missing {sorted(missing)}")
    meta = json.loads(files["base_meta.json"].read_text())
    return Base(
        panel=panel,
        signal_doc=doc.set_index("signal"),
        meta=meta,
        hashes={name: sha256_file(p) for name, p in files.items()},
    )

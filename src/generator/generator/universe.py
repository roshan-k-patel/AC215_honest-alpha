"""Step 1: universe filter.

Keep firm-months inside the window with non-missing ret_next and a finite value of every
`require_finite` signal (v1: BM, i.e. Compustat-covered firms with positive book equity,
the standard anomaly-literature sample); then, if configured, drop
microcaps (price < min_price, or market equity below the min_size_pctile percentile of the
month's breakpoints). Shuffled microcap returns are extreme and would dominate
equal-weighted decile sorts.

A filter set to null in the spec is skipped. A filter that is configured but whose input
column is absent from the base panel is an error, not a silent skip (plan D7): set it to
null explicitly if the data lacks price/size.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd
import pyarrow.compute as pc

from .config import Universe, Window

log = logging.getLogger(__name__)


def arrow_prefilter(window: Window, uni: Universe) -> pc.Expression:
    """The window / ret_next / require_finite part of the filter as an Arrow expression, so
    load_base can drop those rows while reading the Parquet file instead of holding the full
    panel in pandas (peak memory; the Docker VM has ~8 GB). apply_universe still applies the
    same conditions afterwards, so it remains the single definition of the universe."""
    expr = (pc.field("month") >= window.start) & (pc.field("month") <= window.end) & pc.field("ret_next").is_valid()
    for col in uni.require_finite:
        expr &= pc.is_finite(pc.field(col))  # null -> null, which the filter drops
    return expr


def apply_universe(panel: pd.DataFrame, window: Window, uni: Universe) -> pd.DataFrame:
    n0 = len(panel)
    # one boolean mask, one copy: the base panel is several GB
    month = panel["month"].to_numpy()
    keep = (month >= window.start) & (month <= window.end) & panel["ret_next"].notna().to_numpy()
    n_window = int(keep.sum())
    for col in uni.require_finite:
        _require(panel, col, "universe.require_finite")
        keep &= np.isfinite(panel[col].to_numpy())
    n_required = int(keep.sum())
    df = panel[keep]

    if uni.min_price is not None:
        _require(df, "prc", "universe.min_price")
        df = df[df["prc"].abs() >= uni.min_price]  # CRSP reports bid/ask midpoints as negative prices

    if uni.min_size_pctile is not None:
        _require(df, "me", "universe.min_size_pctile")
        if uni.size_breakpoints == "nyse":
            _require(df, "exchcd", "universe.size_breakpoints: nyse")
            ref = df[df["exchcd"] == 1]
        else:
            ref = df
        # breakpoints are computed on the sample that survives require_finite and min_price
        cut = ref.groupby("month")["me"].quantile(uni.min_size_pctile)
        df = df[df["me"].to_numpy() >= df["month"].map(cut).to_numpy()]

    df = df.sort_values(["month", "permno"], kind="mergesort").reset_index(drop=True)
    if df.duplicated(["permno", "month"]).any():
        raise ValueError("base panel has duplicate (permno, month) rows")
    log.info("universe: %d rows -> %d in window with ret_next -> %d with finite %s -> %d after price/size filters "
             "(%d months, median %d firms/month)", n0, n_window, n_required, uni.require_finite, len(df), df["month"].nunique(), int(np.median(df.groupby("month").size())))
    return df


def _require(df: pd.DataFrame, col: str, setting: str) -> None:
    if col not in df.columns:
        raise ValueError(f"{setting} is set but the base panel has no '{col}' column; set it to null in the spec")

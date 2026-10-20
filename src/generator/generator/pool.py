"""Step 2: candidate pool (computed once per suite) and the rank-correlation matrix.

A signal enters the pool if it is documented, not excluded (controls are always
excluded), and over the universe:
  - continuous: median number of distinct values per month >= min_distinct_per_month
  - coverage: share of non-missing firm-months >= min_coverage
  - available from the start: coverage in the first 12 months >= min_start_coverage
  - not a near-copy of a control: |rho| < max_abs_rho_with_controls with each control

rho is a rank correlation that removes time trends: each variable is converted to its
within-month percentile u = (rank - 0.5)/n (centred at 0.5 every month), and rho is the
correlation of u - 0.5 pooled over all firm-months where both variables are present.
This is Spearman's rho with months as strata; one matrix product instead of hundreds of
per-month correlations. (Plan §2.14 said time-average of monthly Spearman; this is the
firm-count-weighted version of the same quantity.)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import Controls, Pool
from .stats import cross_sectional_u

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class PoolResult:
    pool: list[str]           # candidate signals, sorted
    table: pd.DataFrame       # one row per documented signal: stats + reason excluded
    rho: pd.DataFrame         # rank correlations among pool + controls


def rank_corr(df: pd.DataFrame, cols: list[str], chunk: int = 200_000) -> pd.DataFrame:
    month = df["month"].to_numpy()
    x = np.empty((len(df), len(cols)), dtype=np.float32)
    for j, c in enumerate(cols):
        x[:, j] = cross_sectional_u(month, df[c].to_numpy()) - 0.5
    present = ~np.isnan(x)
    x[~present] = 0.0
    k = len(cols)
    num, ss = np.zeros((k, k)), np.zeros((k, k))
    for i in range(0, len(df), chunk):  # accumulate in float64, chunked to bound memory
        xc = x[i : i + chunk].astype(np.float64)
        mc = present[i : i + chunk].astype(np.float64)
        num += xc.T @ xc
        ss += (xc * xc).T @ mc  # ss[j, k] = sum of x_j^2 over rows where k is present
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = num / np.sqrt(ss * ss.T)
    return pd.DataFrame(rho, index=cols, columns=cols)


def candidate_pool(df: pd.DataFrame, signal_doc: pd.DataFrame, cfg: Pool, controls: Controls) -> PoolResult:
    control_cols = list(controls.as_dict().values())
    missing_controls = [c for c in control_cols if c not in df.columns]
    if missing_controls:
        raise ValueError(f"controls missing from base panel: {missing_controls}")

    documented = [s for s in signal_doc.index if s in df.columns]
    first12 = df["month"].isin(sorted(df["month"].unique())[:12])
    rows = []
    for s in documented:
        col = df[s]
        rows.append({
            "signal": s,
            "coverage": float(col.notna().mean()),
            "start_coverage": float(col[first12].notna().mean()),
            "median_distinct": float(col.groupby(df["month"]).nunique().median()),
        })
    t = pd.DataFrame(rows).set_index("signal")
    t["reason"] = ""
    t.loc[t.index.isin(cfg.exclude), "reason"] = "excluded"
    t.loc[(t.reason == "") & (t.median_distinct < cfg.min_distinct_per_month), "reason"] = "not continuous"
    t.loc[(t.reason == "") & (t.coverage < cfg.min_coverage), "reason"] = "low coverage"
    t.loc[(t.reason == "") & (t.start_coverage < cfg.min_start_coverage), "reason"] = "late start"

    passing = sorted(t.index[t.reason == ""])
    rho = rank_corr(df, passing + control_cols)
    max_rho_ctrl = rho.loc[passing, control_cols].abs().max(axis=1)
    t["max_abs_rho_controls"] = max_rho_ctrl
    close = max_rho_ctrl.index[~(max_rho_ctrl < cfg.max_abs_rho_with_controls)]  # NaN counts as too close
    t.loc[close, "reason"] = "correlated with a control"

    pool = sorted(t.index[t.reason == ""])
    log.info("pool: %d documented signals -> %d candidates (%s)", len(t), len(pool),
             t.reason.replace("", "in pool").value_counts().to_dict())
    return PoolResult(pool=pool, table=t, rho=rho.loc[pool + control_cols, pool + control_cols])

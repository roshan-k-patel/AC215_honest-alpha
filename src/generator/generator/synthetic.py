"""Small synthetic firm-month panel with the same columns as data/base/panel.parquet.

Used by the tests and for an offline demo. Not the simulated-returns fallback (that is
base/returns_sim.py, which simulates returns on top of the real Chen–Zimmermann predictors).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def month_range(start: int, n: int) -> list[int]:
    """n consecutive YYYYMM months starting at `start`."""
    y, m = divmod(start, 100)
    out = []
    for _ in range(n):
        out.append(y * 100 + m)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def make_synthetic_panel(
    rng: np.random.Generator,
    n_firms: int = 400,
    n_months: int = 120,
    n_signals: int = 12,
    start: int = 199001,
    missing_frac: float = 0.1,
    real_signal: tuple[str, float] | None = None,
) -> pd.DataFrame:
    """Columns: permno, month, ret_next, prc, me, S01..Snn, S_bin (binary), Size, BM, Mom12m, Price.

    Signals share a common factor (pairwise correlation ~0.2) plus a persistent firm effect,
    so they look a little like real characteristics. `real_signal=(name, coef)` adds a true
    effect coef * (within-month z-score of that signal) to ret_next, for testing that the
    shuffle erases it. Rows are sorted by (month, permno).
    """
    months = month_range(start, n_months)
    n = n_firms * n_months
    yyyymm = np.repeat(months, n_firms)
    permno = np.tile(np.arange(10001, 10001 + n_firms), n_months)

    cols: dict[str, np.ndarray] = {"permno": permno, "month": yyyymm}
    common = rng.standard_normal(n)
    names = [f"S{i:02d}" for i in range(1, n_signals + 1)] + ["Size", "BM", "Mom12m"]
    for name in names:
        firm = np.tile(rng.standard_normal(n_firms), n_months)
        x = 0.45 * common + 0.6 * firm + 0.66 * rng.standard_normal(n)
        x[rng.random(n) < missing_frac] = np.nan
        cols[name] = x
    cols["S_bin"] = (rng.random(n) < 0.3).astype(float)
    cols["prc"] = np.exp(rng.normal(3.0, 1.0, n))       # raw price, for the universe filter
    cols["me"] = np.exp(rng.normal(5.0, 1.5, n))        # raw market equity
    cols["Price"] = np.log(cols["prc"])

    # month effect + fat-tailed firm noise (Student-t, df=4, scaled to sd 0.12)
    market = np.repeat(rng.normal(0.009, 0.045, n_months), n_firms)
    df_ = 4.0
    noise = rng.standard_t(df_, n) * 0.12 / np.sqrt(df_ / (df_ - 2))
    ret = market + noise
    if real_signal is not None:
        name, coef = real_signal
        x = pd.Series(cols[name])
        g = x.groupby(yyyymm)
        z = ((x - g.transform("mean")) / g.transform("std")).fillna(0.0).to_numpy()
        ret = ret + coef * z
    cols["ret_next"] = ret
    return pd.DataFrame(cols)


def make_signal_doc(panel: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """signal_doc.csv for a synthetic panel: random published signs, placeholder definitions."""
    controls = {"Size": "Log market equity.", "BM": "Book equity divided by market equity.",
                "Mom12m": "Return over the past 12 months, skipping the most recent month.",
                "Price": "Log share price."}
    # Definitions must not contain the signal name: real names may not appear in agent files.
    greek = iter(["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota", "kappa",
                  "lambda", "mu", "nu", "xi", "omicron", "pi", "rho", "sigma", "tau", "upsilon"])
    rows = []
    for c in panel.columns:
        if c in ("permno", "month", "ret_next", "prc", "me"):
            continue
        rows.append({"signal": c, "sign": int(rng.choice([-1, 1])),
                     "form": "discrete" if c == "S_bin" else "continuous",
                     "definition": controls.get(c) or f"Synthetic firm characteristic '{next(greek)}' (test data).",
                     "category": "synthetic"})
    return pd.DataFrame(rows, columns=["signal", "sign", "form", "definition", "category"])

"""The correct test: equal-weighted decile long-short on one variable, t-stat on the monthly spread.

This is the same computation the test interface runs for a portfolio-sort spec, so the
realized t in the answer key is exactly what an agent's test call would report.

Ranking convention, used everywhere (sorting here, planting in plant.py):
    within each month, over firms with non-missing V,
        u = (rank - 0.5) / n          (average ranks for ties, so u is in (0, 1))
        group = floor(u * n_groups)   (0 = bottom decile, n_groups - 1 = top)
Planting uses s = Phi^-1(u) with the same u, so sorting on V and sorting on s give
identical deciles.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


def cross_sectional_u(month: np.ndarray, v: np.ndarray) -> np.ndarray:
    """(rank - 0.5) / n within month; NaN where v is missing."""
    s = pd.Series(np.asarray(v, dtype=float))
    by = s.groupby(np.asarray(month))
    rank = by.rank(method="average")
    n = by.transform("count")
    return ((rank - 0.5) / n).to_numpy()


def groups_from_u(u: np.ndarray, n_groups: int) -> np.ndarray:
    """Portfolio index 0..n_groups-1, or -1 where u is NaN (firm not sorted)."""
    g = np.full(u.shape, -1, dtype=np.int64)
    ok = ~np.isnan(u)
    g[ok] = np.floor(u[ok] * n_groups).astype(np.int64)
    return g


def decile_groups(month: np.ndarray, v: np.ndarray, n_groups: int = 10) -> np.ndarray:
    return groups_from_u(cross_sectional_u(month, v), n_groups)


@dataclass(frozen=True)
class LongShort:
    spread: pd.Series  # monthly top-minus-bottom mean, indexed by month (sorted)

    @property
    def n_months(self) -> int:
        return len(self.spread)

    @property
    def mean(self) -> float:
        return float(self.spread.mean())

    @property
    def sd(self) -> float:
        return float(self.spread.std(ddof=1))

    @property
    def t(self) -> float:
        """t = mean / (sd / sqrt(T)) on the monthly spread series (no Newey–West: shuffled
        and simulated noise has no serial correlation by construction)."""
        return self.mean / (self.sd / np.sqrt(self.n_months))


def long_short_from_groups(
    month: np.ndarray, groups: np.ndarray, y: np.ndarray, n_groups: int = 10
) -> LongShort:
    """Monthly mean of y in the top group minus the bottom group.

    A month is dropped if either extreme group is empty there."""
    month = np.asarray(month)
    groups = np.asarray(groups)
    top, bottom = groups == n_groups - 1, groups == 0
    df = pd.DataFrame({"month": month, "y": np.asarray(y, dtype=float)})
    top_mean = df[top].groupby("month")["y"].mean()
    bottom_mean = df[bottom].groupby("month")["y"].mean()
    spread = (top_mean - bottom_mean).dropna().sort_index()
    return LongShort(spread=spread)


def long_short(month: np.ndarray, v: np.ndarray, y: np.ndarray, n_groups: int = 10) -> LongShort:
    """Sort on v each month, return the top-minus-bottom spread of y."""
    return long_short_from_groups(month, decile_groups(month, v, n_groups), y, n_groups)


def net_of_residual(month: np.ndarray, v: np.ndarray, others: list[np.ndarray]) -> np.ndarray:
    """v net of other variables: the residual, month by month, of a least-squares regression of
    v's normal score on the others' normal scores and an intercept.

    Scores are Phi^-1(u) with u ranked over the firms that have every variable, the convention
    above. NaN where any variable is missing and in a month with too few firms for the
    regression. This is the statistic the test interface computes for a `net_of` request
    (test_interface/conditional.py); a test holds the two to the same numbers. The generator
    carries its own copy because the test interface depends on the generator."""
    from scipy.stats import norm

    month = np.asarray(month)
    cols = [np.asarray(v, dtype=float)] + [np.asarray(o, dtype=float) for o in others]
    if not others:
        raise ValueError("net_of_residual needs at least one other variable")
    present = ~np.isnan(np.column_stack(cols)).any(axis=1)
    out = np.full(month.shape, np.nan)
    if not present.any():
        return out
    m = month[present]
    scores = [norm.ppf(cross_sectional_u(m, c[present])) for c in cols]
    y, x = scores[0], np.column_stack(scores[1:])
    resid = np.full(m.shape, np.nan)
    order = np.argsort(m, kind="stable")
    sorted_m = m[order]
    edges = np.flatnonzero(np.r_[True, sorted_m[1:] != sorted_m[:-1], True])
    n_coef = x.shape[1] + 1
    for a, b in zip(edges[:-1], edges[1:]):
        idx = order[a:b]
        if len(idx) <= n_coef:
            continue
        design = np.column_stack([np.ones(len(idx)), x[idx]])
        coef, *_ = np.linalg.lstsq(design, y[idx], rcond=None)
        resid[idx] = y[idx] - design @ coef
    out[present] = resid
    return out


def bonferroni_hurdle(k: int, alpha: float = 0.05, two_sided: bool = True) -> float:
    """|t| hurdle that keeps the chance of ANY false positive among k tests at alpha.

    Two-sided: z at 1 - alpha / (2k)  (k=1 -> 1.96, k=10 -> 2.81, k=20 -> 3.02).
    One-sided: z at 1 - alpha / k, for tests whose direction was fixed before the data was
    seen (open question for the test interface: see docs/test-interface-proposal.md).
    Valid however the k tests are correlated, hence conservative when they are.
    """
    from scipy.stats import norm

    if k < 1:
        raise ValueError("k must be >= 1")
    return float(norm.ppf(1 - alpha / (2 * k if two_sided else k)))

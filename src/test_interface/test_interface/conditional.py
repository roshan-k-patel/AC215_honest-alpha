"""A candidate net of other candidates: the `net_of` field of a test request.

A variable that is correlated with a real predictor carries part of its effect second-hand, and
a plain sort on it is significant for that reason alone. To separate the two, the tested
variable is replaced, month by month, by the part of it that the named variables do not explain:

    within each month, over firms with every variable present,
        u = (rank - 0.5) / n                 the generator's ranking convention (stats.py)
        s = Phi^-1(u)                        the normal score, the same transform planting uses
        s_v = a + b . s_others + e           least squares, one regression per month
    the test then sorts on e exactly as it would sort on the variable itself.

Ranks are taken over the common sample, so every score is close to standard normal in every
month whatever the variables' own distributions. A firm with any of the variables missing has
no residual and is left out of the sort for that month, as a firm with a missing value of the
tested variable is left out of the plain sort. A month with too few firms for the regression is
left out whole.
"""

from __future__ import annotations

import numpy as np
from generator.stats import cross_sectional_u
from scipy.stats import norm


def net_of_score(month: np.ndarray, v: np.ndarray, others: list[np.ndarray]) -> np.ndarray:
    """Residual of v's within-month normal score on the others' normal scores and an intercept.
    NaN where any of the variables is missing, and for a month with fewer firms than the
    regression has coefficients plus one."""
    month = np.asarray(month)
    cols = [np.asarray(v, dtype=float)] + [np.asarray(o, dtype=float) for o in others]
    if not others:
        raise ValueError("net_of_score needs at least one other variable")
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

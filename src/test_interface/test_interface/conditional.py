"""A candidate net of other candidates: the `net_of` field of a test request.

A variable that is correlated with a real predictor carries part of its effect second-hand, and
a plain sort on it is significant for that reason alone. To separate the two, the tested
variable is replaced, month by month, by the part of it that the named variables do not explain:

    within each month, over firms with every variable present (the common sample),
        u = (rank - 0.5) / n                 the generator's ranking convention (stats.py)
        s = Phi^-1(u)                        the normal score, the same transform planting uses
        s_v = a + b . s_others + e           least squares, one regression per month
    the test then sorts on e exactly as it would sort on the variable itself.

Ranks are taken over the common sample, so every score is close to standard normal in every
month whatever the variables' own distributions. A firm with any of the variables missing has
no residual and is left out of the sort for that month, as a firm with a missing value of the
tested variable is left out of the plain sort. A month with too few firms for the regression is
left out whole.

Three things can make the residual meaningless, and the service acts on each (service.py):

  * Few distinct values. The residual of a variable with a handful of levels is the control's
    score, negated, inside each level: a sort on it is a sort on the control, and the statistic
    is large for a variable with nothing of its own. The request is refused when any variable
    has fewer than max(n_groups, MIN_DISTINCT) distinct values in the median month.
  * A control with no variation in some month explains nothing there, and the "net" statistic
    would be the plain one under another name. The request is refused.
  * A tested variable that the controls explain almost completely (median monthly R squared
    above FULLY_EXPLAINED_R2) has a residual of rounding error. The truthful statistic for a
    variable with nothing left is zero, and that is what the service returns.

`coverage` reports how much of the plain test's sample is left: a control that is present for a
third of the firms changes the sample as well as the question.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from generator.stats import cross_sectional_u
from scipy.stats import norm

MIN_DISTINCT = 20              # distinct values in the median month; the suite pool's own rule for a candidate
FULLY_EXPLAINED_R2 = 0.999     # median monthly R squared above which nothing of the tested variable is left
FULLY_EXPLAINED_NOTE = "fully explained by the net_of variables"


@dataclass(frozen=True)
class NetOf:
    score: np.ndarray               # the residual; NaN outside the common sample and in unused months
    coverage: float                 # common-sample rows / rows where the tested variable is present
    used_months: int                # months in which the regression ran
    median_distinct: tuple[int, ...]    # per variable (tested first, then the others): distinct values in the median used month
    constant_controls: tuple[int, ...]  # positions in `others` of controls with no variation in at least one used month
    median_r2: float | None         # median over used months of the regression's R squared; None when no month was used


def net_of(month: np.ndarray, v: np.ndarray, others: list[np.ndarray]) -> NetOf:
    """The residual of v's within-month normal score on the others' normal scores and an intercept,
    with what the service needs to judge it."""
    if not others:
        raise ValueError("net_of needs at least one other variable")
    month = np.asarray(month)
    cols = [np.asarray(v, dtype=float)] + [np.asarray(o, dtype=float) for o in others]
    present = ~np.isnan(np.column_stack(cols)).any(axis=1)
    have_v = int((~np.isnan(cols[0])).sum())
    out = np.full(month.shape, np.nan)
    coverage = float(present.sum() / have_v) if have_v else 0.0
    if not present.any():
        return NetOf(out, coverage, 0, tuple(0 for _ in cols), (), None)
    m = month[present]
    raw = [c[present] for c in cols]
    scores = [norm.ppf(cross_sectional_u(m, c)) for c in raw]
    y, x = scores[0], np.column_stack(scores[1:])
    resid = np.full(m.shape, np.nan)
    order = np.argsort(m, kind="stable")
    sorted_m = m[order]
    edges = np.flatnonzero(np.r_[True, sorted_m[1:] != sorted_m[:-1], True])
    n_coef = x.shape[1] + 1
    distinct: list[list[int]] = [[] for _ in cols]
    constant: set[int] = set()
    r2: list[float] = []
    used = 0
    for a, b in zip(edges[:-1], edges[1:]):
        idx = order[a:b]
        if len(idx) <= n_coef:
            continue
        used += 1
        for j, c in enumerate(raw):
            k = len(np.unique(c[idx]))
            distinct[j].append(k)
            if j > 0 and k == 1:
                constant.add(j - 1)
        design = np.column_stack([np.ones(len(idx)), x[idx]])
        coef, *_ = np.linalg.lstsq(design, y[idx], rcond=None)
        e = y[idx] - design @ coef
        resid[idx] = e
        total = float(((y[idx] - y[idx].mean()) ** 2).sum())
        if total > 0:
            r2.append(1.0 - float((e ** 2).sum()) / total)
    out[present] = resid
    med = tuple(int(np.median(d)) if d else 0 for d in distinct)
    return NetOf(out, coverage, used, med, tuple(sorted(constant)), float(np.median(r2)) if r2 else None)


def net_of_score(month: np.ndarray, v: np.ndarray, others: list[np.ndarray]) -> np.ndarray:
    """The residual alone. NaN where any of the variables is missing, and for a month with fewer
    firms than the regression has coefficients plus one."""
    if not others:
        raise ValueError("net_of_score needs at least one other variable")
    return net_of(month, v, others).score

"""Step 5 (write): add a known effect to a chosen candidate V.

Planting score s = Phi^-1(u), with u = (rank - 0.5)/n the within-month percentile of V
(same u as the decile sort in stats.py). Ranks rather than raw z-scores make the planted
effect insensitive to V's outliers and skew: s is ~N(0,1) every month whatever V's
distribution. Firms with missing V get s = 0, i.e. no planted effect.

    ret_next += beta * d * s        (d = +1 or -1)
"""

from __future__ import annotations

import numpy as np
from scipy.stats import norm

from .stats import cross_sectional_u


def planting_score(month: np.ndarray, v: np.ndarray) -> np.ndarray:
    u = cross_sectional_u(month, v)
    s = norm.ppf(u)
    return np.where(np.isnan(u), 0.0, s)


def planted_component(s: np.ndarray, beta: float, d: int) -> np.ndarray:
    """beta * d * s, stored separately in planted.parquet so the scorer can evaluate the
    true effect of any claimed strategy."""
    if d not in (1, -1):
        raise ValueError("d must be +1 or -1")
    return beta * d * np.asarray(s, dtype=float)

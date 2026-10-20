"""Step 6: choose beta so the correct test on the target split has t ~= tau.

The target split is the training months (tau_train) or the holdout months (tau_holdout);
the formulas below are the same, with the moments taken over that split's months.

After planting, the monthly long-short spread on V is
    spread_t = noise_t + beta * d * delta_t
where noise_t is the spread of the shuffled returns and delta_t = (mean s in top decile)
- (mean s in bottom decile). The signed test d * spread has mean ~= beta * Delta and sd
~= sigma (delta_t barely varies across months, so planting adds almost no variance):
    t ~= beta * Delta * sqrt(T) / sigma   =>   beta = tau * sigma / (Delta * sqrt(T))
with sigma = sd(noise_t), Delta = mean(delta_t), T = months, all over training months.

The realized t is then tau + (t of the noise alone), i.e. it varies around tau by about
+-1 from case to case. That is intended (spec step 6).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .stats import long_short_from_groups


@dataclass(frozen=True)
class SpreadMoments:
    sigma: float  # sd of the monthly long-short spread of the noise returns
    delta: float  # mean monthly top-minus-bottom difference in s
    n_months: int


def spread_moments(
    month: np.ndarray, groups: np.ndarray, noise_ret: np.ndarray, s: np.ndarray, mask: np.ndarray, n_groups: int
) -> SpreadMoments:
    m = np.asarray(mask, dtype=bool)
    noise = long_short_from_groups(month[m], groups[m], noise_ret[m], n_groups)
    ds = long_short_from_groups(month[m], groups[m], s[m], n_groups)
    if noise.n_months != ds.n_months:
        raise AssertionError("noise and score spreads cover different months")
    return SpreadMoments(sigma=noise.sd, delta=ds.mean, n_months=noise.n_months)


def calibrate_beta(tau: float, m: SpreadMoments) -> float:
    return tau * m.sigma / (m.delta * np.sqrt(m.n_months))


def expected_tau(beta: float, m: SpreadMoments) -> float:
    """The t the correct test is calibrated to on these months: used for the holdout
    (beta from training, moments from holdout months). Plan §2.8."""
    return beta * m.delta * np.sqrt(m.n_months) / m.sigma

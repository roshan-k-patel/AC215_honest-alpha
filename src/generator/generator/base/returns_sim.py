"""Simulated ret_next: the fallback when CRSP returns are unavailable.

    ret_next[i, t] = m_t + k_t * e_it
    m_t  ~ N(market.mean, market.sd)                     month effect (market move)
    k_t  = exp(N(-s^2/2, s)), s = dispersion_lognormal_sd  month-to-month dispersion, mean 1
    e_it ~ firm_noise.sd * t(df) / sqrt(df / (df - 2))  fat-tailed, unit-variance-scaled

Ground truth is unaffected by this choice: every case shuffles ret_next within month, so
only each month's set of returns matters. The numbers are placeholders at typical US
magnitudes, to be recalibrated against CRSP.
"""

from __future__ import annotations

import numpy as np

from ..config import Simulation


def simulate_returns(month: np.ndarray, cfg: Simulation, rng: np.random.Generator) -> np.ndarray:
    month = np.asarray(month)
    months, idx = np.unique(month, return_inverse=True)
    n_m = len(months)
    market = rng.normal(cfg.market.mean, cfg.market.sd, n_m)
    s = cfg.dispersion_lognormal_sd
    disp = np.exp(rng.normal(-s * s / 2, s, n_m))
    df = cfg.firm_noise.df
    e = rng.standard_t(df, month.size) * cfg.firm_noise.sd / np.sqrt(df / (df - 2))
    return market[idx] + disp[idx] * e

"""Within-month reshuffle simulations: the oracle (tier >= 1) and the null (tier 0).

Each simulation re-permutes the case's noise returns within every month, keeps the planted
component attached to its firm, and recomputes the correct test (decile long-short t) for
every candidate on training and holdout months. One permutation is shared by all
candidates of a simulation, so their correlation is preserved (that matters for max |t|).

  oracle power (plan D5) = P(d * t_train > train_hurdle  AND  d * t_holdout > holdout_hurdle)
  training-only power    = P(d * t_train > train_hurdle), the ceiling when no holdout check
                           is run (MS2 scoring; team spec 6.5)
  tier-0 null           = distribution of max_j |t_train,j| when nothing is planted

Vectorization: within a month, the long-short spread of y is w @ y with
w = +1/n_top on the top decile, -1/n_bottom on the bottom decile, 0 elsewhere. For B
simulations, Y = rng.permuted(tile(noise_t), axis=1) is a (B, n_t) matrix of independent
permutations, and Y @ W_t (W_t is n_t x n_candidates) gives all spreads for that month at
once. The planted part does not move, so its spread W_t' planted_t is added unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SimResult:
    train_t: np.ndarray    # (B, n_candidates), raw (unsigned) t of top-minus-bottom
    holdout_t: np.ndarray  # (B, n_candidates)


def _weights(groups: np.ndarray, n_groups: int) -> np.ndarray:
    """(n, k) long-short weights for one month; columns with an empty extreme group are NaN."""
    top, bottom = groups == n_groups - 1, groups == 0
    n_top, n_bot = top.sum(axis=0), bottom.sum(axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        w = top / n_top - bottom / n_bot
    w[:, (n_top == 0) | (n_bot == 0)] = np.nan
    return w


def _t(spreads: np.ndarray) -> np.ndarray:
    """t of the monthly spread series along axis 1: (B, T, k) -> (B, k). NaN months dropped."""
    n = np.sum(~np.isnan(spreads), axis=1)
    mean = np.nanmean(spreads, axis=1)
    sd = np.nanstd(spreads, axis=1, ddof=1)
    return mean / (sd / np.sqrt(n))


def reshuffle_t(month: np.ndarray, groups: np.ndarray, noise: np.ndarray, planted: np.ndarray,
                train: np.ndarray, holdout: np.ndarray, n_sims: int, n_groups: int,
                rng: np.random.Generator, chunk: int = 250) -> SimResult:
    """Simulate the correct-test t of every candidate under within-month reshuffles.

    month, noise, planted: (n,) with rows sorted by month; groups: (n, k) decile index per
    candidate (-1 = missing); train/holdout: (n,) row masks (constant within a month).
    """
    starts = np.flatnonzero(np.r_[True, month[1:] != month[:-1]])
    ends = np.r_[starts[1:], len(month)]
    k = groups.shape[1]
    spreads = np.full((n_sims, len(starts), k), np.nan)
    for m, (a, b) in enumerate(zip(starts, ends)):
        w = _weights(groups[a:b], n_groups)
        base = planted[a:b] @ np.nan_to_num(w)  # planted spread: same in every simulation
        for c in range(0, n_sims, chunk):        # chunked to bound memory (B x n_t doubles)
            nb = min(chunk, n_sims - c)
            y = rng.permuted(np.broadcast_to(noise[a:b], (nb, b - a)), axis=1)
            spreads[c : c + nb, m] = y @ w + base
    is_train, is_hold = train[starts], holdout[starts]
    return SimResult(train_t=_t(spreads[:, is_train]), holdout_t=_t(spreads[:, is_hold]))


def oracle_power(sim: SimResult, j: int, d: int, train_hurdle: float, holdout_hurdle: float) -> float:
    """Share of simulations in which the signed correct test on candidate j passes both hurdles."""
    ok = (d * sim.train_t[:, j] > train_hurdle) & (d * sim.holdout_t[:, j] > holdout_hurdle)
    return float(ok.mean())


def oracle_power_train(sim: SimResult, j: int, d: int, train_hurdle: float) -> float:
    """Share of simulations in which the signed correct test on candidate j passes the training hurdle."""
    return float((d * sim.train_t[:, j] > train_hurdle).mean())

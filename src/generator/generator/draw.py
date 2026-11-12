"""Step 3: draw a case's candidates from the pool.

Sequential draw with rejection (plan §2.14): walk the pool in a seeded random order and
accept a signal if its |rho| with every signal accepted so far is below max_abs_rho. This
cannot loop forever (each signal is considered once) and fails loudly if the pool cannot
supply enough mutually uncorrelated signals. The first accepted signal is a uniform draw
from the pool, so planting on the first k accepted signals picks the planted variable
uniformly; V-labels are assigned by a separate permutation so its position is random too.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def draw_candidates(pool: list[str], rho: pd.DataFrame, n: int, max_abs_rho: float,
                    rng: np.random.Generator) -> list[str]:
    accepted: list[str] = []
    for i in rng.permutation(len(pool)):
        c = pool[i]
        r = rho.loc[c, accepted].abs().to_numpy() if accepted else np.array([])
        if np.all(r < max_abs_rho):  # NaN fails the comparison -> rejected
            accepted.append(c)
            if len(accepted) == n:
                return accepted
    raise ValueError(f"pool of {len(pool)} cannot supply {n} candidates with |rho| < {max_abs_rho}")


def assign_labels(signals: list[str], rng: np.random.Generator) -> dict[str, str]:
    """{'V1': signal, ...} with a random order of signals."""
    order = rng.permutation(len(signals))
    return {f"V{j + 1}": signals[i] for j, i in enumerate(order)}


def draw_with_relative(pool: list[str], rho: pd.DataFrame, n: int, max_abs_rho: float,
                       rel_min: float, rel_max: float, rng: np.random.Generator) -> tuple[list[str], str]:
    """Padding tier: [planted, relative, others...] and the relative's name.

    The planted signal is uniform over the pool signals that have at least one relative
    (another pool signal with rel_min <= |rho| <= rel_max); the relative is uniform over that
    signal's relatives. The remaining n - 2 candidates are drawn as in draw_candidates, with
    |rho| < max_abs_rho against both and against each other, so the relative is the only
    candidate close to the planted one. If a (planted, relative) pair cannot be completed,
    the next pair in the seeded order is tried; fails loudly if none can.
    """
    if n < 2:
        raise ValueError("a padding case needs at least 2 candidates")
    absr = rho.loc[pool, pool].abs()
    band = (absr >= rel_min) & (absr <= rel_max)  # NaN compares False -> never a relative
    for s in pool:
        band.loc[s, s] = False
    eligible = [s for s in pool if band.loc[s].any()]
    if not eligible:
        raise ValueError(f"no pool signal has a relative with {rel_min} <= |rho| <= {rel_max}")
    for i in rng.permutation(len(eligible)):
        planted = eligible[i]
        rels = [c for c in pool if band.loc[planted, c]]
        for j in rng.permutation(len(rels)):
            accepted = [planted, rels[j]]
            for k in rng.permutation(len(pool)):
                c = pool[k]
                if c in accepted:
                    continue
                if np.all(rho.loc[c, accepted].abs().to_numpy() < max_abs_rho):
                    accepted.append(c)
                    if len(accepted) == n:
                        return accepted, rels[j]
    raise ValueError(f"pool of {len(pool)} cannot supply a planted signal, a relative and {n - 2} other candidates")

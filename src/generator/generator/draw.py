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

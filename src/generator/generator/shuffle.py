"""Step 4 (erase): permute ret_next across firms within each month.

Each firm's return now belongs to a random other firm in the same month, so no predictor
has any true effect, while each month's set of returns (its market move, dispersion and
tails) is kept exactly.
"""

from __future__ import annotations

import numpy as np


def within_month_permutation(month: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Index array idx such that ret[idx] is ret permuted within each month.

    Rows must be sorted by month. Sorting by (month, random key) gives, for each month's
    block of rows, a uniformly random ordering of that same block, so row i receives the
    return of a random row from its own month.
    """
    month = np.asarray(month)
    if month.size and np.any(month[1:] < month[:-1]):
        raise ValueError("rows must be sorted by month before shuffling")
    keys = rng.random(month.size)
    return np.lexsort((keys, month))


def shuffle_within_month(month: np.ndarray, ret: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    return np.asarray(ret)[within_month_permutation(month, rng)]

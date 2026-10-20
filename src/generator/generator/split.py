"""Step 7: chronological train / embargo / holdout split of the months.

Holdout = the last round(holdout_frac * N) months. The last `embargo_months` months
before the holdout are dropped from training: a row's ret_next is the following month's
return, so the last training month's ret_next IS the first holdout month's return.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class MonthSplit:
    train: tuple[int, ...]
    embargo: tuple[int, ...]
    holdout: tuple[int, ...]


def split_months(months, holdout_frac: float, embargo_months: int) -> MonthSplit:
    ms = sorted({int(m) for m in months})
    n = len(ms)
    n_holdout = math.floor(holdout_frac * n + 0.5)  # round half up (Python's round() is banker's)
    n_train = n - n_holdout - embargo_months
    if n_holdout < 1 or n_train < 2:
        raise ValueError(f"cannot split {n} months with holdout_frac={holdout_frac}, embargo={embargo_months}")
    return MonthSplit(
        train=tuple(ms[:n_train]),
        embargo=tuple(ms[n_train : n - n_holdout]),
        holdout=tuple(ms[n - n_holdout :]),
    )


def month_masks(month: np.ndarray, split: MonthSplit) -> tuple[np.ndarray, np.ndarray]:
    """Row masks (train, holdout); embargo rows are in neither."""
    month = np.asarray(month)
    return np.isin(month, split.train), np.isin(month, split.holdout)

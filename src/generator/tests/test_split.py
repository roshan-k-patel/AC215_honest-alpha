import numpy as np
import pytest

from generator.split import month_masks, split_months
from generator.synthetic import month_range


def test_thirty_year_window_70_30_with_embargo():
    months = month_range(199001, 360)
    sp = split_months(months, 0.30, 1)
    assert (len(sp.train), len(sp.embargo), len(sp.holdout)) == (251, 1, 108)
    assert sp.embargo == (201012,)  # month 252: last month before the holdout (201101-201912)
    assert max(sp.train) < min(sp.embargo) < min(sp.holdout)
    assert set(sp.train) | set(sp.embargo) | set(sp.holdout) == set(months)


def test_no_embargo_and_unsorted_input():
    months = month_range(199001, 10)[::-1]
    sp = split_months(months, 0.3, 0)
    assert sp.embargo == () and sp.train == tuple(month_range(199001, 7))


def test_impossible_split_rejected():
    with pytest.raises(ValueError):
        split_months(month_range(199001, 3), 0.3, 2)


def test_masks_exclude_embargo_rows():
    months = np.repeat(month_range(199001, 10), 3)
    sp = split_months(months, 0.3, 1)
    train, hold = month_masks(months, sp)
    assert not np.any(train & hold)
    assert np.all(~(train | hold) == np.isin(months, sp.embargo))

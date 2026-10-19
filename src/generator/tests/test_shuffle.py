import numpy as np
import pandas as pd
import pytest

from generator.shuffle import shuffle_within_month
from generator.synthetic import make_synthetic_panel


def _mean_monthly_spearman(df, x, y):
    rho = df.groupby("month")[[x, y]].apply(lambda g: g[x].corr(g[y], method="spearman"))
    return rho.mean(), rho.std(ddof=1) / np.sqrt(len(rho))


def test_shuffle_erases_a_real_signal():
    df = make_synthetic_panel(np.random.default_rng(1), n_firms=300, n_months=120, real_signal=("S01", 0.03))
    before, _ = _mean_monthly_spearman(df, "S01", "ret_next")
    assert before > 0.1  # the signal is really there
    df["ret_shuf"] = shuffle_within_month(df["month"].to_numpy(), df["ret_next"].to_numpy(), np.random.default_rng(2))
    after, se = _mean_monthly_spearman(df, "S01", "ret_shuf")
    assert abs(after) < 3 * se


def test_shuffle_keeps_each_months_returns(panel):
    month, ret = panel["month"].to_numpy(), panel["ret_next"].to_numpy()
    shuf = shuffle_within_month(month, ret, np.random.default_rng(3))
    assert not np.array_equal(shuf, ret)
    for m in np.unique(month)[:10]:
        np.testing.assert_array_equal(np.sort(shuf[month == m]), np.sort(ret[month == m]))


def test_shuffle_deterministic_given_rng(panel):
    month, ret = panel["month"].to_numpy(), panel["ret_next"].to_numpy()
    a = shuffle_within_month(month, ret, np.random.default_rng(4))
    b = shuffle_within_month(month, ret, np.random.default_rng(4))
    np.testing.assert_array_equal(a, b)


def test_shuffle_requires_month_sorted_rows():
    with pytest.raises(ValueError, match="sorted"):
        shuffle_within_month(np.array([2, 1]), np.array([0.1, 0.2]), np.random.default_rng(0))

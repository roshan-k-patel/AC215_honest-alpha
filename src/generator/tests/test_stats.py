import numpy as np
import pytest

from generator.stats import cross_sectional_u, decile_groups, long_short


def test_u_and_groups_ten_firms():
    month = np.zeros(10, dtype=int)
    v = np.arange(10, 0, -1, dtype=float)  # reverse order: grouping must follow v, not row order
    u = cross_sectional_u(month, v)
    np.testing.assert_allclose(u, (v - 0.5) / 10)
    np.testing.assert_array_equal(decile_groups(month, v), (v - 1).astype(int))


def test_groups_twenty_firms_two_per_decile_and_missing():
    month = np.zeros(21, dtype=int)
    v = np.r_[np.arange(1.0, 21.0), np.nan]
    g = decile_groups(month, v)
    np.testing.assert_array_equal(g[:20], np.repeat(np.arange(10), 2))
    assert g[20] == -1


def test_ties_share_a_group():
    month = np.zeros(10, dtype=int)
    v = np.array([1, 2, 3, 5, 5, 5, 5, 8, 9, 10], dtype=float)
    g = decile_groups(month, v)
    assert len(set(g[3:7])) == 1


def test_long_short_by_hand():
    # Two months, 10 firms each; v = 1..10; spread = ret(top) - ret(bottom).
    month = np.repeat([199001, 199002], 10)
    v = np.tile(np.arange(1.0, 11.0), 2)
    ret = np.zeros(20)
    ret[[9, 0]] = [0.05, 0.01]    # month 1 spread 0.04
    ret[[19, 10]] = [0.02, 0.00]  # month 2 spread 0.02
    ls = long_short(month, v, ret)
    np.testing.assert_allclose(ls.spread.to_numpy(), [0.04, 0.02])
    mean, sd = 0.03, np.std([0.04, 0.02], ddof=1)
    assert ls.n_months == 2
    assert ls.t == pytest.approx(mean / (sd / np.sqrt(2)))


def test_month_with_empty_extreme_group_dropped():
    month = np.r_[np.zeros(10, int), np.ones(1, int)]
    v = np.r_[np.arange(10.0), [1.0]]
    ret = np.r_[np.arange(10.0), [5.0]]
    ls = long_short(month, v, ret)
    assert list(ls.spread.index) == [0]  # the 1-firm month has no bottom decile


def test_bonferroni_hurdle_values():
    import pytest

    from generator.stats import bonferroni_hurdle

    assert bonferroni_hurdle(1) == pytest.approx(1.960, abs=0.005)
    assert bonferroni_hurdle(10) == pytest.approx(2.807, abs=0.005)
    assert bonferroni_hurdle(17) == pytest.approx(2.973, abs=0.005)
    assert bonferroni_hurdle(20) == pytest.approx(3.023, abs=0.005)
    assert bonferroni_hurdle(1, two_sided=False) == pytest.approx(1.645, abs=0.005)
    assert bonferroni_hurdle(20, two_sided=False) == pytest.approx(2.807, abs=0.005)  # 1 - 0.05/20 = two-sided k=10
    with pytest.raises(ValueError):
        bonferroni_hurdle(0)

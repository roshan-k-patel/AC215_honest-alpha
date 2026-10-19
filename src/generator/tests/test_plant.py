import numpy as np
import pytest

from generator.plant import planted_component, planting_score
from generator.stats import decile_groups


def test_score_standard_normal_each_month(panel):
    month, v = panel["month"].to_numpy(), panel["S01"].to_numpy()
    s = planting_score(month, v)
    ok = ~np.isnan(v)
    for m in np.unique(month)[:5]:
        sm = s[(month == m) & ok]
        assert abs(sm.mean()) < 1e-12        # quantiles are symmetric
        assert 0.97 < sm.std() < 1.0          # normal quantile grid, slightly under 1


def test_score_missing_is_zero_and_monotone(panel):
    month, v = panel["month"].to_numpy(), panel["S01"].to_numpy()
    s = planting_score(month, v)
    assert np.all(s[np.isnan(v)] == 0.0)
    m = (month == month[0]) & ~np.isnan(v)
    order = np.argsort(v[m])
    assert np.all(np.diff(s[m][order]) > 0)


def test_deciles_of_score_equal_deciles_of_v(panel):
    month, v = panel["month"].to_numpy(), panel["S02"].to_numpy()
    s = planting_score(month, v)
    ok = ~np.isnan(v)
    g_v = decile_groups(month, v)
    g_s = decile_groups(month[ok], s[ok])
    np.testing.assert_array_equal(g_v[ok], g_s)


def test_planted_component():
    s = np.array([-1.0, 0.0, 2.0])
    np.testing.assert_allclose(planted_component(s, 0.01, -1), [0.01, 0.0, -0.02])
    with pytest.raises(ValueError):
        planted_component(s, 0.01, 0)

"""Planting recovers the target t: across many seeds the realized training t of the
correct test centres on tau_train with sd ~1 (spec 'Tests': planting recovers beta)."""

import numpy as np
import pytest

from generator.calibrate import calibrate_beta, expected_tau, spread_moments
from generator.plant import planted_component, planting_score
from generator.shuffle import shuffle_within_month
from generator.split import month_masks, split_months
from generator.stats import decile_groups, long_short, long_short_from_groups


def _realized_train_t(panel, var, tau, d, seed):
    month = panel["month"].to_numpy()
    v = panel[var].to_numpy()
    groups = decile_groups(month, v)
    s = planting_score(month, v)
    sp = split_months(month, 0.30, 1)
    train, _ = month_masks(month, sp)

    noise = shuffle_within_month(month, panel["ret_next"].to_numpy(), np.random.default_rng(seed))
    mom = spread_moments(month, groups, noise, s, train, 10)
    beta = calibrate_beta(tau, mom)
    assert expected_tau(beta, mom) == pytest.approx(tau)  # calibration inverts expected_tau

    ret = noise + planted_component(s, beta, d)
    ls = long_short_from_groups(month[train], groups[train], ret[train])
    return d * ls.t  # the correct test is signed


@pytest.mark.parametrize("d", [1, -1])
def test_mean_realized_t_near_target(panel, d):
    tau = 4.0
    ts = np.array([_realized_train_t(panel, "S03", tau, d, seed) for seed in range(200)])
    # 200 draws: standard error of the mean ~0.07, so +-0.2 is ~3 SE.
    assert abs(ts.mean() - tau) < 0.2
    assert 0.8 < ts.std(ddof=1) < 1.2


def test_tau_holdout_targets_the_holdout():
    """Calibrating on holdout moments puts the expected holdout t at the target; the
    planted config accepts exactly one of tau_train / tau_holdout."""
    import pytest
    from pydantic import ValidationError

    from generator.config import Planted

    assert Planted(tau_holdout=2.9).calibrated_on == "holdout"
    with pytest.raises(ValidationError):
        Planted(tau_train=4.0, tau_holdout=2.9)
    with pytest.raises(ValidationError):
        Planted()

    rng = np.random.default_rng(3)
    month = np.repeat(np.arange(200), 300)
    v = rng.standard_normal(len(month))
    noise = rng.standard_t(5, len(month)) * 0.1
    g, s = decile_groups(month, v, 10), planting_score(month, v)
    hold = month >= 140
    m_hold = spread_moments(month, g, noise, s, hold, 10)
    beta = calibrate_beta(2.9, m_hold)
    assert abs(expected_tau(beta, m_hold) - 2.9) < 1e-9
    realized = long_short(month[hold], v[hold], (noise + planted_component(s, beta, 1))[hold]).t
    noise_only = long_short(month[hold], v[hold], noise[hold]).t
    assert abs(realized - (2.9 + noise_only)) < 0.15  # realized = target + t of the noise alone

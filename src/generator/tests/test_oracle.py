import numpy as np
from scipy.stats import norm

from generator.calibrate import calibrate_beta, expected_tau, spread_moments
from generator.oracle import oracle_power, oracle_power_train, reshuffle_t
from generator.plant import planted_component, planting_score
from generator.stats import decile_groups

T, N, G = 240, 400, 10


def _setup(tau, seed=0):
    rng = np.random.default_rng(seed)
    month = np.repeat(np.arange(T), N)
    v = rng.standard_normal(len(month))
    noise = rng.standard_t(5, len(month)) * 0.1
    train, holdout = month < 168, month >= 169
    g = decile_groups(month, v, G)
    s = planting_score(month, v)
    beta = calibrate_beta(tau, spread_moments(month, g, noise, s, train, G)) if tau else 0.0
    planted = planted_component(s, beta, 1)
    tau_h = expected_tau(beta, spread_moments(month, g, noise, s, holdout, G)) if tau else 0.0
    return month, g[:, None], noise, planted, train, holdout, tau_h, rng


def test_null_t_is_standard_normal():
    month, g, noise, planted, train, holdout, _, rng = _setup(0)
    sim = reshuffle_t(month, g, noise, planted, train, holdout, 1000, G, rng)
    assert abs(sim.train_t.mean()) < 0.1 and 0.9 < sim.train_t.std() < 1.1
    assert oracle_power(sim, 0, 1, 1.96, 1.65) < 0.01  # ~ 0.025 * 0.05


def test_power_matches_closed_form():
    month, g, noise, planted, train, holdout, tau_h, rng = _setup(3.0)
    sim = reshuffle_t(month, g, noise, planted, train, holdout, 1000, G, rng)
    expected = norm.cdf(3.0 - 1.96) * norm.cdf(tau_h - 1.65)
    assert abs(oracle_power(sim, 0, 1, 1.96, 1.65) - expected) < 0.05
    assert abs(oracle_power_train(sim, 0, 1, 1.96) - norm.cdf(3.0 - 1.96)) < 0.05
    assert oracle_power_train(sim, 0, 1, 1.96) >= oracle_power(sim, 0, 1, 1.96, 1.65)
    assert abs(sim.train_t.mean() - 3.0) < 0.15


def test_large_tau_power_near_one_and_deterministic():
    args = _setup(8.0)[:6]
    a = reshuffle_t(*args, 200, G, np.random.default_rng(1))
    b = reshuffle_t(*args, 200, G, np.random.default_rng(1))
    assert oracle_power(a, 0, 1, 1.96, 1.65) > 0.99
    np.testing.assert_array_equal(a.train_t, b.train_t)

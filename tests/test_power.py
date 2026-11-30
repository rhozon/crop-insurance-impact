"""Power of a difference-in-differences design with m periods before, r after and autocorrelation rho."""
import numpy as np
import pytest
from scipy import stats

from cix import power


def test_variance_formula_against_monte_carlo():
    rng = np.random.default_rng(0)
    n, p, m, r, rho = 400, 0.5, 3, 4, 0.6
    sd_u, sd_e = np.sqrt(rho), np.sqrt(1 - rho)
    est = []
    for _ in range(3000):
        D = rng.random(n) < p
        u = rng.normal(0, sd_u, n)[:, None]
        Y = u + rng.normal(0, sd_e, (n, m + r))
        diff = Y[:, m:].mean(1) - Y[:, :m].mean(1)
        est.append(diff[D].mean() - diff[~D].mean())
    se_mc = np.std(est)
    assert power.se(n, p, m, r, rho, 1.0) == pytest.approx(se_mc, rel=0.05)


def test_mde_and_power_are_consistent():
    se = power.se(1000, 0.3, 4, 4, 0.5, 2.0)
    mde = power.mde(1000, 0.3, 4, 4, 0.5, 2.0, alpha=0.05, power=0.8)
    assert mde == pytest.approx((stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) * se)
    assert power.power(mde, 1000, 0.3, 4, 4, 0.5, 2.0) == pytest.approx(0.8, abs=1e-3)


def test_equal_correlation_scales_the_variance_by_one_minus_rho():
    # with m = r the bracket is 2 (1 - rho) / m: more periods help by the same factor at any rho,
    # and a higher correlation lowers the variance of a difference in differences
    gain_low = power.se(500, 0.5, 1, 1, 0.1, 1) / power.se(500, 0.5, 5, 5, 0.1, 1)
    gain_high = power.se(500, 0.5, 1, 1, 0.9, 1) / power.se(500, 0.5, 5, 5, 0.9, 1)
    assert gain_low == pytest.approx(gain_high) == pytest.approx(5 ** 0.5)
    assert power.se(500, 0.5, 3, 3, 0.9, 1) < power.se(500, 0.5, 3, 3, 0.1, 1)

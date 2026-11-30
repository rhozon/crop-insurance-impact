"""Standardised Precipitation Index: gamma fit by calendar month, zeros handled, rolling accumulation."""
import numpy as np
import pandas as pd
import pytest
from scipy import stats

from cix import spi


def test_spi_of_gamma_data_is_standard_normal():
    rng = np.random.default_rng(0)
    idx = pd.date_range("1951-01-01", periods=12 * 70, freq="MS")
    x = pd.Series(rng.gamma(2.0, 50.0, len(idx)), index=idx)
    s = spi.spi(x, scale=1, calib=("1951", "2020"))
    assert s.mean() == pytest.approx(0, abs=0.05) and s.std() == pytest.approx(1, abs=0.05)


def test_zero_rain_months_use_the_mixed_distribution():
    idx = pd.date_range("1981-01-01", periods=12 * 30, freq="MS")
    rng = np.random.default_rng(1)
    v = rng.gamma(1.5, 20.0, len(idx))
    v[::5] = 0.0
    x = pd.Series(v, index=idx)
    s = spi.spi(x, scale=1, calib=("1981", "2010"))
    assert np.isfinite(s).all()
    # a zero month sits at the probability of a zero in its calendar month
    jan = x[x.index.month == 1]
    q = (jan == 0).mean()
    z0 = s[(x == 0) & (x.index.month == 1)]
    if len(z0):
        assert z0.iloc[0] == pytest.approx(stats.norm.ppf(q / 2 if q > 0 else 1e-6), abs=0.6)


def test_constant_rain_does_not_break_the_fit():
    idx = pd.date_range("1981-01-01", periods=12 * 30, freq="MS")
    x = pd.Series(50.0, index=idx)
    s = spi.spi(x, scale=1, calib=("1981", "2010"))
    assert s.isna().all()  # no variation, no index


def test_thom_estimator_matches_gamma_parameters():
    rng = np.random.default_rng(5)
    a, b = spi.thom(rng.gamma(3.0, 20.0, 20000))
    assert a == pytest.approx(3.0, rel=0.05) and b == pytest.approx(20.0, rel=0.05)


def test_six_month_scale_accumulates_before_fitting():
    idx = pd.date_range("1981-01-01", periods=12 * 40, freq="MS")
    x = pd.Series(np.full(len(idx), 100.0), index=idx)
    x.iloc[-6:] = 10.0  # six dry months at the end
    s = spi.spi(x + np.random.default_rng(2).normal(0, 5, len(idx)).clip(-50, 50), scale=6, calib=("1981", "2010"))
    assert s.iloc[:5].isna().all() and s.iloc[-1] < -2

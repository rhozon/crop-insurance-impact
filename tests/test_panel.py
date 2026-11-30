"""Panel in SQL: grains summed, coverage of subsidised insurance, February SPI-6; adoption cohorts and sample."""
import numpy as np
import pandas as pd
import pytest

from cix import panel


@pytest.fixture
def inputs():
    pam = pd.DataFrame([
        {"ibge": 1, "year": 2010, "crop": "soja", "planted_ha": 800, "harvested_ha": 800, "output_t": 2400, "yield_kg_ha": 3000, "value_brl_k": 2000},
        {"ibge": 1, "year": 2010, "crop": "milho", "planted_ha": 200, "harvested_ha": 200, "output_t": 1000, "yield_kg_ha": 5000, "value_brl_k": 400},
        {"ibge": 1, "year": 2010, "crop": "feijao", "planted_ha": 999, "harvested_ha": 999, "output_t": 1, "yield_kg_ha": 1, "value_brl_k": 1},
        {"ibge": 2, "year": 2010, "crop": "soja", "planted_ha": 500, "harvested_ha": 400, "output_t": 1000, "yield_kg_ha": 2500, "value_brl_k": 800}])
    psr = pd.DataFrame([
        {"ibge": 1, "year": 2010, "crop": "soja", "policies": 3, "area_ha": 150, "insured_value": 1, "premium": 1, "subsidy": 10,
         "indemnity": 5, "indemnity_drought": 5, "indemnity_hail": 0, "indemnity_frost": 0, "indemnity_rain": 0, "indemnity_other": 0},
        {"ibge": 1, "year": 2010, "crop": "outras", "policies": 9, "area_ha": 900, "insured_value": 1, "premium": 1, "subsidy": 1,
         "indemnity": 0, "indemnity_drought": 0, "indemnity_hail": 0, "indemnity_frost": 0, "indemnity_rain": 0, "indemnity_other": 0}])
    spi = pd.DataFrame({"ibge": [1, 1, 2], "month": pd.to_datetime(["2010-01-01", "2010-02-01", "2010-02-01"]), "spi": [0.3, -1.7, 0.2]})
    return pam, psr, spi


def test_panel_sums_grains_and_computes_coverage(inputs):
    p = panel.build(*inputs).set_index("ibge")
    assert p.loc[1, "planted_ha"] == 1000 and p.loc[1, "insured_ha"] == 150
    assert p.loc[1, "coverage"] == pytest.approx(0.15)
    assert p.loc[2, "coverage"] == 0 and p.loc[2, "policies"] == 0
    assert p.loc[1, "spi6_feb"] == pytest.approx(-1.7)


def test_adoption_year_is_the_first_year_above_the_threshold():
    p = pd.DataFrame({"ibge": [1] * 5 + [2] * 5, "year": list(range(2006, 2011)) * 2,
                      "coverage": [0.0, 0.02, 0.06, 0.01, 0.2] + [0.0] * 5, "planted_ha": 2000.0})
    g = panel.adoption(p, threshold=0.05)
    assert g[1] == 2008 and g[2] == 0


def test_detrend_removes_each_unit_pre_period_line():
    years = list(range(2000, 2011))
    p = pd.DataFrame({"ibge": [1] * 11 + [2] * 11, "year": years * 2,
                      "y": [1.0 + 0.1 * (t - 2000) for t in years] + [5.0 - 0.2 * (t - 2000) + (2.0 if t >= 2008 else 0) for t in years]})
    out = panel.detrend(p, "y", (2000, 2005))
    one = out[p["ibge"] == 1]
    two = out[p["ibge"] == 2].to_numpy()
    assert np.allclose(one, 0, atol=1e-12)
    assert np.allclose(two[:8], 0, atol=1e-12) and np.allclose(two[8:], 2.0)


def test_sample_keeps_grain_municipalities_by_pre_period_area():
    p = pd.DataFrame({"ibge": [1, 1, 2, 2], "year": [2001, 2002, 2001, 2002], "planted_ha": [3000, 1000, 100, np.nan]})
    assert panel.sample(p, min_ha=1000) == {1}

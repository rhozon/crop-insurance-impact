"""Group-time ATT (Callaway and Sant'Anna, no covariates), its event-time aggregation, and naive TWFE."""
import numpy as np
import pandas as pd
import pytest

from cix import did


def panel(seed=0, n=600, T=12, effects=None):
    """Staggered adoption in periods 5, 7 and 9 (and never), effect growing with time since adoption."""
    rng = np.random.default_rng(seed)
    groups = rng.choice([5, 7, 9, 0], size=n, p=[0.25, 0.25, 0.2, 0.3])
    unit_fe = rng.normal(0, 1, n)
    rows = []
    for i in range(n):
        for t in range(1, T + 1):
            g = groups[i]
            e = (t - g) if g and t >= g else None
            eff = 0.0 if e is None else (effects(g, e) if effects else 0.5 + 0.2 * e)
            rows.append({"id": i, "t": t, "g": g, "y": unit_fe[i] + 0.3 * t + eff + rng.normal(0, 0.3)})
    return pd.DataFrame(rows)


def test_att_gt_matches_the_difference_in_means_formula():
    d = panel()
    out = did.att_gt(d, "y", "id", "t", "g", control="never")
    w = d.pivot(index="id", columns="t", values="y")
    g = d.groupby("id")["g"].first()
    # post period: long difference from g - 1
    exp = (w.loc[g == 5, 8] - w.loc[g == 5, 4]).mean() - (w.loc[g == 0, 8] - w.loc[g == 0, 4]).mean()
    assert out.set_index(["g", "t"]).loc[(5, 8), "att"] == pytest.approx(exp)
    # pre period with the varying base: one-period difference
    exp_pre = (w.loc[g == 7, 4] - w.loc[g == 7, 3]).mean() - (w.loc[g == 0, 4] - w.loc[g == 0, 3]).mean()
    assert out.set_index(["g", "t"]).loc[(7, 4), "att"] == pytest.approx(exp_pre)


def test_event_study_recovers_known_dynamic_effects():
    d = panel(seed=1, n=3000)
    es = did.event_study(did.att_gt(d, "y", "id", "t", "g", control="never"), d, "id", "g").set_index("e")["att"]
    for e in (0, 1, 2, 3):
        assert es[e] == pytest.approx(0.5 + 0.2 * e, abs=0.05)
    for e in (-3, -2):
        assert abs(es[e]) < 0.05


def test_not_yet_treated_control_excludes_units_treated_by_then():
    d = panel(seed=2)
    out = did.att_gt(d, "y", "id", "t", "g", control="notyet").set_index(["g", "t"])
    w = d.pivot(index="id", columns="t", values="y")
    g = d.groupby("id")["g"].first()
    ctrl = (g == 0) | (g > 8)
    exp = (w.loc[g == 5, 8] - w.loc[g == 5, 4]).mean() - (w.loc[ctrl, 8] - w.loc[ctrl, 4]).mean()
    assert out.loc[(5, 8), "att"] == pytest.approx(exp)


def test_twfe_is_biased_when_effects_grow_and_timing_varies():
    d = panel(seed=3, n=3000, effects=lambda g, e: 0.3 * (e + 1))
    es = did.event_study(did.att_gt(d, "y", "id", "t", "g", control="never"), d, "id", "g")
    post_cs = es[es["e"] >= 0]["att"].mean()
    tw = did.twfe(d, "y", "id", "t", "g")
    assert tw < post_cs - 0.1  # already-treated units serve as controls and pull TWFE down

"""Difference in differences with staggered adoption.

att_gt is the group-time average treatment effect of Callaway and Sant'Anna (2021) without covariates:
for adoption cohort g and period t, the mean change of the cohort minus the mean change of the controls,
from g - 1 for t >= g and from t - 1 before adoption (the "varying" base period of the R package `did`).
Controls are the never treated, or the never treated plus those not yet treated by then. event_study
averages the cohorts at each time since adoption, weighted by cohort size. twfe is the usual two-way fixed
effects coefficient, kept to show how it goes wrong when effects grow and timing varies (Goodman-Bacon 2021).
The R side (R/event_study.R) runs the `did` package; tests check both give the same point estimates.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def att_gt(d: pd.DataFrame, y: str, idv: str, tv: str, gv: str, control: str = "never") -> pd.DataFrame:
    w = d.pivot_table(index=idv, columns=tv, values=y, aggfunc="first")
    G = d.groupby(idv)[gv].first().reindex(w.index).fillna(0).astype(int)
    periods = sorted(w.columns)
    first = periods[0]
    rows = []
    for g in sorted(x for x in G.unique() if x > first):
        if g - 1 not in w.columns:
            continue
        tr = G == g
        for t in periods[1:]:
            base = g - 1 if t >= g else t - 1
            if base not in w.columns:
                continue
            if control == "never":
                ct = G == 0
            else:
                ct = (G == 0) | ((G > max(t, base)) & (G != g))
            dt = (w.loc[tr, t] - w.loc[tr, base]).dropna()
            dc = (w.loc[ct, t] - w.loc[ct, base]).dropna()
            if len(dt) == 0 or len(dc) == 0:
                continue
            rows.append({"g": int(g), "t": int(t), "e": int(t - g), "att": float(dt.mean() - dc.mean()),
                         "n_treated": int(len(dt)), "n_control": int(len(dc))})
    return pd.DataFrame(rows)


def event_study(att: pd.DataFrame, d: pd.DataFrame, idv: str, gv: str) -> pd.DataFrame:
    size = d.groupby(idv)[gv].first().value_counts()
    a = att.copy()
    a["w"] = a["g"].map(size).astype(float)
    out = a.groupby("e").apply(lambda x: pd.Series({"att": np.average(x["att"], weights=x["w"]), "groups": len(x),
                                                    "units": x["w"].sum()}), include_groups=False)
    return out.reset_index()


def twfe(d: pd.DataFrame, y: str, idv: str, tv: str, gv: str) -> float:
    """Coefficient on the adoption dummy with unit and period fixed effects (balanced panel)."""
    x = d[[idv, tv, y]].copy()
    x["D"] = ((d[gv] > 0) & (d[tv] >= d[gv])).astype(float)
    for c in (y, "D"):
        x[c] = x[c] - x.groupby(idv)[c].transform("mean") - x.groupby(tv)[c].transform("mean") + x[c].mean()
    return float((x["D"] * x[y]).sum() / (x["D"] ** 2).sum())

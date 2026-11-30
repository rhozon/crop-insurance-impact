"""Results to the strict JSON the page's app reads (no NaN), with the sources and licences of the data."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

NOTICE = ("Insurance: MAPA, SISSER/PSR open data, CC BY, aggregated by municipality (no personal data). Crops: IBGE, "
          "Produção Agrícola Municipal (Fonte: IBGE). Rainfall: CRU TS 4.09, University of East Anglia Climatic Research "
          "Unit, Open Government Licence v3.0.")
UF = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI", 23: "CE", 24: "RN", 25: "PB",
      26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES", 33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS",
      51: "MT", 52: "GO", 53: "DF"}


def clean(x, nd: int = 5):
    if isinstance(x, (float, np.floating)):
        x = float(x)
        return None if (math.isnan(x) or math.isinf(x)) else round(x, nd)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, pd.Timestamp):
        return x.strftime("%Y-%m-%d")
    if isinstance(x, dict):
        return {str(k): clean(v, nd) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [clean(v, nd) for v in x]
    return x


def scalar(x):
    """R writes some single numbers as [[x]]; unwrap them (None stays None)."""
    while isinstance(x, list) and len(x) == 1:
        x = x[0]
    return x


def tidy_es(es: dict) -> dict:
    for y, r in es.items():
        if not isinstance(r, dict) or "twfe" not in r:
            continue
        for k in ("cs_never", "cs_notyet"):
            r[k]["pretest_p"] = scalar(r[k].get("pretest_p"))
        h = r.get("honest") or {}
        if "original" in h:
            h["original"] = {k: scalar(v) for k, v in h["original"].items()}
    return es


def tidy_sens(sens: dict) -> dict:
    for th, block in sens.items():
        for y, r in block.items():
            if isinstance(r, dict) and "cs_notyet" in r:
                r["cs_notyet"]["pretest_p"] = scalar(r["cs_notyet"].get("pretest_p"))
    return sens


def build(data: Path, results: Path) -> dict:
    j = lambda n: json.loads((results / n).read_text(encoding="utf-8"))
    desc, es, res = j("describe.json"), tidy_es(j("event_study.json")), j("resilience.json")
    by = pd.DataFrame(desc["by_uf"])
    by = by[(by["year"] >= 2006) & (by["planted"] > 50000)]
    years = sorted(by["year"].unique().tolist())
    by_uf = {UF[int(u)]: [float(x) for x in g.set_index("year").reindex(years)["coverage"].fillna(0)] for u, g in by.groupby("uf_code")}
    nat = [r for r in desc["national"] if r["year"] >= 2003]
    site = {"notice": NOTICE,
            "meta": {"n_sample": desc["n_sample"], "n_all": desc["n_all"], "years_uf": years, "threshold": 0.05},
            "national": nat, "by_uf": by_uf, "cohorts": desc["cohorts"],
            "es": es, "resilience": res, "python_check": desc["python_unconditional"],
            "sens": tidy_sens(j("sensitivity.json")) if (results / "sensitivity.json").exists() else {}}
    site = clean(site)
    (results / "site.json").write_text(json.dumps(site, separators=(",", ":"), ensure_ascii=False, allow_nan=False),
                                       encoding="utf-8")
    return site

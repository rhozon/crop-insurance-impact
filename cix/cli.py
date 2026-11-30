"""python -m cix.cli {data,spi,es,resilience,describe,export,all} --data DIR"""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
THRESHOLDS = {"g": 0.05, "g1": 0.01, "g10": 0.10}


def step_spi(data: Path) -> None:
    from cix import spi

    gz = data / "raw" / "cru" / "cru_ts4.09.1901.2024.pre.dat.nc.gz"
    nc = data / "work" / "cru_pre.nc"
    if not nc.exists():
        with gzip.open(gz, "rb") as a, open(nc, "wb") as b:
            shutil.copyfileobj(a, b)
    c = pd.read_parquet(data / "work" / "centroids.parquet")
    s = spi.municipal_spi(nc, c, scale=6)
    s.to_parquet(data / "work" / "spi6.parquet")


def step_data(data: Path) -> None:
    from cix import panel, psr

    w = data / "work"
    ps = psr.combine(pd.read_parquet(f) for f in sorted(w.glob("psr_agg_*.parquet")))
    ps.to_parquet(w / "psr_agg.parquet")
    pam = pd.read_parquet(w / "pam.parquet")
    sp = pd.read_parquet(w / "spi6.parquet")
    p = panel.build(pam, ps, sp)
    p = p[(p["year"] >= 2000) & (p["year"] <= 2024)].copy()
    p["uf_code"] = p["ibge"] // 100000
    keep = panel.sample(p)
    a = p[p["ibge"].isin(keep)].copy()
    for name, thr in THRESHOLDS.items():
        a[name] = a["ibge"].map(panel.adoption(a, thr))
    pre = a[a["year"] <= 2005].groupby("ibge").agg(pre_area=("planted_ha", "mean"), pre_soy=("soy_ha", "sum"),
                                                   pre_all=("planted_ha", "sum"))
    a["log_pre_area"] = a["ibge"].map(np.log(pre["pre_area"]))
    a["soy_share_pre"] = a["ibge"].map((pre["pre_soy"] / pre["pre_all"]).fillna(0))
    a["log_planted"] = np.log(a["planted_ha"].where(a["planted_ha"] > 0))
    a["log_value"] = np.log(a["value_brl_k"].where(a["value_brl_k"] > 0))
    a = a.sort_values(["ibge", "year"]).reset_index(drop=True)
    for c in ("log_planted", "log_value", "soy_yield"):
        a[c + "_dt"] = panel.detrend(a, c)
    a.to_parquet(w / "analysis.parquet")
    p.to_parquet(w / "panel_all.parquet")
    print("analysis", a["ibge"].nunique(), "municipalities;", a.groupby("ibge")["g"].first().value_counts().sort_index().to_dict())


def _r(script: str, data: Path) -> None:
    RESULTS.mkdir(exist_ok=True)
    subprocess.run(["Rscript", str(ROOT / "R" / script), str(data / "work"), str(RESULTS)], check=True)


def step_es(data: Path) -> None:
    _r("event_study.R", data)


def step_resilience(data: Path) -> None:
    _r("resilience.R", data)


def step_sens(data: Path) -> None:
    _r("sensitivity.R", data)


def step_describe(data: Path) -> None:
    from cix import did
    from cix.export import clean

    w = data / "work"
    a = pd.read_parquet(w / "analysis.parquet")
    allp = pd.read_parquet(w / "panel_all.parquet")
    nat = allp.groupby("year").agg(planted=("planted_ha", "sum"), insured=("insured_ha", "sum"),
                                   subsidy=("subsidy", "sum"), indemnity=("indemnity", "sum")).reset_index()
    nat["coverage"] = nat["insured"] / nat["planted"]
    by_uf = allp.groupby(["uf_code", "year"]).agg(planted=("planted_ha", "sum"), insured=("insured_ha", "sum")).reset_index()
    by_uf["coverage"] = by_uf["insured"] / by_uf["planted"]
    cohorts = {k: a.groupby("ibge")[k].first().value_counts().sort_index().to_dict() for k in THRESHOLDS}
    py = {}
    for y in ("log_planted", "log_value", "soy_yield"):
        d = a.dropna(subset=[y])
        full = d.groupby("ibge")["year"].transform("count") == d["year"].nunique()
        d = d[full]
        att = did.att_gt(d, y, "ibge", "year", "g", control="never")
        py[y] = {"event_study": did.event_study(att, d, "ibge", "g").to_dict(orient="records"),
                 "twfe": did.twfe(d, y, "ibge", "year", "g"), "n": int(d["ibge"].nunique())}
    out = {"national": nat.to_dict(orient="records"), "by_uf": by_uf.to_dict(orient="records"), "cohorts": cohorts,
           "n_sample": int(a["ibge"].nunique()), "n_all": int(allp["ibge"].nunique()), "python_unconditional": py}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "describe.json").write_text(json.dumps(clean(out), indent=1, allow_nan=False), encoding="utf-8")


def step_export(data: Path) -> None:
    from cix import export

    export.build(data, RESULTS)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    steps = ["spi", "data", "es", "sens", "resilience", "describe", "export"]
    ap.add_argument("step", choices=steps + ["all"])
    ap.add_argument("--data", type=Path, default=Path("C:/Users/rodri/data/crop-insurance"))
    a = ap.parse_args(argv)
    for s in (steps if a.step == "all" else [a.step]):
        globals()[f"step_{s}"](a.data)
        print("done", s, flush=True)


if __name__ == "__main__":
    main()

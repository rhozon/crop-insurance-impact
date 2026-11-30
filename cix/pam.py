"""IBGE Produção Agrícola Municipal (SIDRA table 1612): planted and harvested area, output, yield and value of
soybeans, corn and wheat by municipality and year."""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

PRODUCTS = {"2713": "soja", "2711": "milho", "2716": "trigo"}
VARS = {"109": "planted_ha", "216": "harvested_ha", "214": "output_t", "112": "yield_kg_ha", "215": "value_brl_k"}
URL = "https://apisidra.ibge.gov.br/values/t/1612/n6/all/v/{v}/p/{y}/c81/{c}"


def parse(rows: list[dict], var: str) -> pd.DataFrame:
    """SIDRA rows (the first one is the header) to (ibge, year, crop, var, value); '-', '...' and 'X' become NaN."""
    recs = []
    for r in rows[1:]:
        v = r.get("V", "")
        try:
            val = float(v)
        except ValueError:
            val = float("nan")
        recs.append({"ibge": int(r["D1C"]), "year": int(r["D3C"]), "crop": PRODUCTS.get(r["D4C"], r["D4C"]),
                     "var": VARS.get(var, var), "value": val})
    return pd.DataFrame(recs)


def _one(out: Path, y: int, v: str) -> Path:
    f = out / f"pam_{y}_{v}.parquet"
    if f.exists():
        return f
    url = URL.format(v=v, y=y, c=",".join(PRODUCTS))
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "crop-insurance-impact"})
            with urllib.request.urlopen(req, timeout=300) as r:
                rows = json.loads(r.read().decode("utf-8"))
            break
        except Exception:
            time.sleep(5 * (attempt + 1))
    else:
        raise RuntimeError(url)
    parse(rows, v).to_parquet(f)
    return f


def fetch(out: Path, years=range(2000, 2025), workers: int = 6) -> pd.DataFrame:
    from concurrent.futures import ThreadPoolExecutor

    out.mkdir(parents=True, exist_ok=True)
    jobs = [(y, v) for y in years for v in VARS]
    with ThreadPoolExecutor(workers) as ex:
        files = list(ex.map(lambda a: _one(out, *a), jobs))
    parts = [pd.read_parquet(f) for f in files]
    d = pd.concat(parts, ignore_index=True)
    return d.pivot_table(index=["ibge", "year", "crop"], columns="var", values="value", aggfunc="first").reset_index()

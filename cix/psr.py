"""PSR (premium subsidy for rural insurance) policies aggregated by municipality, year and crop.

The MAPA files list every subsidised policy with the insured person's name and a partly masked document
number, and the property's coordinates. None of that is needed: the reader streams the file and keeps
only sums by municipality (IBGE code), policy year and crop group. No row with a person's data is ever
written to disk or returned.
"""
from __future__ import annotations

import csv
import io
import unicodedata
from collections import defaultdict
from typing import IO, Iterable

import pandas as pd

FIELDS = {"year": "ANO_APOLICE", "ibge": "CD_GEOCMU", "crop": "NM_CULTURA_GLOBAL", "area": "NR_AREA_TOTAL",
          "limit": "VL_LIMITE_GARANTIA", "premium": "VL_PREMIO_LIQUIDO", "subsidy": "VL_SUBVENCAO_FEDERAL",
          "indemnity": "VALOR_INDENIZAÇÃO", "event": "EVENTO_PREPONDERANTE", "uf": "SG_UF_PROPRIEDADE"}
EVENTS = ("drought", "hail", "frost", "rain", "other")


def _key(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper().strip()


def crop(raw: str) -> str:
    k = _key(raw)
    if k.startswith("SOJA"):
        return "soja"
    if k.startswith("MILHO"):
        return "milho"
    if k.startswith("TRIGO"):
        return "trigo"
    return "outras"


def event(raw: str) -> str | None:
    k = _key(raw)
    if not k or k in ("-", "NAN"):
        return None
    if "SECA" in k or "ESTIAGEM" in k:
        return "drought"
    if "GRANIZO" in k:
        return "hail"
    if "GEADA" in k:
        return "frost"
    if "CHUVA" in k or "INUNDA" in k or "ENCHENTE" in k:
        return "rain"
    return "other"


def num(raw) -> float:
    s = str(raw).strip()
    if s in ("", "-"):
        return 0.0
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def _col(header: list[str], name: str) -> int:
    norm = [_key(h) for h in header]
    return norm.index(_key(name))


def aggregate(stream: IO[str]) -> pd.DataFrame:
    reader = csv.reader(stream, delimiter=";")
    header = next(reader)
    idx = {k: _col(header, v) for k, v in FIELDS.items()}
    acc: dict[tuple, dict] = defaultdict(lambda: defaultdict(float))
    for r in reader:
        if len(r) < len(header):
            continue
        try:
            ibge, year = int(r[idx["ibge"]]), int(r[idx["year"]])
        except ValueError:
            continue
        a = acc[(ibge, year, crop(r[idx["crop"]]), r[idx["uf"]].strip())]
        a["policies"] += 1
        for k in ("area", "limit", "premium", "subsidy", "indemnity"):
            a[k] += num(r[idx[k]])
        ev = event(r[idx["event"]])
        if ev:
            a["indemnity_" + ev] += num(r[idx["indemnity"]])
    rows = []
    for (ibge, year, cr, uf), a in acc.items():
        rec = {"ibge": ibge, "year": year, "crop": cr, "uf": uf, "policies": int(a["policies"]), "area_ha": a["area"],
               "insured_value": a["limit"], "premium": a["premium"], "subsidy": a["subsidy"], "indemnity": a["indemnity"]}
        for ev in EVENTS:
            rec["indemnity_" + ev] = a.get("indemnity_" + ev, 0.0)
        rows.append(rec)
    return pd.DataFrame(rows)


def aggregate_url(url: str, encoding: str = "latin-1") -> pd.DataFrame:
    """Stream a remote CSV straight into the aggregation (the file itself is never saved)."""
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (crop-insurance-impact)"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return aggregate(io.TextIOWrapper(r, encoding=encoding, newline=""))


def combine(parts: Iterable[pd.DataFrame]) -> pd.DataFrame:
    d = pd.concat(list(parts), ignore_index=True)
    keys = ["ibge", "year", "crop", "uf"]
    return d.groupby(keys, as_index=False).sum(numeric_only=True)

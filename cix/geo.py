"""Municipal centroids from the IBGE mesh API (one request per state), to read the rainfall grid."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

UFS = (11, 12, 13, 14, 15, 16, 17, 21, 22, 23, 24, 25, 26, 27, 28, 29, 31, 32, 33, 35, 41, 42, 43, 50, 51, 52, 53)
URL = ("https://servicodados.ibge.gov.br/api/v3/malhas/estados/{uf}?formato=application/vnd.geo+json"
       "&qualidade=minima&intrarregiao=municipio")


def _ring(r):
    a = np.asarray(r, float)
    x, y = a[:, 0], a[:, 1]
    cr = x[:-1] * y[1:] - x[1:] * y[:-1]
    area = cr.sum() / 2
    if area == 0:
        return 0.0, float(x.mean()), float(y.mean())
    cx = ((x[:-1] + x[1:]) * cr).sum() / (6 * area)
    cy = ((y[:-1] + y[1:]) * cr).sum() / (6 * area)
    return abs(area), cx, cy


def centroid(geom: dict) -> tuple[float, float]:
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    A = X = Y = 0.0
    for poly in polys:
        a, cx, cy = _ring(poly[0])  # outer ring; holes are negligible at this scale
        A, X, Y = A + a, X + a * cx, Y + a * cy
    return X / A, Y / A


def table(fc: dict) -> pd.DataFrame:
    rows = []
    for f in fc["features"]:
        x, y = centroid(f["geometry"])
        rows.append({"ibge": int(f["properties"]["codarea"]), "lon": x, "lat": y})
    return pd.DataFrame(rows)


def fetch(out: Path) -> pd.DataFrame:
    parts = []
    for uf in UFS:
        req = urllib.request.Request(URL.format(uf=uf), headers={"User-Agent": "crop-insurance-impact"})
        with urllib.request.urlopen(req, timeout=120) as r:
            parts.append(table(json.loads(r.read().decode("utf-8"))))
    d = pd.concat(parts, ignore_index=True)
    d["uf_code"] = d["ibge"] // 100000
    d.to_parquet(out)
    return d

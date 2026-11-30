"""Municipal panel (DuckDB SQL in sql/panel.sql), adoption cohorts and the analysis sample."""
from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

SQL = Path(__file__).resolve().parents[1] / "sql"
PRE = (2000, 2005)


def build(pam: pd.DataFrame, psr: pd.DataFrame, spi: pd.DataFrame) -> pd.DataFrame:
    con = duckdb.connect()
    for n, df in (("pam", pam), ("psr", psr), ("spi", spi)):
        con.register(n, df)
    return con.execute((SQL / "panel.sql").read_text(encoding="utf-8")).df()


def adoption(p: pd.DataFrame, threshold: float = 0.05, first: int = 2006) -> pd.Series:
    """First year (from 2006) with coverage at or above the threshold; 0 for never."""
    q = p[(p["year"] >= first) & (p["coverage"] >= threshold)]
    g = q.groupby("ibge")["year"].min()
    return g.reindex(sorted(p["ibge"].unique())).fillna(0).astype(int)


def detrend(p: pd.DataFrame, col: str, years: tuple[int, int] = PRE) -> pd.Series:
    """Outcome net of each municipality's own linear trend fitted on the pre-programme years (NaN with fewer
    than four of them), a robustness check for groups that were already growing faster."""
    def one(g):
        pre = g[(g["year"] >= years[0]) & (g["year"] <= years[1])].dropna(subset=[col])
        if len(pre) < 4:
            return pd.Series(np.nan, index=g.index)
        b, a = np.polyfit(pre["year"], pre[col], 1)
        return g[col] - (a + b * g["year"])

    return p.groupby("ibge", group_keys=False)[["year", col]].apply(one).reindex(p.index)


def sample(p: pd.DataFrame, min_ha: float = 1000.0) -> set:
    """Municipalities whose mean grain area before the programme (2000-2005) is at least min_ha."""
    pre = p[(p["year"] >= PRE[0]) & (p["year"] <= PRE[1])]
    m = pre.groupby("ibge")["planted_ha"].mean()
    return set(m[m >= min_ha].index)

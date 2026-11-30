"""Municipal panel (DuckDB SQL in sql/panel.sql), adoption cohorts and the analysis sample."""
from __future__ import annotations

from pathlib import Path

import duckdb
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


def sample(p: pd.DataFrame, min_ha: float = 1000.0) -> set:
    """Municipalities whose mean grain area before the programme (2000-2005) is at least min_ha."""
    pre = p[(p["year"] >= PRE[0]) & (p["year"] <= PRE[1])]
    m = pre.groupby("ibge")["planted_ha"].mean()
    return set(m[m >= min_ha].index)

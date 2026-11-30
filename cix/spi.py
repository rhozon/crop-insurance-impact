"""Standardised Precipitation Index (McKee et al. 1993; algorithm as in Guttman 1999) from CRU TS rainfall.

Rain is summed over `scale` months; for each calendar month a gamma distribution is fitted to the sums
of the calibration years (1981-2010 by default), with the share of zeros q handled as a mixed
distribution, H(x) = q + (1 - q) G(x); SPI = inverse standard normal of H. SPI-6 ending in February
covers the summer crop season (September to February) in the Centre-South.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def thom(x: np.ndarray) -> tuple[float, float] | None:
    """Gamma shape and scale by Thom's approximation to maximum likelihood; None without variation."""
    x = np.asarray(x, float)
    x = x[x > 0]
    if len(x) < 5:
        return None
    A = np.log(x.mean()) - np.log(x).mean()
    if not np.isfinite(A) or A <= 1e-9:
        return None
    a = (1 + np.sqrt(1 + 4 * A / 3)) / (4 * A)
    return float(a), float(x.mean() / a)


def spi(x: pd.Series, scale: int = 6, calib: tuple[str, str] = ("1981", "2010")) -> pd.Series:
    acc = x.rolling(scale, min_periods=scale).sum()
    out = pd.Series(np.nan, index=x.index)
    cal = acc[(acc.index >= calib[0]) & (acc.index <= f"{calib[1]}-12-31")]
    for m in range(1, 13):
        ref = cal[cal.index.month == m].dropna()
        cur = acc[acc.index.month == m]
        if len(ref) < 10:
            continue
        q = float((ref <= 0).mean())
        fit = thom(ref.values)
        if fit is None:
            continue
        a, b = fit
        h = q + (1 - q) * stats.gamma.cdf(cur.clip(lower=0).values, a, loc=0, scale=b)
        h = np.where(cur.values <= 0, q / 2 if q > 0 else 1e-6, h)
        out.loc[cur.index] = stats.norm.ppf(np.clip(h, 1e-6, 1 - 1e-6))
    out[acc.isna()] = np.nan
    return out


def municipal_spi(nc_path, centroids: pd.DataFrame, scale: int = 6, start: str = "1975-01-01") -> pd.DataFrame:
    """SPI of the CRU cell nearest to each municipal centroid; one fit per distinct cell."""
    import xarray as xr

    ds = xr.open_dataset(nc_path)
    pre = ds["pre"].sel(time=slice(start, None), lat=slice(-35, 6), lon=slice(-75, -33)).load()
    lats, lons = pre["lat"].values, pre["lon"].values
    c = centroids.copy()
    c["ci"] = np.abs(lats[None, :] - c["lat"].values[:, None]).argmin(1)
    c["cj"] = np.abs(lons[None, :] - c["lon"].values[:, None]).argmin(1)
    times = pd.to_datetime(pre["time"].values).to_period("M").to_timestamp()
    cells = {}
    for (i, j) in set(zip(c["ci"], c["cj"])):
        s = pd.Series(pre.values[:, i, j], index=times)
        if s.isna().all():
            # coastal centroid on a sea cell: take the nearest land cell around it
            best = None
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < len(lats) and 0 <= jj < len(lons) and not np.isnan(pre.values[:, ii, jj]).all():
                        best = (ii, jj)
                        break
                if best:
                    break
            if best is None:
                continue
            s = pd.Series(pre.values[:, best[0], best[1]], index=times)
        cells[(i, j)] = spi(s, scale)
    rows = []
    for r in c.itertuples():
        s = cells.get((r.ci, r.cj))
        if s is None:
            continue
        rows.append(pd.DataFrame({"ibge": r.ibge, "month": s.index, "spi": s.values}))
    return pd.concat(rows, ignore_index=True)

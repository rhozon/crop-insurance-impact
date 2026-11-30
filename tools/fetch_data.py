"""Public data for the case, no account. PSR files are aggregated while streaming (never saved raw).

    python -I tools/fetch_data.py ~/data/crop-insurance [psr|cru|pam|sicor|ibge|all]
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PSR_BASE = "https://dados.agricultura.gov.br/dataset/baefdc68-9bad-4204-83e8-f2888b79ab48/resource/"
PSR = {"2006_2015": PSR_BASE + "97f29a77-4e7e-44bf-99b3-a2d75911b6bf/download/dados_abertos_psr_2006a2015csv.csv",
       "2016_2024": PSR_BASE + "54e04a6b-15b3-4bda-a330-b8e805deabe4/download/dados_abertos_psr_2016a2024csv.csv",
       "2025": PSR_BASE + "ac7e4351-974f-4958-9294-627c5cbf289a/download/dados_abertos_psr_2025csv.csv"}
CRU = ("https://crudata.uea.ac.uk/cru/data/hrg/cru_ts_4.09/cruts.2503051245.v4.09/pre/"
       "cru_ts4.09.1901.2024.pre.dat.nc.gz")
UA = {"User-Agent": "Mozilla/5.0 (crop-insurance-impact)"}


def download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=1200) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    tmp.replace(dest)
    print("got", dest.name, dest.stat().st_size, flush=True)


def psr(root: Path) -> None:
    from cix import psr as P

    out = root / "work"
    out.mkdir(parents=True, exist_ok=True)
    for name, url in PSR.items():
        f = out / f"psr_agg_{name}.parquet"
        if f.exists():
            continue
        d = P.aggregate_url(url)
        d.to_parquet(f)
        print("psr", name, len(d), d["policies"].sum(), d["year"].min(), d["year"].max(), flush=True)


def cru(root: Path) -> None:
    download(CRU, root / "raw" / "cru" / "cru_ts4.09.1901.2024.pre.dat.nc.gz")


def pam(root: Path) -> None:
    from cix import pam as P

    P.fetch(root / "raw" / "pam").to_parquet(root / "work" / "pam.parquet")


def ibge(root: Path) -> None:
    from cix import geo

    geo.fetch(root / "work" / "centroids.parquet")


if __name__ == "__main__":
    root = Path(sys.argv[1]).expanduser()
    what = sys.argv[2] if len(sys.argv) > 2 else "all"
    (root / "work").mkdir(parents=True, exist_ok=True)
    for name, fn in (("psr", psr), ("pam", pam), ("ibge", ibge), ("cru", cru)):
        if what in (name, "all"):
            fn(root)

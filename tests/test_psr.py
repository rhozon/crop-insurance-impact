"""PSR policies are aggregated by municipality, year and crop while streaming; nothing personal survives."""
import io

import pytest

from cix import psr

HDR = ("NM_RAZAO_SOCIAL;CD_PROCESSO_SUSEP;NR_PROPOSTA;ID_PROPOSTA;DT_PROPOSTA;DT_INICIO_VIGENCIA;DT_FIM_VIGENCIA;"
       "NM_SEGURADO;NR_DOCUMENTO_SEGURADO;NM_MUNICIPIO_PROPRIEDADE;SG_UF_PROPRIEDADE;LATITUDE;NR_GRAU_LAT;NR_MIN_LAT;"
       "NR_SEG_LAT;LONGITUDE;NR_GRAU_LONG;NR_MIN_LONG;NR_SEG_LONG;NR_DECIMAL_LATITUDE;NR_DECIMAL_LONGITUDE;"
       "NM_CLASSIF_PRODUTO;NM_CULTURA_GLOBAL;NR_AREA_TOTAL;NR_ANIMAL;NR_PRODUTIVIDADE_ESTIMADA;NR_PRODUTIVIDADE_SEGURADA;"
       "NivelDeCobertura;VL_LIMITE_GARANTIA;VL_PREMIO_LIQUIDO;PE_TAXA;VL_SUBVENCAO_FEDERAL;NR_APOLICE;DT_APOLICE;"
       "ANO_APOLICE;CD_GEOCMU;VALOR_INDENIZAÇÃO;EVENTO_PREPONDERANTE")


def row(name, doc, mun, uf, crop, area, lim, prem, sub, year, code, ind, ev):
    return (f"Seg SA;1;2;3;01/01/{year};01/09/{year};01/03/{year + 1};{name};{doc};{mun};{uf};-;-;-;-;-;-;-;-;-25,1;-50,2;"
            f"AGRICOLA;{crop};{area};-;3000;2100;70;{lim};{prem};0,05;{sub};9;01/02/{year};{year};{code};{ind};{ev}")


def test_aggregate_sums_by_municipality_year_crop_and_drops_people():
    text = "\n".join([HDR,
                      row("JOAO DA SILVA", "***123", "Cascavel", "PR", "Soja", "100", "200000", "10000", "4000", 2012, "4104808", "-", "-"),
                      row("MARIA SOUZA", "***456", "Cascavel", "PR", "Soja", "50,5", "100000", "5000", "2000", 2012, "4104808", "30000", "Seca"),
                      row("JOSE", "***789", "Cascavel", "PR", "Milho 2ª safra", "20", "40000", "2000", "800", 2012, "4104808", "-", "-"),
                      row("ANA", "***000", "Toledo", "PR", "Soja", "10", "20000", "1000", "400", 2013, "4127700", "5000", "Granizo")])
    out = psr.aggregate(io.StringIO(text))
    cols = set(out.columns)
    assert not cols & {"NM_SEGURADO", "NR_DOCUMENTO_SEGURADO", "name", "doc", "latitude", "longitude"}
    assert not any("SEGURADO" in c or "LAT" in c or "LONG" in c for c in cols)
    soy = out[(out["ibge"] == 4104808) & (out["year"] == 2012) & (out["crop"] == "soja")].iloc[0]
    assert soy["policies"] == 2
    assert soy["area_ha"] == pytest.approx(150.5)
    assert soy["subsidy"] == pytest.approx(6000)
    assert soy["indemnity"] == pytest.approx(30000)
    assert soy["indemnity_drought"] == pytest.approx(30000)
    corn = out[(out["ibge"] == 4104808) & (out["crop"] == "milho")].iloc[0]
    assert corn["area_ha"] == pytest.approx(20)
    t = out[out["ibge"] == 4127700].iloc[0]
    assert t["indemnity_hail"] == pytest.approx(5000) and t["indemnity_drought"] == 0


def test_export_unwraps_r_scalars():
    from cix import export

    es = {"y": {"twfe": {}, "cs_never": {"pretest_p": [[0.012]]}, "cs_notyet": {"pretest_p": None},
                "honest": {"original": {"lb": [[-1.5]], "ub": [[2.0]]}}}, "n_units": 5}
    out = export.tidy_es(es)["y"]
    assert out["cs_never"]["pretest_p"] == 0.012 and out["cs_notyet"]["pretest_p"] is None
    assert out["honest"]["original"] == {"lb": -1.5, "ub": 2.0}


def test_export_unwraps_sensitivity_results():
    from cix import export

    sens = {"g1": {"cohorts": [], "y": {"n": 3, "twfe": {"att": 0.1}, "cs_notyet": {"pretest_p": [[0.2]]}}}}
    out = export.tidy_sens(sens)
    assert out["g1"]["y"]["cs_notyet"]["pretest_p"] == 0.2


@pytest.mark.parametrize("raw,canon", [("Soja", "soja"), ("Milho 2ª safra", "milho"), ("MILHO", "milho"), ("Trigo", "trigo"),
                                       ("Uva", "outras"), ("Café", "outras"), ("Milho 1ª safra", "milho")])
def test_crop_names(raw, canon):
    assert psr.crop(raw) == canon


@pytest.mark.parametrize("raw,ev", [("Seca", "drought"), ("SECA", "drought"), ("Estiagem", "drought"), ("Granizo", "hail"),
                                    ("Geada", "frost"), ("Chuva excessiva", "rain"), ("Ventos fortes", "other"), ("-", None)])
def test_events(raw, ev):
    assert psr.event(raw) == ev

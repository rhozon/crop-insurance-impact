"""SIDRA rows to a tidy table, with IBGE's missing-value marks as NaN."""
import math

from cix import pam


def test_parse_sidra_rows():
    rows = [{"V": "Valor", "D1C": "Município (Código)", "D3C": "Ano (Código)", "D4C": "Produto (Código)"},
            {"V": "1500", "D1C": "4104808", "D3C": "2010", "D4C": "2713"},
            {"V": "-", "D1C": "4104808", "D3C": "2010", "D4C": "2716"},
            {"V": "X", "D1C": "4127700", "D3C": "2010", "D4C": "2711"}]
    d = pam.parse(rows, "109")
    assert list(d["crop"]) == ["soja", "trigo", "milho"]
    assert d["value"].iloc[0] == 1500.0 and math.isnan(d["value"].iloc[1]) and math.isnan(d["value"].iloc[2])
    assert set(d["var"]) == {"planted_ha"} and d["ibge"].iloc[0] == 4104808 and d["year"].iloc[0] == 2010

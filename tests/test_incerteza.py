"""Testes das checagens de src/build_report.py que não supõem erro normal."""
import numpy as np
import pandas as pd

from build_report import empirical_checks, empirical_lines


def backtest(erros: dict) -> pd.DataFrame:
    """Previsões de 15 meses por origem, com o mesmo erro (log) em todos os meses da origem."""
    linhas = []
    for ano, erro in erros.items():
        origem = pd.Timestamp(ano, 9, 1)
        for mes in pd.date_range(origem + pd.DateOffset(months=1), periods=15, freq="MS"):
            linhas.append({"origin": origem, "month": mes, "forecast": 100.0, "actual": 100.0 * np.exp(erro)})
    return pd.DataFrame(linhas)


def anual(erros: dict) -> pd.DataFrame:
    return pd.DataFrame({"forecast": 100.0, "actual": [100.0 * np.exp(e) for e in erros.values()]},
                        index=[ano + 1 for ano in erros])


def test_conta_os_anos_acima_da_margem_e_a_cobertura_fora_da_amostra():
    erros = {2018: 0.01, 2019: -0.01, 2020: 0.01, 2021: -0.01, 2022: 0.05}
    r = empirical_checks(backtest(erros), anual(erros), needed=0.005)
    assert r["years_above"] == [2019, 2021, 2023] and r["years"] == 5
    # Só a origem de 2022 sai da faixa montada com os erros das outras: 4 de 5 origens dentro.
    assert r["coverage"] == 0.8
    assert (r["worst_origin"], r["worst_inside"], r["horizon"]) == (pd.Timestamp("2022-09-01"), 0, 15)


def test_linhas_de_numeros_usam_os_valores_calculados():
    erros = {2018: 0.01, 2019: -0.01, 2020: 0.01, 2021: -0.01, 2022: 0.05}
    anos, faixa = empirical_lines(empirical_checks(backtest(erros), anual(erros), 0.005), 0.005)
    assert "0,50%" in anos and "3 de 5, ou 60% (2019, 2021, 2023)" in anos
    assert "80% dos meses" in faixa and "09/2022, com 0 de 15" in faixa

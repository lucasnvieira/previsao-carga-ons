"""Testes das métricas do backtest (src/backtest.py) e da média de modelos (src/forecast.py).

São esses números que viram a chance de passar da meta: o RMSE do erro anual vira o desvio
da distribuição da previsão de 2027.
"""
import numpy as np
import pandas as pd
import pytest

from backtest import ORIGINS, summary
from forecast import ENSEMBLE, annual_sims, ensemble_rows


def linhas(modelo, origem, previsao, real):
    """15 meses de backtest (outubro do ano da origem a dezembro do ano seguinte)."""
    origem = pd.Timestamp(origem)
    meses = pd.date_range(origem + pd.DateOffset(months=1), periods=15, freq="MS")
    return pd.DataFrame({"model": modelo, "origin": origem, "month": meses,
                         "forecast": previsao(meses), "actual": real(meses)})


def test_origens_em_setembro_de_2014_a_2024():
    assert ORIGINS[0] == pd.Timestamp("2014-09-01") and ORIGINS[-1] == pd.Timestamp("2024-09-01")
    assert len(ORIGINS) == 11


def test_summary_erro_anual_usa_so_o_ano_seguinte():
    # Erro de 10% nos 3 meses do próprio ano e de 2% nos 12 do ano seguinte.
    prev = lambda ms: np.where(ms.year == 2014, 110.0, 102.0)
    bt = linhas("A", "2014-09-01", prev, lambda ms: np.full(len(ms), 100.0))
    s = summary(bt)
    assert s.loc["A", "erro_anual_medio_abs"] == pytest.approx(2.0)
    assert s.loc["A", "vies_anual"] == pytest.approx(2.0)
    # O MAPE mensal usa os 15 meses.
    assert s.loc["A", "mape_mensal"] == pytest.approx((3 * 10 + 12 * 2) / 15)


def test_summary_rmse_vies_e_ordem():
    real = lambda ms: np.full(len(ms), 100.0)
    bt = pd.concat([
        linhas("A", "2014-09-01", lambda ms: np.full(len(ms), 103.0), real),
        linhas("A", "2015-09-01", lambda ms: np.full(len(ms), 99.0), real),
        linhas("B", "2014-09-01", lambda ms: np.full(len(ms), 101.0), real),
        linhas("B", "2015-09-01", lambda ms: np.full(len(ms), 101.0), real),
    ], ignore_index=True)
    s = summary(bt)
    assert s.loc["A", "erro_anual_rmse"] == pytest.approx(np.sqrt((9 + 1) / 2))
    assert s.loc["A", "vies_anual"] == pytest.approx(1.0)
    assert s.loc["A", "erro_anual_medio_abs"] == pytest.approx(2.0)
    assert s.loc["B", "erro_anual_rmse"] == pytest.approx(1.0)
    assert list(s.index) == ["B", "A"]  # ordenado pelo RMSE


def test_media_de_4_modelos_usa_so_os_modelos_do_ensemble():
    real = lambda ms: np.full(len(ms), 100.0)
    nomes = ENSEMBLE + ["LightGBM", "Ingênuo sazonal"]
    bt = pd.concat([linhas(n, "2014-09-01", lambda ms, k=k: np.full(len(ms), 100.0 + k), real)
                    for k, n in enumerate(nomes)], ignore_index=True)
    ens = ensemble_rows(bt)
    assert set(ens.model) == {"Média de 4 modelos"}
    assert len(ens) == 15
    assert ens.forecast.tolist() == pytest.approx([100.0 + np.mean(range(4))] * 15)
    assert ens.actual.tolist() == pytest.approx([100.0] * 15)


def test_annual_sims_media_do_ano_alvo_e_reprodutivel():
    from models import airline
    idx = pd.date_range("2012-01-01", "2026-09-01", freq="MS")
    t = np.arange(len(idx))
    y = pd.Series(11 + 0.002 * t + 0.03 * np.sin(2 * np.pi * idx.month / 12)
                  + 0.005 * np.random.default_rng(3).standard_normal(len(idx)), index=idx)
    y.index.freq = "MS"
    fut = pd.date_range("2026-10-01", "2027-12-01", freq="MS")
    fit = airline(y, fut)["fit"]
    a = annual_sims(fit, fut, n=200)
    b = annual_sims(fit, fut, n=200)
    assert a.shape == (200,)
    assert np.array_equal(a, b)  # mesma semente, mesmo resultado
    centro = np.exp(airline(y, fut)["mean"][fut.year == 2027]).mean()
    assert np.median(a) == pytest.approx(centro, rel=0.02)

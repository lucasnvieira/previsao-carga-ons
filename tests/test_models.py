"""Testes de src/models.py: calendário, degrau da MMGD e os modelos que rodam sem o Chronos."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import models


def serie(inicio="2010-01-01", fim="2026-09-01", degrau=0.0, ruido=0.0, seed=0):
    """Log da carga sintética: tendência, sazonalidade, ruído e o degrau da MMGD."""
    idx = pd.date_range(inicio, fim, freq="MS")
    t = np.arange(len(idx))
    rng = np.random.default_rng(seed)
    y = 11 + 0.0025 * t + 0.03 * np.sin(2 * np.pi * idx.month / 12) + ruido * rng.standard_normal(len(idx))
    y = pd.Series(y, index=idx) + degrau * models.mmgd_step(idx)
    y.index.freq = "MS"
    return y


# ---------- calendário e degrau ----------

def test_mmgd_step_fracao_de_abril_de_2023():
    idx = pd.date_range("2023-03-01", "2023-05-01", freq="MS")
    # A MMGD entra em 29/04/2023: abril tem 2 de 30 dias na definição nova.
    assert models.mmgd_step(idx).tolist() == pytest.approx([0.0, 2 / 30, 1.0])


def test_adjust_eleva_so_o_que_vem_antes_da_quebra():
    idx = pd.date_range("2023-03-01", "2023-05-01", freq="MS")
    y = pd.Series([10.0, 10.0, 10.0], index=idx)
    out = models.adjust(y, 0.04)
    assert out.tolist() == pytest.approx([10.04, 10.0 + 0.04 * 28 / 30, 10.0])


def test_calendario_dias_uteis_com_feriado_nacional():
    cal = models.calendar(pd.DatetimeIndex(["2024-12-01", "2025-06-01"]))
    # Dezembro de 2024: 22 dias de semana, menos o Natal (quarta-feira).
    assert cal.loc["2024-12-01", "workdays"] == pytest.approx(21 / 31)
    # Junho de 2025: 21 dias de semana e nenhum feriado nacional fixo num dia útil.
    assert cal.loc["2025-06-01", "workdays"] == pytest.approx(21 / 30)


def test_calendario_covid_de_abril_a_junho_de_2020():
    idx = pd.date_range("2020-03-01", "2020-07-01", freq="MS")
    assert models.calendar(idx)["covid"].tolist() == [0.0, 1.0, 1.0, 1.0, 0.0]


def test_estimate_step_recupera_um_degrau_conhecido():
    y = serie(degrau=0.04, ruido=0.004, seed=1)
    step, se = models.estimate_step(y)
    assert step == pytest.approx(0.04, abs=0.01)
    assert 0 < se < 0.02


def test_estimate_step_sem_degrau_fica_perto_de_zero():
    step, se = models.estimate_step(serie(ruido=0.004, seed=2))
    assert abs(step) < 2.5 * se + 0.005


# ---------- modelos ----------

def futuro(y, n=15):
    return pd.date_range(y.index[-1] + pd.DateOffset(months=1), periods=n, freq="MS")


def test_ingenuo_sazonal_repete_o_ultimo_ano():
    y = serie(fim="2024-09-01")
    fc = models.seasonal_naive(y, futuro(y))["mean"]
    for t, v in fc.items():
        ultimo = t - pd.DateOffset(months=12) if t - pd.DateOffset(months=12) <= y.index[-1] else t - pd.DateOffset(months=24)
        assert v == pytest.approx(y[ultimo])


def test_ingenuo_com_crescimento_soma_um_ano_de_crescimento_por_ano_a_frente():
    idx = pd.date_range("2023-01-01", "2024-12-01", freq="MS")
    y = pd.Series([1.0] * 12 + [1.1] * 12, index=idx)
    fc = models.naive_growth(y, futuro(y))["mean"]
    assert fc.iloc[:12].tolist() == pytest.approx([1.2] * 12)
    assert fc.iloc[12:].tolist() == pytest.approx([1.3] * 3)


def test_ingenuo_com_crescimento_conta_os_anos_a_partir_da_origem():
    idx = pd.date_range("2022-10-01", "2024-09-01", freq="MS")
    y = pd.Series([1.0] * 12 + [1.1] * 12, index=idx)
    fc = models.naive_growth(y, futuro(y))["mean"]
    # Origem em setembro: outubro de 2024 a setembro de 2025 é o 1º ano; outubro a dezembro de 2025, o 2º.
    assert fc.iloc[:12].tolist() == pytest.approx([1.2] * 12)
    assert fc.iloc[12:].tolist() == pytest.approx([1.3] * 3)


def test_airline_devolve_quantis_em_ordem_e_no_indice_do_futuro():
    y = serie(fim="2024-09-01", ruido=0.005)
    fut = futuro(y)
    fc = models.airline(y, fut)
    assert list(fc["mean"].index) == list(fut)
    assert (fc["q"][0.1] < fc["q"][0.5]).all() and (fc["q"][0.5] < fc["q"][0.9]).all()
    assert fc["q"][0.5].tolist() == pytest.approx(fc["mean"].tolist())
    # Perto da série: a carga sintética cresce cerca de 3% ao ano.
    assert np.abs(np.exp(fc["mean"] - y.iloc[-1])).max() < 1.15


def test_lightgbm_preve_o_futuro_sem_buracos_e_e_deterministico():
    y = serie(fim="2024-09-01", ruido=0.005)
    fut = futuro(y)
    a = models.lightgbm(y, fut)["mean"]
    b = models.lightgbm(y, fut)["mean"]
    assert list(a.index) == list(fut)
    assert np.isfinite(a).all()
    assert a.tolist() == b.tolist()
    # O modelo não muda a série de entrada (a previsão é recursiva sobre uma cópia).
    assert y.index[-1] == pd.Timestamp("2024-09-01")


def test_modelos_registrados_sem_chronos_aceitam_a_mesma_assinatura():
    y = serie(fim="2020-09-01", ruido=0.005)
    fut = futuro(y, 3)
    for nome in ["Ingênuo sazonal", "Ingênuo com crescimento", "SARIMA airline", "LightGBM"]:
        fc = models.MODELS[nome](y, fut)
        assert list(fc["mean"].index) == list(fut), nome


def test_sarimax_auto_sem_nenhum_ajuste_falha_com_mensagem_clara(monkeypatch):
    class Falha:
        def __init__(self, *a, **k):
            pass

        def fit(self, *a, **k):
            raise np.linalg.LinAlgError("matriz singular")

    monkeypatch.setattr(models, "SARIMAX", Falha)
    y = serie(fim="2020-09-01")
    with pytest.raises(RuntimeError, match="SARIMAX"):
        models.sarimax_auto(y, futuro(y, 3))


def test_sarimax_auto_sem_nenhum_ajuste_que_converge_falha_com_mensagem_clara(monkeypatch):
    # Ajuste que roda, mas não converge, fica fora da grade: se nenhum converge, o erro diz isso.
    class NaoConverge:
        def __init__(self, *a, **k):
            pass

        def fit(self, *a, **k):
            return SimpleNamespace(aic=0.0, mle_retvals={"converged": False})

    monkeypatch.setattr(models, "SARIMAX", NaoConverge)
    y = serie(fim="2020-09-01")
    with pytest.raises(RuntimeError, match="convergence"):
        models.sarimax_auto(y, futuro(y, 3))

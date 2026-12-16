"""Testes de src/prepare.py com arquivos sintéticos, criados aqui (nenhum dado do ONS)."""
import numpy as np
import pandas as pd
import pytest

import prepare

SUBS = ["N", "NE", "S", "SE"]


def mensal(meses, valor=lambda m, s: 100.0 * (SUBS.index(s) + 1)):
    """CARGA_MENSAL sintético: uma linha por subsistema e mês, datada no último dia do mês."""
    rows = []
    for m in pd.to_datetime(meses):
        fim = m + pd.offsets.MonthEnd(0)
        for s in SUBS:
            rows.append({"id_subsistema": s, "din_instante": fim, "val_cargaenergiamwmed": valor(m, s)})
    return pd.DataFrame(rows)


def horario(inicio, fim, valor=lambda t, s: 10.0):
    """CURVA_CARGA sintética: uma linha por subsistema e hora, de inicio até antes de fim."""
    horas = pd.date_range(inicio, fim, freq="h", inclusive="left")
    return pd.DataFrame([{"id_subsistema": s, "din_instante": t, "val_cargaenergiahomwmed": valor(t, s)}
                         for t in horas for s in SUBS])


@pytest.fixture
def pastas(tmp_path, monkeypatch):
    raw, processed = tmp_path / "raw", tmp_path / "processed"
    raw.mkdir()
    monkeypatch.setattr(prepare, "RAW", raw)
    monkeypatch.setattr(prepare, "PROCESSED", processed)
    return raw, processed


# ---------- monthly_load ----------

def test_mensal_soma_os_quatro_subsistemas_e_data_no_primeiro_dia(pastas):
    raw, _ = pastas
    mensal(["2024-01-01", "2024-02-01"]).to_parquet(raw / "CARGA_MENSAL.parquet")
    s = prepare.monthly_load()
    assert list(s.index) == [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01")]
    assert s.tolist() == [1000.0, 1000.0]  # 100 + 200 + 300 + 400


def test_mensal_com_zero_em_um_subsistema_vira_nao_publicado(pastas):
    raw, _ = pastas
    zero_em_fev = lambda m, s: 0.0 if (m.month == 2 and s == "S") else 50.0
    mensal(["2024-01-01", "2024-02-01", "2024-03-01"], zero_em_fev).to_parquet(raw / "CARGA_MENSAL.parquet")
    s = prepare.monthly_load()
    assert s["2024-01-01"] == 200.0
    assert np.isnan(s["2024-02-01"])
    assert s["2024-03-01"] == 200.0


def test_mensal_sem_um_subsistema_falha(pastas):
    raw, _ = pastas
    df = mensal(["2024-01-01", "2024-02-01"])
    df = df[~((df.din_instante.dt.month == 2) & (df.id_subsistema == "N"))]
    df.to_parquet(raw / "CARGA_MENSAL.parquet")
    with pytest.raises(ValueError, match="four subsystems"):
        prepare.monthly_load()


def test_mensal_com_texto_no_valor_falha(pastas):
    raw, _ = pastas
    df = mensal(["2024-01-01"])
    df["val_cargaenergiamwmed"] = df["val_cargaenergiamwmed"].astype(str)
    df.loc[0, "val_cargaenergiamwmed"] = "n/d"
    df.to_parquet(raw / "CARGA_MENSAL.parquet")
    with pytest.raises(ValueError):
        prepare.monthly_load()


# ---------- hourly_load ----------

def test_horario_media_do_mes_soma_os_subsistemas(pastas):
    raw, _ = pastas
    horario("2024-01-01", "2024-03-01").to_parquet(raw / "CURVA_CARGA_2024.parquet")
    s = prepare.hourly_load()
    assert s["2024-01-01"] == pytest.approx(40.0)
    assert s["2024-02-01"] == pytest.approx(40.0)


def test_horario_aceita_ate_seis_horas_faltando_e_nao_sete(pastas):
    raw, _ = pastas
    df = horario("2024-01-01", "2024-03-01")
    t = pd.to_datetime(df.din_instante)
    jan6 = t.isin(pd.date_range("2024-01-10", periods=6, freq="h"))
    fev7 = t.isin(pd.date_range("2024-02-10", periods=7, freq="h"))
    df[~(jan6 | fev7)].to_parquet(raw / "CURVA_CARGA_2024.parquet")
    s = prepare.hourly_load()
    assert s["2024-01-01"] == pytest.approx(40.0)
    assert np.isnan(s["2024-02-01"])


def test_horario_hora_sem_os_quatro_subsistemas_nao_entra_na_media(pastas):
    raw, _ = pastas
    # Uma hora com valor alto em todos e sem o N: se entrasse, puxaria a média para cima.
    hora = pd.Timestamp("2024-01-15 12:00")
    df = horario("2024-01-01", "2024-02-01", lambda t, s: 1000.0 if t == hora else 10.0)
    df.loc[(df.din_instante == hora) & (df.id_subsistema == "N"), "val_cargaenergiahomwmed"] = np.nan
    df.to_parquet(raw / "CURVA_CARGA_2024.parquet")
    assert prepare.hourly_load()["2024-01-01"] == pytest.approx(40.0)


def test_horario_junta_varios_anos(pastas):
    raw, _ = pastas
    horario("2024-12-01", "2025-01-01").to_parquet(raw / "CURVA_CARGA_2024.parquet")
    horario("2025-01-01", "2025-02-01", lambda t, s: 20.0).to_parquet(raw / "CURVA_CARGA_2025.parquet")
    s = prepare.hourly_load()
    assert s["2024-12-01"] == pytest.approx(40.0)
    assert s["2025-01-01"] == pytest.approx(80.0)


def test_horario_sem_arquivos_falha_com_mensagem(pastas):
    with pytest.raises(FileNotFoundError, match="CURVA_CARGA"):
        prepare.hourly_load()


# ---------- main: série final e nowcast ----------

def test_main_estima_so_os_meses_sem_carga_consolidada(pastas):
    raw, processed = pastas
    meses = pd.date_range("2023-01-01", "2025-12-01", freq="MS")
    # Carga publicada até outubro de 2025; novembro e dezembro ainda com zero.
    publicado = lambda m, s: 0.0 if m >= pd.Timestamp("2025-11-01") else 100.0 + m.year - 2023
    mensal(meses, publicado).to_parquet(raw / "CARGA_MENSAL.parquet")
    # Curva horária: 2024 com 10 por subsistema e 2025 com 11 (10% de crescimento); dezembro incompleto.
    horario("2024-01-01", "2025-12-01", lambda t, s: 10.0 + (t.year - 2024)).to_parquet(raw / "CURVA_CARGA_2024.parquet")
    prepare.main()
    out = pd.read_parquet(processed / "sin_monthly.parquet")
    assert out.index[0] == pd.Timestamp("2023-01-01")
    assert out.index[-1] == pd.Timestamp("2025-11-01")  # dezembro sem carga e sem nowcast sai
    assert np.isnan(out.loc["2025-11-01", "load"])
    # Nowcast = carga de nov/2024 x crescimento da curva horária (44 / 40).
    assert out.loc["2025-11-01", "nowcast"] == pytest.approx(4 * 101.0 * 44 / 40)
    assert out["nowcast"].drop(pd.Timestamp("2025-11-01")).isna().all()


def test_horario_ignora_linhas_fora_dos_quatro_subsistemas(pastas):
    raw, _ = pastas
    # Uma linha a mais por hora (um total do SIN, por exemplo) não pode apagar a curva horária.
    df = horario("2024-01-01", "2024-02-01")
    total = df.groupby("din_instante", as_index=False)["val_cargaenergiahomwmed"].sum().assign(id_subsistema="SIN")
    pd.concat([df, total], ignore_index=True).to_parquet(raw / "CURVA_CARGA_2024.parquet")
    assert prepare.hourly_load()["2024-01-01"] == pytest.approx(40.0)

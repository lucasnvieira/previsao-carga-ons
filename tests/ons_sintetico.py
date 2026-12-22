"""Arquivos sintéticos no formato do ONS, com as irregularidades dos arquivos reais (nenhum dado do ONS).

O que os arquivos reais têm e este módulo repete:
- arquivo mensal: valor em texto, data no último dia do mês, código com espaço no fim ("N ", "S ") e zero nos meses
  que ainda não saíram;
- curva horária: um arquivo por ano, hora que falta como texto vazio ou como zero e o SE com outro nome em 2026.
"""
import pandas as pd

BASE = {"N": 8000.0, "NE": 13000.0, "S": 13000.0, "SE": 45000.0}
NOMES = {"N": "NORTE", "NE": "NORDESTE", "S": "SUL", "SE": "SUDESTE"}


def carga(t, s):
    """Cada subsistema tem um tamanho, cresce de um mês para o outro e tem a hora de pico num horário diferente."""
    pico = {"N": 22, "NE": 20, "S": 11, "SE": 15}[s]
    return BASE[s] * (1 + 0.004 * t.month + 0.02 * (t.year - 2024)) * (1.1 if t.hour == pico else 1.0)


def grava(raw):
    """Escreve CARGA_MENSAL (2024 a 2026) e CURVA_CARGA (2025 e 2026) em raw."""
    raw.mkdir(parents=True, exist_ok=True)
    linhas = []
    for mes in pd.date_range("2024-01-01", "2026-12-01", freq="MS"):
        for s in BASE:
            valor = 0.0 if mes > pd.Timestamp("2026-09-01") else carga(mes, s) * 1.03
            linhas.append({"id_subsistema": s.ljust(2), "nom_subsistema": NOMES[s],
                           "din_instante": mes + pd.offsets.MonthEnd(0), "val_cargaenergiamwmed": str(valor)})
    pd.DataFrame(linhas).to_parquet(raw / "CARGA_MENSAL.parquet")

    sem_hora = pd.Timestamp("2025-10-19 00:00")  # hora que o horário de verão pulava
    for ano, fim in ((2025, "2026-01-01"), (2026, "2026-12-11")):
        horas = pd.date_range(f"{ano}-01-01", fim, freq="h", inclusive="left")
        linhas = []
        for t in horas:
            for s in BASE:
                valor = str(carga(t, s))
                if t == sem_hora:
                    valor = "0" if s == "S" else ""
                linhas.append({"id_subsistema": s, "nom_subsistema": "SUDESTE/CENTRO-OESTE" if s == "SE" and ano == 2026 else NOMES[s],
                               "din_instante": t, "val_cargaenergiahomwmed": valor})
        pd.DataFrame(linhas).to_parquet(raw / f"CURVA_CARGA_{ano}.parquet")

"""Testes da camada Gold (dbt e DuckDB) com dados sintéticos, sem rede.

Um teste que sempre passa não prova nada: além de conferir o projeto certo, cada caso de ERROS recoloca um erro no
código e exige que o `dbt build` falhe na validação esperada. Os erros são os que já apareceram neste projeto ou
nas respostas do TIAGO (analysis/tiago.md).

Rodar: pip install -r requirements-dbt.txt && python -m pytest -q tests/test_dbt_gold.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

import config
import prepare
from ons_sintetico import grava

duckdb = pytest.importorskip("duckdb")
ROOT = Path(__file__).resolve().parents[1]
GOLD, SILVER, STAGING = "models/gold/", "models/silver/", "models/staging/"

# nome: (arquivo, trecho certo, trecho errado, validação que precisa falhar)
ERROS = {
    "SIN como média dos subsistemas (TIAGO, pergunta 1)": (
        GOLD + "sin_monthly_load.sql", "sum(load_mwmed) ", "avg(load_mwmed) ", "sin_adds_subsystems"),
    "ano como soma dos meses (TIAGO, pergunta 4)": (
        GOLD + "sin_annual_load.sql", "sum(energy_mwh) / sum(hours) ", "sum(load_mwmed) ", "year_is_weighted_by_hours"),
    "ano como média simples dos meses": (
        GOLD + "sin_annual_load.sql", "sum(energy_mwh) / sum(hours) ", "avg(load_mwmed) ", "year_is_weighted_by_hours"),
    "maior subsistema no lugar da soma na hora (TIAGO, pergunta 3)": (
        GOLD + "sin_hourly_load.sql", "sum(load_mw)", "max(load_mw)", "assert_hourly_matches_source"),
    "mês não publicado vira carga zero": (
        SILVER + "monthly_load.sql", "CASE WHEN is_published THEN load_mwmed END", "load_mwmed", "assert_unpublished_is_empty"),
    "energia com 730 horas em todo mês (TIAGO, pergunta 2)": (
        GOLD + "subsystem_monthly_load.sql", "THEN m.load_mwmed * day(last_day(m.month_start)) * 24 END",
        "THEN m.load_mwmed * 730 END", "assert_energy_is_load_times_hours"),
    "código com espaço no fim": (
        STAGING + "stg_monthly_load.sql", "trim(id_subsistema)", "id_subsistema", "relationships_monthly_load"),
    "filtro pelo nome perde o Sudeste de 2026": (
        STAGING + "stg_hourly_load.sql", "FROM {{ source('ons', 'hourly') }}",
        "FROM {{ source('ons', 'hourly') }} WHERE nom_subsistema IN ('NORTE', 'NORDESTE', 'SUL', 'SUDESTE')",
        "assert_hourly_matches_source"),
    "hora incompleta entra no SIN": (
        GOLD + "subsystem_hourly_load.sql", "= 4", ">= 3", "hours_without_the_four_subsystems"),
    "projeção oficial digitada errada": (
        GOLD + "official_projection_monthly.sql", "91144", "91414", "assert_projection_months_give_the_year"),
    "linha repetida no arquivo mensal": (
        STAGING + "stg_monthly_load.sql", "FROM {{ source('ons', 'monthly') }}",
        "FROM (SELECT * FROM {{ source('ons', 'monthly') }} UNION ALL SELECT * FROM {{ source('ons', 'monthly') }} "
        "WHERE din_instante < '2024-02-01')", "unique_combination_monthly_load"),
    "coluna renomeada sem aviso": (
        GOLD + "sin_hourly_load.sql", "AS load_mw", "AS carga_mw", "sin_hourly_load"),
    "coluna sem descrição": (
        GOLD + "_gold.yml", 'description: "Calendar year."\n        config: {meta: {aggregation: key}}\n        data_tests:\n          - unique\n          - not_null\n      - name: months_published',
        'description: ""\n        config: {meta: {aggregation: key}}\n        data_tests:\n          - unique\n          - not_null\n      - name: months_published',
        "assert_gold_is_documented"),
}


def programa(nome):
    """Acha o dbt ou o mf ao lado do Python em uso ou no PATH."""
    achado = shutil.which(nome, path=str(Path(sys.executable).parent)) or shutil.which(nome)
    if achado is None:
        pytest.skip(f"{nome} não instalado (pip install -r requirements-dbt.txt)")
    return achado


def constroi(projeto, raw, banco):
    env = dict(os.environ, ONS_RAW=raw.as_posix(), DUCKDB_PATH=banco.as_posix(), DBT_SEND_ANONYMOUS_USAGE_STATS="False")
    return subprocess.run([programa("dbt"), "build", "--profiles-dir", "."], cwd=projeto, env=env,
                          capture_output=True, text=True, timeout=300)


def copia(destino):
    shutil.copytree(ROOT / "dbt", destino, ignore=shutil.ignore_patterns("target", "logs"))
    return destino


@pytest.fixture(scope="module")
def raw(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("ons") / "raw"
    grava(pasta)
    return pasta


@pytest.fixture(scope="module")
def certo(raw, tmp_path_factory):
    """Projeto sem erro, construído uma vez: (pasta do projeto, banco)."""
    pasta = tmp_path_factory.mktemp("certo")
    projeto, banco = copia(pasta / "dbt"), pasta / "warehouse.duckdb"
    feito = constroi(projeto, raw, banco)
    assert feito.returncode == 0, feito.stdout[-3000:]
    return projeto, banco


def consulta(banco, sql):
    with duckdb.connect(str(banco), read_only=True) as con:
        return con.execute(sql).df()


@pytest.mark.parametrize("nome", ERROS)
def test_erro_recolocado_derruba_o_build(nome, raw, tmp_path):
    arquivo, trecho, errado, validacao = ERROS[nome]
    projeto = copia(tmp_path / "dbt")
    alvo = projeto / arquivo
    codigo = alvo.read_text(encoding="utf-8")
    assert codigo.count(trecho) == 1, f"trecho não encontrado uma única vez em {arquivo}"
    alvo.write_text(codigo.replace(trecho, errado), encoding="utf-8")
    feito = constroi(projeto, raw, tmp_path / "warehouse.duckdb")
    assert feito.returncode != 0, "o build passou com o erro dentro"
    execucao = json.loads((projeto / "target" / "run_results.json").read_text(encoding="utf-8"))
    falhas = [r["unique_id"] for r in execucao["results"] if r["status"] in ("fail", "error")]
    assert any(validacao in f for f in falhas), falhas


def test_gold_da_a_mesma_serie_do_prepare(certo, raw, monkeypatch):
    """A previsão usa src/prepare.py. As duas contas do SIN, feitas em separado, têm que dar o mesmo valor."""
    monkeypatch.setattr(prepare, "RAW", raw)
    mensal = prepare.monthly_load().loc[:config.CUTOFF["hourly"]]
    gold = consulta(certo[1], "SELECT month_start, load_mwmed FROM gold.sin_monthly_load ORDER BY 1")
    assert list(pd.to_datetime(gold.month_start)) == list(mensal.index)
    assert gold.load_mwmed.to_numpy() == pytest.approx(mensal.to_numpy(), nan_ok=True)
    horario = prepare.hourly_load().loc[:config.CUTOFF["hourly"]]
    gold = consulta(certo[1], "SELECT date_trunc('month', hour_start) AS m, avg(load_mw) AS v FROM gold.sin_hourly_load GROUP BY 1 ORDER BY 1")
    assert gold.v.to_numpy() == pytest.approx(horario.to_numpy())


def test_corte_e_projecao_iguais_aos_do_config(certo):
    """O corte dos dados e a projeção oficial estão escritos no dbt e em src/config.py: não podem divergir."""
    projeto = (ROOT / "dbt" / "dbt_project.yml").read_text(encoding="utf-8")
    corte = dict(re.findall(r'(load_until|hourly_until): "(\d{4}-\d{2})-01"', projeto))
    assert corte == {"load_until": config.CUTOFF["load"], "hourly_until": config.CUTOFF["hourly"]}
    meses = consulta(certo[1], "SELECT projected_load_mwmed AS v FROM gold.official_projection_monthly ORDER BY month_start").v
    assert meses.tolist() == config.OFFICIAL["monthly_2026"] + config.OFFICIAL["monthly_2027"]
    anos = consulta(certo[1], "SELECT * FROM gold.official_projection_annual")
    assert dict(zip(anos.projection_year, anos.projected_load_mwmed)) == config.OFFICIAL["annual"]


def metrica(certo, tmp_path, *argumentos):
    projeto, banco = certo
    saida = tmp_path / "resultado.csv"
    env = dict(os.environ, DUCKDB_PATH=banco.as_posix(), DBT_PROFILES_DIR=str(projeto), DBT_SEND_ANONYMOUS_USAGE_STATS="False")
    feito = subprocess.run([programa("mf"), "query", *argumentos, "--csv", str(saida), "--decimals", "6"],
                           cwd=projeto, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    assert saida.exists(), feito.stdout[-2000:] + feito.stderr[-2000:]
    return pd.read_csv(saida)


@pytest.mark.parametrize("subsistemas", [["N", "NE", "S", "SE"], ["SE"], ["N", "NE"]])
def test_metrica_soma_subsistemas_e_faz_media_no_tempo(certo, tmp_path, subsistemas):
    """Janeiro a março de 2026: soma dentro do mês, média entre os meses pelo número de horas."""
    codigos = ", ".join(f"'{s}'" for s in subsistemas)
    esperado = consulta(certo[1], f"""
        SELECT sum(v * h) / sum(h) AS v FROM (
            SELECT month_start, sum(load_mwmed) AS v, max(hours) AS h FROM gold.subsystem_monthly_load
            WHERE subsystem_id IN ({codigos}) AND month_start BETWEEN '2026-01-01' AND '2026-03-01' GROUP BY 1)""").v[0]
    achado = metrica(certo, tmp_path, "--metrics", "load_mwmed", "--start-time", "2026-01-01", "--end-time", "2026-03-31",
                     "--where", f"{{{{ Dimension('load_month__subsystem_id') }}}} IN ({codigos})")
    assert achado.load_mwmed[0] == pytest.approx(esperado, abs=1e-3)


def test_crescimento_fica_vazio_com_ano_incompleto(certo, tmp_path):
    """2026 tem 9 meses publicados: comparar com os 12 de 2025 daria um número sem sentido."""
    achado = metrica(certo, tmp_path, "--metrics", "load_growth", "--group-by", "metric_time__year")
    por_ano = dict(zip(achado.metric_time__year.str[:4], achado.load_growth))
    assert por_ano["2025"] > 0
    assert pd.isna(por_ano["2026"])


def test_periodo_da_curva_horaria_inclui_o_ultimo_dia(certo, tmp_path):
    """Com o fim em 30/11, as 24 horas do dia 30 entram. Por hora, o MetricFlow pararia à meia-noite."""
    esperado = consulta(certo[1], """SELECT avg(load_mw) AS v FROM gold.sin_hourly_load
        WHERE hour_start >= '2026-11-29' AND hour_start < '2026-12-01'""").v[0]
    achado = metrica(certo, tmp_path, "--metrics", "curve_load_mw", "--start-time", "2026-11-29", "--end-time", "2026-11-30")
    assert achado.curve_load_mw[0] == pytest.approx(esperado, abs=1e-3)

"""Write the numbers used by the report and the README.

Inputs:  data/processed/*.parquet
Outputs: app/data.js (aggregates for the charts) and analysis/numbers.md (every number in the text)
Usage:   python src/build_report.py
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import norm

from config import ANALYSIS, APP, OFFICIAL, PROCESSED, STEP_FIRST_VERSION, TARGET, TARGET_YEAR, hour_weighted_by, hour_weighted_mean

MAIN_MODEL, MAIN_VARIANT = "Média de 4 modelos", "com_nowcast"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
MESES_LONGOS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
                "outubro", "novembro", "dezembro"]


def meses(index: pd.DatetimeIndex, longos: bool = False) -> str:
    """Consecutive months of one year as text: "dez", "out e nov", "jan a set"."""
    nomes = [(MESES_LONGOS if longos else MESES)[t.month - 1] for t in index]
    return " e ".join(nomes) if len(nomes) <= 2 else f"{nomes[0]} a {nomes[-1]}"


def official_months(year: int, n: int = 12) -> pd.Series:
    return pd.Series(OFFICIAL[f"monthly_{year}"][:n], index=pd.date_range(f"{year}-01-01", periods=n, freq="MS"))


def empirical_checks(ens: pd.DataFrame, annual: pd.DataFrame, needed: float) -> dict:
    """Checks of the main forecast that do not assume normal errors.

    ens: backtest rows of the main model (origin, month, forecast, actual). annual: forecast and actual
    of the year after each origin, indexed by that year. needed: log distance from forecast to target.
    """
    # Years in which the load beat the forecast by at least what is missing to reach the target.
    e_year = np.log(annual.actual / annual.forecast)
    # Coverage of the 80% monthly band when each origin is judged by the errors of the other ones.
    h = (ens.month.dt.year - ens.origin.dt.year) * 12 + ens.month.dt.month - ens.origin.dt.month
    e = ens.assign(h=h, e=np.log(ens.actual / ens.forecast)).pivot(index="origin", columns="h", values="e")
    inside = pd.DataFrame({o: e.loc[o].abs() <= norm.ppf(0.9) * np.sqrt((e.drop(o) ** 2).mean()) for o in e.index}).T
    return {"years_above": [int(y) for y in e_year.index[e_year >= needed]], "years": len(e_year),
            "coverage": inside.to_numpy().mean(), "worst_origin": inside.sum(axis=1).idxmin(),
            "worst_inside": int(inside.sum(axis=1).min()), "horizon": e.shape[1]}


def empirical_lines(emp: dict, needed: float) -> list:
    """The checks above as lines of analysis/numbers.md."""
    n, total, first = len(emp["years_above"]), emp["years"], emp["worst_origin"]
    gap = f"{np.expm1(needed) * 100:.2f}".replace(".", ",")
    return [
        f"- Anos do backtest em que a carga superou a previsão da {MAIN_MODEL} em pelo menos {gap}%, a margem até a meta: "
        f"{n} de {total}, ou {n / total * 100:.0f}% ({', '.join(map(str, emp['years_above']))}).",
        f"- Cobertura da faixa mensal de 80% da {MAIN_MODEL}, com cada origem julgada pelos erros das outras: "
        f"{emp['coverage'] * 100:.0f}% dos meses. Pior origem: {first:%m/%Y}, com {emp['worst_inside']} de {emp['horizon']} meses dentro.",
    ]


def main() -> None:
    # Every mean over several months weighs each month by its hours, as ONS does: with that, the
    # official monthly values give back the official annual numbers.
    for year in (2026, 2027):
        assert abs(hour_weighted_mean(official_months(year)) - OFFICIAL["annual"][year]) < 1, year
    df = pd.read_parquet(PROCESSED / "sin_monthly.parquet")
    bt = pd.read_parquet(PROCESSED / "backtest.parquet")
    fc = pd.read_parquet(PROCESSED / "forecast.parquet")
    fs = pd.read_parquet(PROCESSED / "forecast_summary.parquet")
    errs = pd.read_parquet(PROCESSED / "backtest_summary.parquet")
    from forecast import ensemble_rows
    bt = pd.concat([bt, ensemble_rows(bt)])

    main_fc = fc[(fc.variant == MAIN_VARIANT) & (fc.model == MAIN_MODEL)].set_index("month")["forecast"]
    # Monthly band: spread of the ensemble's backtest log errors at each horizon (1 to 15 months).
    ens = bt[bt.model == MAIN_MODEL].copy()
    ens["h"] = (ens.month.dt.year - ens.origin.dt.year) * 12 + ens.month.dt.month - ens.origin.dt.month
    sd_h = ens.assign(e=np.log(ens.actual / ens.forecast)).groupby("h")["e"].apply(lambda e: np.sqrt((e ** 2).mean()))
    z = norm.ppf(0.9)
    band = []
    for i, (t, v) in enumerate(main_fc.items(), start=1):
        s = sd_h.loc[min(i, sd_h.index.max())]
        band.append({"m": f"{t:%Y-%m}", "p50": round(v), "p10": round(v * np.exp(-z * s)), "p90": round(v * np.exp(z * s))})

    main_row = fs[(fs.variant == MAIN_VARIANT) & (fs.model == MAIN_MODEL)].iloc[0]
    cons_row = fs[(fs.variant == "consolidado") & (fs.model == MAIN_MODEL)].iloc[0]
    sens = fs[fs.variant.str.startswith("degrau")].set_index("variant")
    load = df["load"].dropna()
    nowcast = df["nowcast"].dropna()
    y2026 = pd.concat([load.loc["2026"], nowcast, main_fc.loc["2026"]])
    est_2026 = hour_weighted_mean(y2026)
    off26 = OFFICIAL["annual"][2026]
    # The months of each kind come from the data (cut in prepare.py), so the text follows the cutoff.
    real26 = load[load.index.year == 2026]
    prev26 = main_fc[main_fc.index.year == 2026]
    real26_off = hour_weighted_mean(official_months(2026, len(real26)))
    real26_mean = hour_weighted_mean(real26)
    plural = lambda n: "s" if n > 1 else ""
    partes_2026 = [f"{meses(real26.index)} realizado{plural(len(real26))}"]
    if len(nowcast):
        partes_2026.append(f"{meses(nowcast.index)} pelo nowcast")
    if len(prev26):
        partes_2026.append(f"{meses(prev26.index)} previsto{plural(len(prev26))}")
    anos_base = sorted({t.year - 1 for t in nowcast.index})
    base_nowcast = f"de {anos_base[0]}" if len(anos_base) == 1 else "do ano anterior"
    from backtest import ORIGINS
    step, step_se = float(main_row.step), float(main_row.step_se)
    lag = df.shift(12)
    nc_err = ((lag["load"] * df["hourly"] / lag["hourly"]) / df["load"] - 1).dropna() * 100
    gap = ((1 - df["hourly"] / df["load"]) * 100).loc["2025":].dropna()

    # Backtest: annual error of each target year for the chart.
    nxt = bt[(bt.month.dt.year == bt.origin.dt.year + 1)]
    annual = hour_weighted_by(nxt, [nxt.model, nxt.origin.dt.year + 1], ["forecast", "actual"])
    annual["err"] = (annual.forecast / annual.actual - 1) * 100
    by_year = annual.loc[MAIN_MODEL].reset_index().rename(columns={"origin": "year"})
    cov = bt[bt.model == "SARIMA airline"]
    coverage = ((cov.actual >= cov.q10) & (cov.actual <= cov.q90)).mean()
    needed = np.log(TARGET / main_row.annual)
    emp = empirical_checks(ens, annual.loc[MAIN_MODEL], needed)

    models = []
    for name in errs.index:
        r_now = fs[(fs.variant == MAIN_VARIANT) & (fs.model == name)].iloc[0]
        r_con = fs[(fs.variant == "consolidado") & (fs.model == name)].iloc[0]
        models.append({"model": name, "mape": round(errs.loc[name, "mape_mensal"], 2),
                       "rmse": round(errs.loc[name, "erro_anual_rmse"], 2), "bias": round(errs.loc[name, "vies_anual"], 2),
                       "annual": round(r_now.annual), "p": round(r_now.p_above * 100), "p_cons": round(r_con.p_above * 100)})

    history = [{"m": f"{t:%Y-%m}", "v": round(v)} for t, v in load.loc["2015":].items()]
    data = {
        "target": TARGET, "targetYear": TARGET_YEAR,
        "history": history,
        "nowcast": [{"m": f"{t:%Y-%m}", "v": round(v)} for t, v in nowcast.items()],
        "forecast": band,
        "official": [{"m": f"{y}-{i + 1:02d}", "v": v} for y in (2026, 2027)
                     for i, v in enumerate(OFFICIAL[f"monthly_{y}"])],
        "models": models,
        "backtestYears": [{"year": int(r.year), "forecast": round(r.forecast), "actual": round(r.actual), "err": round(r.err, 2)}
                          for r in by_year.itertuples()],
        "annualHistory": [{"year": int(y), "v": round(v)} for y, v in load.groupby(load.index.year).apply(hour_weighted_mean).items() if y >= 2015 and y <= 2025],
    }
    APP.mkdir(exist_ok=True)
    (APP / "data.js").write_text("// Generated by src/build_report.py. Monthly aggregates of public ONS data (CC-BY).\n"
                                 f"window.CARGA = {json.dumps(data, ensure_ascii=False, separators=(',', ':'))};\n", encoding="utf-8")

    p = lambda v: f"{v * 100:.0f}%"
    mw = lambda v: f"{v:,.0f}".replace(",", ".")
    pct = lambda v, d=1: f"{v:.{d}f}".replace(".", ",")
    lines = [
        "# Números do relatório",
        "",
        "Gerado por `src/build_report.py`. Todo número citado no README e na página sai daqui.",
        "",
        "## Dados",
        f"- Série mensal consolidada do SIN: {load.index[0]:%m/%Y} a {load.index[-1]:%m/%Y} ({len(load)} meses).",
        f"- Nowcast pela curva horária: " + ", ".join(f"{t:%m/%Y} = {mw(v)} MWmed" for t, v in nowcast.items()) + ".",
        f"- Crescimento na curva horária sobre o mesmo mês {base_nowcast}: " + ", ".join(
            f"{t:%m/%Y} {pct((df.loc[t, 'hourly'] / df.loc[t - pd.DateOffset(months=12), 'hourly'] - 1) * 100)}%" for t in nowcast.index) + ".",
        f"- Erro da estimativa pela curva horária nos meses comparáveis ({nc_err.index[0]:%m/%Y} a {nc_err.index[-1]:%m/%Y}, {len(nc_err)} meses): média {pct(nc_err.mean())}%, desvio {pct(nc_err.std())} p.p.",
        f"- Diferença da curva horária para a carga mensal em 2025 e 2026: até {pct(gap.max())}% abaixo.",
        f"- Maio de 2023 sobre maio de 2022 (carga mensal): {pct((load['2023-05-01'] / load['2022-05-01'] - 1) * 100)}%; abril: {pct((load['2023-04-01'] / load['2022-04-01'] - 1) * 100)}%.",
        f"- Degrau da inclusão da MMGD (abril de 2023): {pct(step * 100)}% (erro padrão {pct(step_se * 100)} p.p.), com o ajuste levado até convergir.",
        f"- Médias de vários meses (anos, {meses(real26.index)}) ponderadas pelas horas de cada mês, como na projeção oficial: "
        f"com os meses oficiais, dá {mw(hour_weighted_mean(official_months(2026)))} MWmed em 2026 e "
        f"{mw(hour_weighted_mean(official_months(2027)))} em 2027 (média simples: "
        f"{mw(official_months(2026).mean())} e {mw(official_months(2027).mean())}).",
        "",
        "## Meta e 2026",
        f"- Projeção oficial para {TARGET_YEAR} ({OFFICIAL['source']}): {mw(TARGET)} MWmed.",
        f"- Projeção oficial para 2026: {mw(off26)} MWmed. Média oficial de {meses(real26.index)} de 2026: {mw(real26_off)}; realizado: {mw(real26_mean)} ({pct((real26_mean / real26_off - 1) * 100)}%).",
        f"- 2026 estimado ({', '.join(partes_2026)}): {mw(est_2026)} MWmed.",
        f"- Crescimento implícito na meta sobre o 2026 estimado: {pct((TARGET / est_2026 - 1) * 100)}%.",
        "",
        f"## Resposta ({MAIN_MODEL}, com nowcast)",
        f"- Carga média prevista para {TARGET_YEAR}: {mw(main_row.annual)} MWmed ({pct((main_row.annual / est_2026 - 1) * 100)}% sobre 2026).",
        f"- Chance de passar de {mw(TARGET)} MWmed: {p(main_row.p_above)}.",
        f"- Faixa de 80% (P10 a P90): {mw(main_row.p10)} a {mw(main_row.p90)} MWmed.",
        f"- Sem o nowcast de {meses(nowcast.index, longos=True)}: {mw(cons_row.annual)} MWmed e chance de {p(cons_row.p_above)}.",
        f"- Degrau da MMGD um erro padrão menor: chance de {p(sens.loc['degrau_menor', 'p_above'])}; maior: {p(sens.loc['degrau_maior', 'p_above'])}.",
        f"- Com o degrau de {pct(STEP_FIRST_VERSION * 100)}% da primeira versão (ajuste parado antes de convergir): "
        f"{mw(sens.loc['degrau_primeira_versao', 'annual'])} MWmed e chance de {p(sens.loc['degrau_primeira_versao', 'p_above'])}.",
        "",
        f"## Backtest (origens em {MESES_LONGOS[ORIGINS[0].month - 1]} de {ORIGINS[0].year} a {ORIGINS[-1].year}, "
        f"{24 - ORIGINS[0].month} meses à frente)",
        "",
        "| Modelo | MAPE mensal | Erro do ano seguinte (RMSE) | Viés anual | 2027 (MWmed) | Chance acima da meta | Sem nowcast |",
        "|---|---|---|---|---|---|---|",
        *[f"| {m['model']} | {pct(m['mape'], 2)}% | {pct(m['rmse'], 2)}% | {pct(m['bias'], 2)}% | {mw(m['annual'])} | {m['p']}% | {m['p_cons']}% |" for m in models],
        "",
        f"- Cobertura do intervalo de 80% do SARIMA airline nos meses do backtest: {p(coverage)}.",
        *empirical_lines(emp, needed),
        f"- Erro do ano seguinte da {MAIN_MODEL}, por ano: " + ", ".join(f"{int(r.year)} {pct(r.err, 2)}%" for r in by_year.itertuples()) + ".",
    ]
    ANALYSIS.mkdir(exist_ok=True)
    (ANALYSIS / "numbers.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

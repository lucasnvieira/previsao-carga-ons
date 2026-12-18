"""Final forecast for 2027 and the chance of passing the official projection.

Inputs:  data/processed/sin_monthly.parquet, data/processed/backtest.parquet
Outputs: data/processed/forecast.parquet (monthly forecasts per model and variant)
         data/processed/forecast_summary.parquet (one row per model and variant)
Usage:   python src/forecast.py

Two variants: "consolidado" uses only the published monthly load (to September 2026 in the
published run, see CUTOFF in config.py), the same setup as the backtest. "com_nowcast" also uses
the next months estimated from the hourly curve, which ONS publishes every day (October and
November 2026 in the published run).
"""
import numpy as np
import pandas as pd
from scipy.stats import norm

from backtest import summary
from config import PROCESSED, STEP_FIRST_VERSION, TARGET, TARGET_YEAR, hour_weighted_mean
from models import MODELS, adjust, airline, estimate_step

ENSEMBLE = ["SARIMA airline", "SARIMAX (melhor AIC)", "Chronos-Bolt", "Chronos-2"]
N_SIM = 5000


def annual_sims(fit, future, n=N_SIM, seed=7) -> np.ndarray:
    """Annual mean (weighted by hours) of the target year in simulated futures of a fitted SARIMAX."""
    from models import calendar
    sims = fit.simulate(len(future), repetitions=n, anchor="end", exog=calendar(future),
                        rng=np.random.default_rng(seed))
    sims = np.exp(np.asarray(sims).reshape(len(future), n))
    mask = np.asarray(future.year == TARGET_YEAR)
    days = np.asarray(future[mask].days_in_month, dtype=float)
    return (sims[mask] * days[:, None]).sum(axis=0) / days.sum()


def main() -> None:
    df = pd.read_parquet(PROCESSED / "sin_monthly.parquet")
    bt = pd.read_parquet(PROCESSED / "backtest.parquet")
    # Backtest annual errors (in log) give each model an honest spread for its 2027 number.
    bt = pd.concat([bt, ensemble_rows(bt)])
    errs = summary(bt)
    y_cons = np.log(df["load"].dropna())
    step, step_se = estimate_step(y_cons)
    variants = {
        "consolidado": y_cons,
        "com_nowcast": np.log(df["load"].fillna(df["nowcast"]).dropna()),

    }
    monthly, rows = [], []
    for variant, y_raw in variants.items():
        y_raw.index.freq = "MS"
        y = adjust(y_raw, step)
        future = pd.date_range(y.index[-1] + pd.DateOffset(months=1), f"{TARGET_YEAR}-12-01", freq="MS")
        fcs = {name: fn(y, future) for name, fn in MODELS.items()}
        fcs["Média de 4 modelos"] = {"mean": np.log(pd.concat([np.exp(fcs[m]["mean"]) for m in ENSEMBLE], axis=1).mean(axis=1))}
        for name, fc in fcs.items():
            level = np.exp(fc["mean"])
            for t, v in level.items():
                monthly.append({"variant": variant, "model": name, "month": t, "forecast": v,
                                **{f"q{int(q * 100)}": np.exp(s.loc[t]) for q, s in fc.get("q", {}).items()}})
            annual = hour_weighted_mean(level[level.index.year == TARGET_YEAR])
            sd = np.log(1 + errs.loc[name, "erro_anual_rmse"] / 100)
            row = {"variant": variant, "model": name, "annual": annual,
                   "p_above": 1 - norm.cdf((np.log(TARGET) - np.log(annual)) / sd),
                   "p10": annual * np.exp(norm.ppf(0.1) * sd), "p90": annual * np.exp(norm.ppf(0.9) * sd)}
            if "fit" in fc:
                sims = annual_sims(fc["fit"], future)
                row.update(p_above_model=(sims >= TARGET).mean(), p10_model=np.quantile(sims, 0.1),
                           p90_model=np.quantile(sims, 0.9))
            rows.append(row)
        print(variant, "done")
    # Sensitivity: the size of the MMGD step is uncertain, so redo the main forecast with the
    # step one standard error lower and higher, and with the step of the first version.
    y_now = variants["com_nowcast"]
    for label, s in (("degrau_menor", step - step_se), ("degrau_maior", step + step_se),
                     ("degrau_primeira_versao", STEP_FIRST_VERSION)):
        y = adjust(y_now, s)
        future = pd.date_range(y.index[-1] + pd.DateOffset(months=1), f"{TARGET_YEAR}-12-01", freq="MS")
        level = pd.concat([np.exp(MODELS[m](y, future)["mean"]) for m in ENSEMBLE], axis=1).mean(axis=1)
        annual = hour_weighted_mean(level[level.index.year == TARGET_YEAR])
        sd = np.log(1 + errs.loc["Média de 4 modelos", "erro_anual_rmse"] / 100)
        rows.append({"variant": label, "model": "Média de 4 modelos", "annual": annual,
                     "p_above": 1 - norm.cdf((np.log(TARGET) - np.log(annual)) / sd)})
    out = pd.DataFrame(rows)
    out["step"], out["step_se"] = step, step_se
    pd.DataFrame(monthly).to_parquet(PROCESSED / "forecast.parquet")
    out.to_parquet(PROCESSED / "forecast_summary.parquet")
    errs.to_parquet(PROCESSED / "backtest_summary.parquet")
    print(errs.round(2).to_string())
    print(out.round(3).to_string())


def ensemble_rows(bt: pd.DataFrame) -> pd.DataFrame:
    """Backtest rows for the simple average of the four best single models."""
    sub = bt[bt.model.isin(ENSEMBLE)]
    ens = sub.groupby(["origin", "month"]).agg(forecast=("forecast", "mean"), actual=("actual", "first")).reset_index()
    return ens.assign(model="Média de 4 modelos")


if __name__ == "__main__":
    main()

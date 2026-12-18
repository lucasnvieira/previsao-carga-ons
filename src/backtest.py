"""Rolling-origin backtest: how each model would have done in past years.

For each origin (September of 2014 to 2024) every model sees only the data up to that month
and forecasts October to December of the following year, the same 15-month horizon as the
real forecast made from September 2026. The decision number is the mean of the next calendar
year, so that is the main error measure.

Inputs:  data/processed/sin_monthly.parquet
Outputs: data/processed/backtest.parquet (one row per model, origin and month)
Usage:   python src/backtest.py [--skip-chronos]
"""
import argparse
import time

import numpy as np
import pandas as pd

from config import PROCESSED, hour_weighted_by
from models import MODELS, adjust, estimate_step

# September matches the last consolidated month of the published run (CUTOFF in config.py).
# A run with a later cutoff should move the origins with it, as a change of method.
ORIGINS = [pd.Timestamp(f"{y}-09-01") for y in range(2014, 2025)]


def load_series() -> pd.Series:
    df = pd.read_parquet(PROCESSED / "sin_monthly.parquet")
    y = np.log(df["load"].dropna())
    y.index.freq = "MS"
    return y


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-chronos", action="store_true")
    args = parser.parse_args()
    y_raw = load_series()
    # The backtest compares everything on the current definition (with MMGD). The step is a
    # change of definition, not demand, so estimating it on the full sample is not a peek at
    # future demand.
    step, _ = estimate_step(y_raw)
    y = adjust(y_raw, step)
    rows = []
    for origin in ORIGINS:
        train = y.loc[:origin]
        future = pd.date_range(origin + pd.DateOffset(months=1), periods=15, freq="MS")
        for name, fn in MODELS.items():
            if args.skip_chronos and name.startswith("Chronos"):
                continue
            t0 = time.time()
            fc = fn(train, future)
            for t, v in fc["mean"].items():
                rows.append({"model": name, "origin": origin, "month": t, "forecast": np.exp(v),
                             "actual": np.exp(y.loc[t]),
                             **{f"q{int(q * 100)}": np.exp(s.loc[t]) for q, s in fc.get("q", {}).items()}})
            print(f"{origin:%Y-%m} {name:<24} {time.time() - t0:5.1f}s")
    out = pd.DataFrame(rows)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out.to_parquet(PROCESSED / "backtest.parquet")
    print(summary(out).round(2).to_string())


def summary(bt: pd.DataFrame) -> pd.DataFrame:
    """Monthly MAPE over the 15 months and error of the next calendar-year mean."""
    bt = bt.assign(ape=(bt.forecast / bt.actual - 1).abs() * 100, year=bt.month.dt.year)
    nxt = bt[bt.year == bt.origin.dt.year + 1]
    # The year's mean weighs each month by its hours, like the official annual projection.
    annual = hour_weighted_by(nxt, [nxt.model, nxt.origin], ["forecast", "actual"])
    annual["err"] = (annual.forecast / annual.actual - 1) * 100
    g = annual.groupby("model")["err"]
    return pd.DataFrame({
        "mape_mensal": bt.groupby("model")["ape"].mean(),
        "erro_anual_medio_abs": g.apply(lambda e: e.abs().mean()),
        "erro_anual_rmse": g.apply(lambda e: np.sqrt((e ** 2).mean())),
        "vies_anual": g.mean(),
    }).sort_values("erro_anual_rmse")


if __name__ == "__main__":
    main()

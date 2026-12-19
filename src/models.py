"""Forecasting models for the monthly SIN load.

Every model takes the training series (log of MWmed, already on the post-2023 definition)
and the months to forecast, and returns the forecast on the same log scale. Some models also
return quantiles. Keeping one signature makes the backtest and the final forecast share code.
"""
import warnings

import holidays
import lightgbm as lgb
import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from config import MMGD_BREAK

# statsmodels stops at 50 iterations by default, often before converging; with this the fits finish.
MAXITER = 1000

warnings.filterwarnings("ignore")  # statsmodels convergence chatter; fits are checked by the backtest
QUANTILES = [0.1, 0.5, 0.9]
BR_HOLIDAYS = holidays.Brazil(years=range(2000, 2032))


# ---------- calendar and interventions ----------

def calendar(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Exogenous columns known in advance for any month."""
    rows = []
    for m in index:
        days = pd.date_range(m, m + pd.offsets.MonthEnd(0), freq="D")
        workdays = sum(d.weekday() < 5 and d not in BR_HOLIDAYS for d in days)
        rows.append({"workdays": workdays / len(days)})
    out = pd.DataFrame(rows, index=index)
    # Covid lockdowns: April to June 2020.
    out["covid"] = ((index >= "2020-04-01") & (index <= "2020-06-01")).astype(float)
    return out


def mmgd_step(index: pd.DatetimeIndex) -> pd.Series:
    """Share of each month already on the new definition (MMGD included from 29/04/2023)."""
    brk = pd.Timestamp(MMGD_BREAK)
    share = []
    for m in index:
        end = m + pd.offsets.MonthEnd(0)
        if end < brk:
            share.append(0.0)
        elif m >= brk:
            share.append(1.0)
        else:
            share.append(((end - brk).days + 1) / m.days_in_month)
    return pd.Series(share, index=index, name="mmgd")


def estimate_step(y: pd.Series) -> tuple[float, float]:
    """Level shift (log) caused by adding MMGD to the load, and its standard error.

    Estimated on year-over-year growth: for the twelve months after the break, the current month
    includes MMGD and the same month of last year does not, so growth jumps by the size of the
    shift. An ARMA(1,1) with a seasonal MA term absorbs the usual noise in growth.
    """
    cal = calendar(y.index)
    step = mmgd_step(y.index)
    x = pd.DataFrame({"mmgd": step - step.shift(12),
                      "covid": cal["covid"] - cal["covid"].shift(12),
                      "workdays": cal["workdays"] - cal["workdays"].shift(12)})
    data = pd.concat([(y - y.shift(12)).rename("growth"), x], axis=1).dropna()
    model = SARIMAX(data["growth"], exog=data[x.columns], order=(1, 0, 1),
                    seasonal_order=(0, 0, 1, 12), trend="c")
    # The likelihood is flat around the step, and the default fit (50 L-BFGS iterations) stops
    # before the optimum, at a value that changes from machine to machine (3.9% in the first
    # version, 3.6% on another computer). Nelder-Mead run to the end, then BFGS from there, reaches
    # the same optimum from any starting point.
    fit = model.fit(disp=False, method="nm", maxiter=5000)
    fit = model.fit(start_params=fit.params, disp=False, method="bfgs", maxiter=1000)
    if not fit.mle_retvals["converged"]:
        raise RuntimeError("the MMGD step fit did not converge")
    return float(fit.params["mmgd"]), float(fit.bse["mmgd"])


def adjust(y: pd.Series, step: float) -> pd.Series:
    """Put the whole history on the current definition by lifting the months before the break."""
    return y + step * (1 - mmgd_step(y.index))


# ---------- models ----------

def seasonal_naive(y: pd.Series, future: pd.DatetimeIndex) -> dict:
    """Same month of the last observed year."""
    last = {m.month: v for m, v in y.iloc[-12:].items()}
    return {"mean": pd.Series([last[m.month] for m in future], index=future)}


def naive_growth(y: pd.Series, future: pd.DatetimeIndex) -> dict:
    """Same month of last year plus the growth of the last 12 months, compounded."""
    growth = y.iloc[-12:].mean() - y.iloc[-24:-12].mean()
    last = {m.month: v for m, v in y.iloc[-12:].items()}
    steps = [((m.year - y.index[-1].year) * 12 + m.month - y.index[-1].month - 1) // 12 + 1 for m in future]
    return {"mean": pd.Series([last[m.month] + growth * k for m, k in zip(future, steps)], index=future)}


def _sarimax(y, future, order, seasonal, quantiles=True):
    fit = SARIMAX(y, exog=calendar(y.index), order=order, seasonal_order=seasonal).fit(disp=False, maxiter=MAXITER)
    fc = fit.get_forecast(len(future), exog=calendar(future))
    out = {"mean": pd.Series(fc.predicted_mean.values, index=future), "fit": fit}
    if quantiles:
        sd = np.sqrt(fc.var_pred_mean.values)
        out["q"] = {q: out["mean"] + sd * _z(q) for q in QUANTILES}
    return out


def _z(q):
    from scipy.stats import norm
    return norm.ppf(q)


def airline(y: pd.Series, future: pd.DatetimeIndex) -> dict:
    """SARIMA(0,1,1)(0,1,1)12 with calendar regressors: the classic benchmark for monthly data."""
    return _sarimax(y, future, (0, 1, 1), (0, 1, 1, 12))


def sarimax_auto(y: pd.Series, future: pd.DatetimeIndex) -> dict:
    """Best SARIMAX by AIC over a small grid, with working days and the covid dummy."""
    x = calendar(y.index)
    best = None
    for p in range(3):
        for q in range(3):
            for P in range(2):
                for Q in range(2):
                    try:
                        fit = SARIMAX(y, exog=x, order=(p, 1, q), seasonal_order=(P, 1, Q, 12)).fit(disp=False, maxiter=MAXITER)
                    except Exception:
                        continue
                    if not fit.mle_retvals["converged"]:
                        continue  # an unfinished fit has an AIC that depends on the machine
                    if best is None or fit.aic < best[0]:
                        best = (fit.aic, (p, 1, q), (P, 1, Q, 12))
    if best is None:
        raise RuntimeError(f"no SARIMAX order in the grid could be fitted to convergence (training data up to {y.index[-1]:%Y-%m})")
    out = _sarimax(y, future, best[1], best[2])
    out["order"] = (best[1], best[2])
    return out


def _features(z: pd.Series, cal: pd.DataFrame, t: pd.Timestamp) -> list:
    """Features for month t from the year-over-year growth series z (only past values)."""
    lag = lambda k: z.get(t - pd.DateOffset(months=k), np.nan)
    return [lag(1), lag(2), lag(3), lag(6), lag(12), t.month,
            cal.loc[t, "workdays"], cal.loc[t, "covid"]]


def lightgbm(y: pd.Series, future: pd.DatetimeIndex) -> dict:
    """Gradient boosting on year-over-year growth, forecast month by month (recursive).

    Trees cannot extrapolate a trend, so the target is the log growth over the same month of
    the previous year, which is roughly stationary. The level is rebuilt from the forecasts.
    """
    full = y.index.append(future)
    cal = calendar(full)
    cal["workdays"] = cal["workdays"] - cal["workdays"].shift(12)  # change in working days vs last year
    cal["covid"] = cal["covid"] - cal["covid"].shift(12)
    z = (y - y.shift(12)).dropna()
    rows = [(t, _features(z, cal, t), v) for t, v in z.items()]
    rows = [r for r in rows if not np.isnan(r[1][:5]).any()]
    X = np.array([r[1] for r in rows])
    target = np.array([r[2] for r in rows])
    model = lgb.LGBMRegressor(n_estimators=400, learning_rate=0.03, num_leaves=7, min_child_samples=10,
                              subsample=0.8, subsample_freq=1, colsample_bytree=0.9, random_state=42, verbose=-1)
    model.fit(X, target)
    level = y.copy()
    for t in future:
        g = float(model.predict(np.array([_features(z, cal, t)]))[0])
        z.loc[t] = g
        level.loc[t] = level.loc[t - pd.DateOffset(months=12)] + g
    return {"mean": level.loc[future]}


_CHRONOS = {}
# Model weights of the published run (Hugging Face commits), so a new upload does not change results.
CHRONOS_REVISIONS = {"amazon/chronos-bolt-base": "64e60f42d25e2774fb7b95e1f6ea8d9999d6dcd3",
                     "amazon/chronos-2": "915ec4364a8c2ad819c5cbfaf17fb092943969b0"}


def chronos(y: pd.Series, future: pd.DatetimeIndex, name: str = "amazon/chronos-bolt-base") -> dict:
    """Zero-shot foundation model: no training, it reads the history and returns quantiles."""
    import torch
    from chronos import BaseChronosPipeline

    if name not in _CHRONOS:
        _CHRONOS[name] = BaseChronosPipeline.from_pretrained(name, revision=CHRONOS_REVISIONS[name], device_map="cpu",
                                                             torch_dtype=torch.float32)
    pipe = _CHRONOS[name]
    context = torch.tensor(np.exp(y.values), dtype=torch.float32)
    if "chronos-2" in name:
        context = context.reshape(1, 1, -1)  # Chronos-2 takes (series, variates, time)
    q, _ = pipe.predict_quantiles(context, prediction_length=len(future), quantile_levels=QUANTILES)
    q = np.log(np.asarray(q[0]).reshape(len(future), len(QUANTILES)))
    out = {"q": {lv: pd.Series(q[:, i], index=future) for i, lv in enumerate(QUANTILES)}}
    out["mean"] = out["q"][0.5]
    return out


MODELS = {
    "Ingênuo sazonal": seasonal_naive,
    "Ingênuo com crescimento": naive_growth,
    "SARIMA airline": airline,
    "SARIMAX (melhor AIC)": sarimax_auto,
    "LightGBM": lightgbm,
    "Chronos-Bolt": chronos,
    "Chronos-2": lambda y, future: chronos(y, future, "amazon/chronos-2"),
}

"""Build the monthly SIN load series used by every model.

Inputs:  data/raw/CARGA_MENSAL.parquet, data/raw/CURVA_CARGA_<year>.parquet
Outputs: data/processed/sin_monthly.parquet with one row per month:
         load      consolidated monthly load (MWmed), NaN where ONS has not published it yet
         hourly    mean of the hourly curve (MWmed), complete months only
         nowcast   load estimated for unpublished months that the hourly curve already covers
         Months after the cut of the published run (CUTOFF in config.py) are left out, unless
         ONS_CUTOFF=latest.
Usage:   python src/prepare.py
"""
import hashlib
import os

import pandas as pd

from config import CUTOFF, LATEST, PROCESSED, RAW, START

SUBSYSTEMS = {"N", "NE", "S", "SE"}


def monthly_load() -> pd.Series:
    """SIN monthly load: sum of the four subsystems. Zeros mean "not published yet"."""
    df = pd.read_parquet(RAW / "CARGA_MENSAL.parquet")
    df["value"] = pd.to_numeric(df["val_cargaenergiamwmed"], errors="raise")
    # The file dates each month by its last day; use the first day, like the hourly series.
    df["month"] = pd.to_datetime(df["din_instante"]).dt.to_period("M").dt.to_timestamp()
    counts = df.groupby("month")["id_subsistema"].nunique()
    if (counts != len(SUBSYSTEMS)).any():
        raise ValueError(f"months without all four subsystems: {list(counts[counts != 4].index)}")
    sin = df.groupby("month")["value"].sum()
    published = df.groupby("month")["value"].apply(lambda v: (v > 0).all())
    return sin.where(published)


def hourly_load() -> pd.Series:
    """SIN mean load per month from the hourly curve, allowing up to six missing hours."""
    paths = sorted(RAW.glob("CURVA_CARGA_*.parquet"))
    if not paths:
        raise FileNotFoundError(f"No CURVA_CARGA_<year>.parquet files in {RAW}; see src/config.py for the source URLs")
    df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    # Only the four subsystems: an extra row per hour (a SIN total, say) would drop every hour below.
    df = df[df["id_subsistema"].isin(SUBSYSTEMS)].copy()
    df["value"] = pd.to_numeric(df["val_cargaenergiahomwmed"], errors="coerce")
    df["t"] = pd.to_datetime(df["din_instante"])
    hours = df.groupby("t").agg(value=("value", "sum"), n=("value", "count"))
    hours = hours[hours["n"] == len(SUBSYSTEMS)]  # an hour counts only with all four subsystems
    month = hours["value"].resample("MS").agg(["mean", "count"])
    expected = month.index.days_in_month * 24
    # Allow a few missing hours (daylight saving years, gaps in the source), not missing days.
    return month["mean"].where(month["count"] >= expected - 6)


def fingerprint(out: pd.DataFrame) -> str:
    """Short hash of the monthly values kept (rounded), to notice when ONS revises past months."""
    cell = lambda v: "" if pd.isna(v) else f"{v:.2f}"
    text = "\n".join(f"{t:%Y-%m};{cell(r['load'])};{cell(r['hourly'])}" for t, r in out[["load", "hourly"]].iterrows())
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def main() -> None:
    load = monthly_load()
    hourly = hourly_load()
    if not LATEST:
        # Same months as the published run, even after ONS publishes newer ones.
        load, hourly = load.loc[:CUTOFF["load"]], hourly.loc[:CUTOFF["hourly"]]
    out = pd.DataFrame({"load": load, "hourly": hourly}).loc[START:]
    out.index.name = "month"
    # Nowcast: same month of last year (consolidated) times the growth seen in the hourly curve.
    # Both series include MMGD after April 2023, so the year-over-year ratio is comparable.
    lag = out.shift(12)
    out["nowcast"] = (lag["load"] * out["hourly"] / lag["hourly"]).where(out["load"].isna())
    out = out.dropna(how="all", subset=["load", "nowcast"])
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out.to_parquet(PROCESSED / "sin_monthly.parquet")
    last = out["load"].last_valid_index()
    print(f"consolidated load: {out.index[0]:%Y-%m} to {last:%Y-%m} ({out['load'].notna().sum()} months)")
    print("nowcast:", {f"{k:%Y-%m}": round(v) for k, v in out["nowcast"].dropna().items()})
    fp = fingerprint(out)
    if LATEST:
        print(f'ONS_CUTOFF=latest. To repeat this run later, write in CUTOFF (src/config.py): "load": "{last:%Y-%m}", '
              f'"hourly": "{out["hourly"].last_valid_index():%Y-%m}", "fingerprint": "{fp}" and the download date.')
    elif fp != CUTOFF["fingerprint"]:
        msg = (f"the ONS data up to the cutoff differ from the published run (files of {CUTOFF['downloaded']}). "
               "ONS revised past months, so the numbers will not match the published ones.")
        print(("::warning::" if os.environ.get("GITHUB_ACTIONS") == "true" else "WARNING: ") + msg)


if __name__ == "__main__":
    main()

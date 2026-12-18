"""Shared paths, sources and the planning target.

Every number that comes from outside the ONS series (the official projection) is written
here once, with its source, so the scripts never hardcode it twice.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("ONS_DATA_DIR", ROOT / "data")).resolve()
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
ANALYSIS = ROOT / "analysis"
APP = ROOT / "app"

S3 = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset"
# Monthly load ("Carga de Energia Mensal"): consolidated, same definition as the planning studies.
MONTHLY_URL = f"{S3}/carga_energia_me/CARGA_MENSAL.parquet"
# Hourly load curve ("Curva de Carga Horária"): published daily, used only for the newest months.
HOURLY_URL = f"{S3}/curva-carga-ho/CURVA_CARGA_{{year}}.parquet"

# First year used to fit the models. 2001 and 2002 had energy rationing, a different regime.
START = "2003-01-01"
# From 29/04/2023 ONS added the estimated micro and mini distributed generation (MMGD) to the load.
MMGD_BREAK = "2023-04-29"

# Official projection of SIN load (MWmed), 2nd quadrimestral revision of PLAN 2026-2030
# (ONS, EPE and CCEE, "Previsões mensais de energia com MMGD").
OFFICIAL = {
    "source": "2ª Revisão Quadrimestral do PLAN 2026-2030 (ONS, EPE e CCEE)",
    "url": "https://www.ccee.org.br/documents/80415/35709994/2Rev%20PLAN%202026-2030%20%E2%80%93%20Previs%C3%B5es%20mensais%20de%20energia%20com%20MMGD%20(site)_VF.pdf/18f81be2-f445-f531-cfb5-55c34984fb2b",
    "annual": {2026: 84989, 2027: 88785, 2028: 92633, 2029: 97153, 2030: 101946},
    "monthly_2026": [84715, 88414, 88283, 85758, 82344, 80122, 78735, 81580, 85118, 87447, 88998, 88687],
    "monthly_2027": [91144, 93777, 92817, 89452, 86663, 84332, 83891, 85698, 88678, 89811, 89705, 89844],
}
# Data cut of the published run (files downloaded on 18/12/2026): consolidated monthly load up to
# "load" and hourly curve up to "hourly". prepare.py drops later months, so a new download gives the
# published numbers again, and it warns when ONS revised the months it keeps ("fingerprint").
# For a new run, ONS_CUTOFF=latest uses every month in the files and prints the values to write here.
CUTOFF = {"downloaded": "2026-12-18", "load": "2026-09", "hourly": "2026-11", "fingerprint": "9c16d5f0222d"}
LATEST = os.environ.get("ONS_CUTOFF", "").strip().lower() == "latest"

# MMGD step published in the first version (04/12/2026), from a fit that stopped before converging.
# Kept only as a sensitivity of the main forecast.
STEP_FIRST_VERSION = 0.039
TARGET_YEAR = 2027
TARGET = OFFICIAL["annual"][TARGET_YEAR]


def hour_weighted_mean(monthly: pd.Series) -> float:
    """Mean of monthly MWmed values with each month weighted by its hours (index: first day of the month).

    This is how ONS turns months into a year: the monthly values of OFFICIAL give exactly the
    annual 84,989 (2026) and 88,785 (2027) this way, against 85,017 and 88,818 by a simple mean.
    """
    days = np.asarray(monthly.index.days_in_month, dtype=float)
    return float(np.sum(np.asarray(monthly, dtype=float) * days) / days.sum())


def hour_weighted_by(frame: pd.DataFrame, keys: list, columns: list) -> pd.DataFrame:
    """hour_weighted_mean of `columns` in each group of `keys` (Series aligned with `frame`, which needs a "month" column)."""
    days = frame["month"].dt.days_in_month
    return frame[columns].mul(days, axis=0).groupby(keys).sum().div(days.groupby(keys).sum(), axis=0)

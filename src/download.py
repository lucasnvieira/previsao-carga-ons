"""Download the ONS load files used by the project.

Inputs:  ONS open data bucket on S3 (public, no login).
Outputs: data/raw/CARGA_MENSAL.parquet and data/raw/CURVA_CARGA_<year>.parquet.
Usage:   python src/download.py [--first-hourly-year 2024]
"""
import argparse
import datetime as dt
import urllib.request

from config import HOURLY_URL, MONTHLY_URL, RAW


def fetch(url: str, force: bool = False) -> None:
    """Save one file in data/raw, skipping it if it is already there (unless forced)."""
    target = RAW / url.rsplit("/", 1)[-1]
    if target.exists() and not force:
        print(f"ok    {target.name} (cached)")
        return
    RAW.mkdir(parents=True, exist_ok=True)
    # Write to a temporary name first: an interrupted download must not look like a cached file
    # on the next run, and a failed forced download keeps the previous copy.
    part = target.with_name(target.name + ".part")
    try:
        with urllib.request.urlopen(url, timeout=120) as resp, open(part, "wb") as out:
            out.write(resp.read())
        part.replace(target)
    finally:
        part.unlink(missing_ok=True)
    print(f"saved {target.name} ({target.stat().st_size / 1e6:.1f} MB)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--first-hourly-year", type=int, default=2024)
    args = parser.parse_args()
    this_year = dt.date.today().year
    # The monthly file and the current year change every day, so they are always downloaded again.
    fetch(MONTHLY_URL, force=True)
    for year in range(args.first_hourly_year, this_year + 1):
        fetch(HOURLY_URL.format(year=year), force=(year == this_year))


if __name__ == "__main__":
    main()

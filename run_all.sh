#!/usr/bin/env bash
# Runs the whole project: download, prepare, backtest, forecast and report numbers.
set -euo pipefail
cd "$(dirname "$0")"

download=true
chronos=true
for arg in "$@"; do
  case "$arg" in
    --skip-download) download=false ;;
    --skip-chronos) chronos=false ;;
    -h|--help)
      printf '%s\n' 'Usage: ./run_all.sh [--skip-download] [--skip-chronos]' \
        '  --skip-download  Use existing Parquet files in ONS_DATA_DIR/raw.' \
        '  --skip-chronos   Run through the backtest without the Chronos models.'
      exit 0 ;;
    *) printf 'Unknown option: %s\n' "$arg" >&2; exit 2 ;;
  esac
done

if $download; then
  python src/download.py
fi
python src/prepare.py
if $chronos; then
  python src/backtest.py
  python src/forecast.py
  python src/build_report.py
else
  python src/backtest.py --skip-chronos
fi

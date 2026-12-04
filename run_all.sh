#!/usr/bin/env bash
# Runs the whole project: download, prepare, backtest, forecast and report numbers.
# Usage: ./run_all.sh            (about 5 minutes on a laptop CPU, most of it in the backtest)
#        ./run_all.sh --skip-chronos   (no Chronos models in the backtest; for a quick check)
set -euo pipefail
cd "$(dirname "$0")/src"
python download.py
python prepare.py
python backtest.py "$@"
if [[ "${1:-}" != "--skip-chronos" ]]; then
  python forecast.py
  python build_report.py
fi

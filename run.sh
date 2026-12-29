#!/usr/bin/env bash
# Rebuild everything from the official files: about 2 GB of downloads, then a few minutes.
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip --version >/dev/null 2>&1 && .venv/bin/python -m pip install -q -r requirements.txt
py=.venv/bin/python
bash src/download.sh
$py src/unpack_wages.py
$py src/convert.py                      # one workbook at a time, to keep memory low
$py src/pipeline.py; $py src/pipeline.py --with-2026
$py src/simulate.py & a=$!; $py src/analysis.py --target 2025 & b=$!; $py src/analysis.py --target 2026 & c=$!
wait $a; wait $b; wait $c
$py src/explore.py
$py src/site_data.py
$py src/chart.py
$py -m pytest -q tests

#!/usr/bin/env bash
# Download DOL files that are not already converted. Four at a time, resumable.
set -euo pipefail
cd "$(dirname "$0")/.." && mkdir -p data/raw data/parquet data/wages && cd data/raw
for y in 2021-22 2022-23 2023-24 2024-25 2025-26 2026-27; do
  [ -f "OFLC_Wages_$y.zip" ] || curl -fsSL --retry 3 -m 900 -o "OFLC_Wages_$y.zip" "https://flag.dol.gov/sites/default/files/wages/OFLC_Wages_$y.zip"
done
get() {
  y=$1; q=$2; f="LCA_FY${y}_Q${q}.xlsx"
  [ -f "../parquet/lca_${y}_q${q}.parquet" ] || [ -f "$f" ] && exit 0
  n="LCA_Disclosure_Data_FY${y}_Q${q}.xlsx"
  for base in https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs https://www.dol.gov/media; do
    if curl -fsSL --retry 3 -m 900 -o "$f.part" "$base/$n"; then
      mv "$f.part" "$f"; echo "$base/$n $(shasum -a 256 "$f" | cut -d' ' -f1)" > "$f.src"; echo "ok $f"; exit 0
    fi
  done
  echo "FAILED $n"; exit 1
}
export -f get
for y in 2022 2023 2024 2025 2026; do for q in 1 2 3 4; do echo "$y $q"; done; done | xargs -P 4 -L 1 bash -c 'get "$0" "$1"'

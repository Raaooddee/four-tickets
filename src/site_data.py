"""Write the small JSON files the website reads."""
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/data"
(OUT / "soc").mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "data/final.duckdb"), read_only=True)
con.execute("SET file_search_path = $1", [str(ROOT)])
YEARS = ("2025-26", "2026-27")
areas = con.execute("""SELECT area, any_value(area_name) FROM geo_raw WHERE wage_year = '2026-27'
  AND area IN (SELECT area FROM oews WHERE wage_year = '2025-26') GROUP BY 1 ORDER BY 2""").fetchall()
socs = con.execute("""SELECT soccode, any_value(Title) FROM read_csv('data/wages/2026-27/oes_soc_occs.csv', all_varchar = true)
  WHERE soccode IN (SELECT soc FROM oews WHERE wage_year = '2026-27' AND l1 IS NOT NULL) GROUP BY 1 ORDER BY 2""").fetchall()
table = {}
for y, area, soc, *lv in con.execute("SELECT wage_year, area, soc, l1, l2, l3, l4 FROM oews WHERE tbl = 'ALC' AND wage_year IN $1", [list(YEARS)]).fetchall():
    if lv[0] is not None and lv[3] is not None:
        table[y, area, soc] = [round(v) for v in lv]
for code, _ in socs:
    rows = [[table.get((y, a, code), 0) for y in YEARS] for a, _ in areas]
    (OUT / f"soc/{code}.json").write_text(json.dumps(rows, separators=(",", ":")))
(OUT / "index.json").write_text(json.dumps(dict(socs=socs, areas=areas), separators=(",", ":")))

r = json.loads((ROOT / "reports/results_2026.json").read_text())
x = json.loads((ROOT / "reports/exploratory_2026.json").read_text())
base = {y: v for y, v in r["bins"].items() if y != "2026"}
pick = lambda e: [round(100 * e[k], 2) for k in ("change", "lo", "hi")]
m = r["decomposition"]["metrics"]
(OUT / "results.json").write_text(json.dumps(dict(
    bins=dict(before=[round(100 * sum(v[i] for v in base.values()) / 4, 2) for i in range(20)],
              low=[round(100 * min(v[i] for v in base.values()), 2) for i in range(20)],
              high=[round(100 * max(v[i] for v in base.values()), 2) for i in range(20)],
              after=[round(100 * v, 2) for v in r["bins"]["2026"][:20]]),
    checks=[["Lottery-type filings, 2026", *pick(r["main"]), "main"],
            ["Universities (likely exempt), 2026", *pick(r["groups"]["exempt"]), "compare"],
            ["Extensions, 2026", *pick(r["groups"]["extension"]), "compare"],
            ["Changes of employer, 2026", *pick(r["groups"]["change"]), "compare"],
            *[[f"Pretend the rule began in {y}", *pick(e), "fake"] for y, e in r["fake_years"].items()],
            *[[f"Fake cutoff {int(float(k) * 100)}% into the level", *pick(e), "fake"] for k, e in r["fake_cutoffs"].items()]],
    size=[[k, *pick(e)] for k, e in x["employers"].items()],
    level2=[round(100 * m["level2_up"][k], 1) for k in ("before", "from_selection", "rest", "after")],
), separators=(",", ":")))
print(len(areas), len(socs), sum(f.stat().st_size for f in OUT.rglob("*.json")) / 1e6, "MB")

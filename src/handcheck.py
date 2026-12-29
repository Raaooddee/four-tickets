"""Compare random matched rows with the original workbook, read by a different library.

python src/handcheck.py LCA_FY2022_Q4 dev 12
"""
import csv
import sys
from pathlib import Path

import duckdb
from python_calamine import CalamineWorkbook

ROOT = Path(__file__).resolve().parents[1]
name, db, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
rows = CalamineWorkbook.from_path(str(ROOT / f"data/raw/{name}.xlsx")).get_sheet_by_index(0).to_python()
ix = {c: i for i, c in enumerate(rows[0])}
con = duckdb.connect(str(ROOT / f"data/{db}.duckdb"), read_only=True)
sample = con.execute("""SELECT source_row, case_number, soc, area, wage_year, tbl, offer, required_level, required_wage,
  c1, c2, c3, c4, level FROM offers WHERE source_file = $1 ORDER BY hash(case_number || 'seed42') LIMIT $2""",
                     [name.replace("LCA_", "").replace("_", ""), k]).fetchall()
mult = {"Year": 1, "Hour": 2080, "Week": 52, "Bi-Weekly": 26, "Month": 12}
out = []
for row, case, soc, area, wy, tbl, offer, rl, rw, *c, level in sample:
    src = dict(zip(rows[0], rows[row - 1]))
    lines = (ROOT / f"data/wages/{wy}/{tbl}_Export.csv").read_text().splitlines()
    official = next(x for x in csv.reader(lines) if x[0].strip() == area and x[1] == soc)
    cuts = [round(float(v) * (1 if float(v) > 1000 else 2080), 2) for v in official[3:7]]
    pay = float(src["WAGE_RATE_OF_PAY_FROM"]) * mult[src["WAGE_UNIT_OF_PAY"]]
    ok = (src["CASE_NUMBER"] == case and str(src["SOC_CODE"])[:7] == soc and abs(pay - offer) < .01 and cuts == list(c)
          and src["PW_WAGE_LEVEL"] == "I II III IV".split()[rl - 1] and max(sum(pay + 1 >= x for x in cuts), 1) == level)
    out.append([name, row, soc, src["WORKSITE_COUNTY"], src["WORKSITE_STATE"], src["WAGE_RATE_OF_PAY_FROM"],
                src["WAGE_UNIT_OF_PAY"], src["PREVAILING_WAGE"], src["PW_WAGE_LEVEL"], *cuts, level, ok])
    print(*out[-1], sep=" | ")
path = ROOT / "reports/handcheck.csv"
new = not path.exists()
with path.open("a", newline="") as f:
    w = csv.writer(f)
    if new:
        w.writerow("file row soc county state offer unit required_wage required_level l1 l2 l3 l4 level_reached matches".split())
    w.writerows(out)
print(sum(r[-1] for r in out), "of", len(out), "match")

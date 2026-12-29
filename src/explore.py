"""EXPLORATORY: written after the 2026 result was known, to attack it. Nothing here changes the main number."""
import json
from pathlib import Path

import duckdb
import numpy as np

from analysis import REGISTERED, SELECTED, decompose, load, slim
from estimate import BASE, near_change, selection_rates

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data/final.duckdb"), read_only=True)
con.execute("SET file_search_path = $1", [str(ROOT)])
df = load(con)
cap = df[df.grp == "cap"].reset_index(drop=True)
out = {}
n = lambda d, **k: slim(near_change(d, 2026, reps=1000, **k))

# 1. who does it: employers with or without lottery-type filings the year before; employer size
prev = {y: set(cap.employer[cap.yr == y]) for y in range(2022, 2027)}
seen = np.array([y > 2022 and e in prev[y - 1] for e, y in zip(cap.employer, cap.yr)])
size = cap.groupby(["employer", "yr"]).offer.transform("size")
b = dict(base=(2023, 2024, 2025))
out["employers"] = {
    "Filed the year before": n(cap[seen], **b), "Did not file the year before": n(cap[~seen], **b),
    "1-2 filings a year": n(cap[size <= 2]), "3-24 filings": n(cap[(size > 2) & (size < 25)]),
    "25 or more filings": n(cap[size >= 25])}
# 2. which cutoff
out["by_cutoff"] = {f"Level {l}": n(cap[cap.level == l]) for l in (2, 3, 4)}
# 3. how exact: offers within 0.1% of the cutoff
out["within_0.1%"] = n(cap, window=.001)
# 4. was the salary written as a range (rule uses the bottom), and later withdrawals
con.execute("CREATE TEMP TABLE hi AS SELECT CASE_NUMBER AS case_number, max(annualize(WAGE_RATE_OF_PAY_TO, WAGE_UNIT_OF_PAY)) AS top "
            "FROM read_parquet('data/parquet/lca_*.parquet') GROUP BY 1")
top = cap[["case_number"]].merge(con.execute("FROM hi").fetchdf(), how="left").top
rng_ = (top > cap.offer * 1.001).values
r = cap.reached & (cap.offer < cap.cutoff * 1.02)
out["range_share"] = {k: float(rng_[m].mean()) for k, m in {
    "near 2022-25": r & (cap.yr < 2026), "near 2026": r & (cap.yr == 2026),
    "other reaching 2022-25": cap.reached & ~r & (cap.yr < 2026), "other reaching 2026": cap.reached & ~r & (cap.yr == 2026)}.items()}
out["no_range"] = n(cap[~rng_])
# 5. relabeling: same employer, job code and state. Did the REQUIRED level fall while pay stayed? (selection undone)
a = np.bincount(cap.level[cap.yr == 2026], minlength=5)[1:].astype(float)
reg = a.copy()
for _ in range(200):
    p = selection_rates(reg, SELECTED / REGISTERED)
    reg = a / p


def relabel(y, weighted):
    d = cap[cap.yr.isin([y - 1, y])].copy()
    d["w"] = np.where((d.yr == y) & weighted, 1 / p[d.level.values - 1], 1.0)
    d["near_reach"] = d.reached & (d.offer < d.cutoff * 1.02)
    d["at_floor2"] = (d.offer <= d.required_wage * 1.005) & (d.required_level >= 2)
    cols = ["required_level", "level", "near_reach", "at_floor2"]
    for c in cols:
        d[c] = d[c].astype(float) * d.w
    g = d.groupby(["employer", "soc", "state", "yr"])[["w"] + cols].sum().unstack("yr").dropna()
    h = g["w"][y - 1] * g["w"][y] / (g["w"][y - 1] + g["w"][y])
    e = np.column_stack([h] + [h * (g[c][y] / g["w"][y] - g[c][y - 1] / g["w"][y - 1]) for c in cols])
    _, code = np.unique(g.index.get_level_values(0), return_inverse=True)
    s = np.zeros((code.max() + 1, 5))
    np.add.at(s, code, e)
    z = np.random.default_rng(1).poisson(1.0, (1000, len(s))) @ s
    return {c: [float(s[:, i].sum() / s[:, 0].sum()), *np.quantile(z[:, i] / z[:, 0], [.025, .975]).tolist()]
            for i, c in enumerate(cols, 1)} | {"cells": len(g)}


out["same_job_labels"] = {y: relabel(y, y == 2026) for y in (2023, 2024, 2025, 2026)}
# 5b. job codes: same employer, job title and state. Did filings move to codes with lower cutoffs?
def job_codes(y, weighted):
    d = cap[cap.yr.isin([y - 1, y])].dropna(subset=["soc_index"]).copy()
    d["title"] = d.job_title.str.upper().str.replace(r"[^A-Z ]", "", regex=True).str.strip()
    d["w"] = np.where((d.yr == y) & weighted, 1 / p[d.level.values - 1], 1.0)
    d["x"] = d.soc_index * d.w
    g = d.groupby(["employer", "title", "state", "yr"])[["w", "x"]].sum().unstack("yr").dropna()
    h = g["w"][y - 1] * g["w"][y] / (g["w"][y - 1] + g["w"][y])
    e = np.column_stack([h, h * (g["x"][y] / g["w"][y] - g["x"][y - 1] / g["w"][y - 1])])
    _, code = np.unique(g.index.get_level_values(0), return_inverse=True)
    s = np.zeros((code.max() + 1, 2))
    np.add.at(s, code, e)
    z = np.random.default_rng(1).poisson(1.0, (1000, len(s))) @ s
    return dict(change=float(s[:, 1].sum() / s[:, 0].sum()), ci=np.quantile(z[:, 1] / z[:, 0], [.025, .975]).tolist(), cells=len(g))


out["same_title_job_code_cutoff"] = {y: job_codes(y, y == 2026) for y in (2023, 2024, 2025, 2026)}
# 6. upper bound on what selection can explain: 85,000 is the smallest possible number selected
out["split_if_85000"] = decompose(cap, 2026, 2025, True, reps=2, rate=85000 / REGISTERED)
# 7. last year's cutoffs as fake ones: share of all offers within 0.5% above a cutoff higher than the required level,
#    this year's table against last year's, same area and job code, only where that cutoff moved by 1.5% or more
def old_table(y):
    now, before = f"{y - 1}-{str(y)[2:]}", f"{y - 2}-{str(y - 1)[2:]}"
    a_, b_, k_ = con.execute("""
      WITH x AS (SELECT f.offer, unnest([2, 3, 4]) AS l, f.required_level AS r, [f.c1, f.c2, f.c3, f.c4] AS c,
                        [o.l1, o.l2, o.l3, o.l4] AS o
                 FROM offers f JOIN oews o ON o.area = f.area AND o.soc = f.soc AND o.tbl = 'ALC' AND o.wage_year = $2
                 WHERE f.grp = 'cap' AND f.yr = $3 AND f.wage_year = $1)
      SELECT avg((offer >= c[l] - 1 AND offer < c[l] * 1.005)::INT), avg((offer >= o[l] - 1 AND offer < o[l] * 1.005)::INT), count(*)
      FROM x WHERE l > r AND abs(o[l] / c[l] - 1) > .015""", [now, before, y]).fetchone()
    return dict(current_table=a_, old_table=b_, comparisons=k_)


out["old_table"] = {y: old_table(y) for y in (2024, 2025, 2026)}
# 8. filed in March, before results were out, and concentration of the extra offers
near26 = cap[r & (cap.yr == 2026)]
k = near26.employer.value_counts()
out["concentration_2026"] = dict(near_offers=int(len(near26)), employers=int(len(k)), top10_share=float(k.iloc[:10].sum() / k.sum()))
march = con.execute("SELECT * FROM offers WHERE n_new > 0 AND n_cont = 0 AND n_change = 0 AND n_amend = 0 AND NOT likely_exempt "
                    "AND mo = 3 AND month(begins) IN (8, 9) ORDER BY case_number").fetchdf()
out["filed_in_march"] = n(march)
# later withdrawals: 2026 cases have had less time to be withdrawn, so count certified-then-withdrawn cases too
c2 = duckdb.connect()
c2.execute("SET file_search_path = $1; ", [str(ROOT)])
c2.execute("SET VARIABLE lca_glob = 'data/parquet/lca_*.parquet'")
for name in ("01_wages.sql", "02_lca.sql", "03_offers.sql"):
    c2.execute((ROOT / "sql" / name).read_text().replace("upper(CASE_STATUS) = 'CERTIFIED'", "upper(CASE_STATUS) LIKE 'CERTIFIED%'"))
out["with_withdrawn"] = n(c2.execute("SELECT * FROM offers WHERE grp = 'cap' ORDER BY case_number").fetchdf())
# main estimate turned into shares of filings and, undoing selection, of registrations
m = near_change(cap, 2026, reps=4000)
N, x = int((cap.yr == 2026).sum()), m["extra_by_level"]
out["extra"] = dict(filings=m["extra"], share_of_filings=m["extra"] / N, share_of_reaching=m["extra"] / m["n_target"],
                    share_of_registrations=sum(x[l] / p[l - 1] for l in x) / (a / p).sum(), implied_rates=p.tolist(),
                    implied_registration_mix=(a / p / (a / p).sum()).tolist())
# interval for the count: resample whole employers, 2026 and earlier years together
rc = cap[cap.reached]
nr = (rc.offer < rc.cutoff * 1.02).values.astype(float)
_, ec = np.unique(rc.employer.astype(str), return_inverse=True)
pc = (rc.required_level * 10 + rc.level).map({12: 0, 13: 1, 14: 2, 23: 3, 24: 4, 34: 5}).values
cube = np.zeros((2, 2, ec.max() + 1, 6))
np.add.at(cube, (0, (rc.yr == 2026).astype(int).values, ec, pc), nr)
np.add.at(cube, (1, (rc.yr == 2026).astype(int).values, ec, pc), 1.0)
gen, dr = np.random.default_rng(9), []
for _ in range(2000):
    kk, nn = np.einsum("e,atek->atk", gen.poisson(1.0, cube.shape[2]).astype(float), cube)
    p0 = kk[0] / nn[0]
    dr.append((kk[1] - (nn[1] - kk[1]) * p0 / (1 - p0)).sum())
out["extra"]["filings_ci"] = np.quantile(dr, [.025, .975]).tolist()
# 9. dollars: gap between a typical offer in the top quarter of the level below and the cutoff
q = cap[(cap.yr < 2026) & (cap.level < 4) & (cap.offer > cap.required_wage * 1.005)]
q = q[(q.offer - q.cutoff) / (q.next_cutoff - q.cutoff) > .75]
out["gap_from_top_quarter_below"] = float((q.next_cutoff - q.offer).median())
(ROOT / "reports/exploratory_2026.json").write_text(json.dumps(out, indent=1, default=float))
f = lambda e: {k: round(e[k], 4) for k in ("base", "target", "change", "lo", "hi", "extra", "n_target")}
for k, v in out.items():
    if isinstance(v, dict) and all(isinstance(x, dict) and "extra" in x for x in v.values()):
        for a_, b_ in v.items():
            print(k, a_, f(b_))
    elif isinstance(v, dict) and "extra" in v:
        print(k, f(v))
    elif k == "split_if_85000":
        print(k, v["mix_selection_only"], v["metrics"]["level2_up"], v["metrics"]["entries"])
    else:
        print(k, v)

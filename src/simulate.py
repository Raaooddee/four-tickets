"""Can the method tell packing apart from selection? Known answers, built from real 2025 offers."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from estimate import near_change, selection_rates

ROOT = Path(__file__).resolve().parents[1]
RATE = 120141 / 211600


def world(pool, rng, move=0.0, select=False, growth=0.0, fee=False):
    emps = pool.employer.unique()
    k = pd.Series(rng.poisson(1.0, len(emps)), index=emps).reindex(pool.employer).values
    d = pool.loc[pool.index.repeat(k)].copy()
    if fee:  # half of offers by H-1B dependent employers disappear
        d = d[~(d.h1b_dependent.fillna(False).astype(bool).values & (rng.random(len(d)) < .5))]
    offer = d.offer.values * (1 + growth)
    c = d[["c1", "c2", "c3", "c4"]].values
    lvl = np.maximum((offer[:, None] + 1 >= c).sum(1), 1)
    nxt = np.where(lvl < 4, c[np.arange(len(d)), np.minimum(lvl, 3)], np.inf)
    mv = (nxt <= offer * 1.10) & (rng.random(len(d)) < move)  # raise to just over a cutoff within 10%
    offer = np.where(mv, nxt * (1 + rng.random(len(d)) * .005), offer)
    lvl = np.maximum((offer[:, None] + 1 >= c).sum(1), 1)
    if select:
        p = selection_rates(np.bincount(lvl, minlength=5)[1:], RATE)
        keep = rng.random(len(d)) < p[lvl - 1]
        d, offer, lvl, c, mv = d[keep], offer[keep], lvl[keep], c[keep], mv[keep]
    d["offer"], d["level"], d["cutoff"] = offer, lvl, c[np.arange(len(d)), lvl - 1]
    d["reached"], d["yr"] = d.level > d.required_level, 2099
    return d, mv.mean()


SCENARIOS = {
    "nothing changes": {}, "weighted lottery only": dict(select=True),
    "lottery + 5% raises for all": dict(select=True, growth=.05),
    "lottery + fee removes low-wage filers": dict(select=True, fee=True),
    "lottery + 2% move to cutoff": dict(select=True, move=.02),
    "lottery + 5% move to cutoff": dict(select=True, move=.05),
    "lottery + 10% move to cutoff": dict(select=True, move=.10),
    "10% move, no lottery": dict(move=.10),
}


def run(cap, reps=60):
    base = cap[cap.yr.between(2022, 2024)]
    pool = cap[cap.yr == 2025].reset_index(drop=True)
    rows = []
    for name, kw in SCENARIOS.items():
        rng = np.random.default_rng(7)
        r = []
        for _ in range(reps):
            d, moved = world(pool, rng, **kw)
            e = near_change(pd.concat([base, d]), 2099, base=(2022, 2023, 2024), reps=0)
            r.append((e["change"], d.reached.mean(), (d.level >= 2).mean(), moved))
        a = np.array(r)
        rows.append(dict(scenario=name, change=a[:, 0].mean(), sd=a[:, 0].std(), reach=a[:, 1].mean(),
                         level2plus=a[:, 2].mean(), moved=a[:, 3].mean()))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import duckdb
    con = duckdb.connect(str(ROOT / "data/dev.duckdb"), read_only=True)
    cols = "employer,yr,required_level,level,offer,cutoff,reached,c1,c2,c3,c4,h1b_dependent"
    cap = con.execute(f"SELECT {cols} FROM offers WHERE grp='cap' ORDER BY case_number").fetchdf()
    out = run(cap)
    out.to_csv(ROOT / "reports/simulation.csv", index=False)
    print(out.round(4).to_string())

"""Every pre-specified number, for one target year. See PLAN.md.

python src/analysis.py --target 2025   rehearsal on earlier years (no weighted lottery)
python src/analysis.py --target 2026   the real run, once
"""
import argparse
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from estimate import BASE, PAIRS, flag_change, near_change, selection_rates

ROOT = Path(__file__).resolve().parents[1]
SELECTED, REGISTERED = 120141, 211600  # FY2026 selections; FY2027 eligible registrations
ALL_PAIRS = PAIRS + [(2, 2), (3, 3), (4, 4)]
LOW_PAIRS = [(1, 1), (1, 2), (1, 3), (2, 2), (2, 3), (3, 3)]


def load(con):
    return con.execute("""
      WITH s AS (SELECT wage_year, soc, median(ln(l2)) AS m FROM oews WHERE tbl = 'ALC' GROUP BY 1, 2),
      t AS (SELECT wage_year, median(m) AS m FROM s GROUP BY 1),
      a AS (SELECT o.wage_year, o.area, median(ln(o.l2) - s.m) AS a FROM oews o JOIN s USING (wage_year, soc)
            WHERE o.tbl = 'ALC' AND o.geo_level = 1 GROUP BY 1, 2)
      SELECT f.*, s.m - t.m AS soc_index, a.a AS area_index
      FROM offers f LEFT JOIN s USING (wage_year, soc) LEFT JOIN t USING (wage_year) LEFT JOIN a USING (wage_year, area)
      WHERE grp IS NOT NULL ORDER BY case_number""").fetchdf()


def slim(e):
    return {k: v for k, v in e.items() if k != "draws"}


def decompose(cap, target, prev, weighted, reps=1000, rate=None):
    """Split the change from the year before into: the lottery picking higher levels, and everything else."""
    rate = rate or SELECTED / REGISTERED
    d = cap[cap.yr.isin([prev, target])]
    m = pd.DataFrame({
        "n": 1.0, "offer": d.offer, "ln_offer": np.log(d.offer), "pay_vs_local_level1": np.log(d.offer / d.c1),
        "level2_up": d.level >= 2, "level3_up": d.level >= 3, "level4": d.level == 4, "entries": d.level,
        "reached": d.reached, "required2_up": d.required_level >= 2, "required_mean": d.required_level,
        "at_required_floor": d.offer <= d.required_wage * 1.005,
        "floor_of_level2_up": (d.offer <= d.required_wage * 1.005) & (d.required_level >= 2),
        "soc_index": d.soc_index.fillna(0), "area_index": d.area_index.fillna(0),
        "computer_jobs": d.soc.str.startswith("15-"), "h1b_dependent": d.h1b_dependent.fillna(False),
        "third_party_site": d.third_party_site.fillna(False),
    }).astype(float)
    emp, code = np.unique(d.employer.astype(str), return_inverse=True)
    cube = np.zeros((2, len(emp), 4, m.shape[1]))
    np.add.at(cube, ((d.yr == target).astype(int).values, code, d.level.values - 1), m.values)

    def split(c):  # c: (2, levels, metrics)
        p = selection_rates(c[0, :, 0], rate) if weighted else np.ones(4)
        before, after = c[0].sum(0), c[1].sum(0)
        pred = (c[0] * p[:, None]).sum(0)
        before, after, pred = before / before[0], after / after[0], pred / pred[0]
        return np.array([before, after, pred - before, after - pred])

    est = split(cube.sum(1))
    rng = np.random.default_rng(3)
    dr = []
    for _ in range(reps):
        z = rng.poisson(1.0, len(emp)).astype(float)
        dr.append(split(np.einsum("e,telm->tlm", z, cube)))
    dr = np.array(dr)
    lo, hi = np.quantile(dr, [.025, .975], axis=0)
    mix = [cube.sum(1)[t, :, 0] / cube.sum(1)[t, :, 0].sum() for t in (0, 1)]
    p = selection_rates(mix[0], rate) if weighted else np.ones(4)
    out = {c: dict(before=est[0, i], after=est[1, i], from_selection=est[2, i], rest=est[3, i],
                   selection_ci=[lo[2, i], hi[2, i]], rest_ci=[lo[3, i], hi[3, i]])
           for i, c in enumerate(m.columns) if c != "n"}
    return dict(metrics=out, mix_before=mix[0].tolist(), mix_after=mix[1].tolist(),
                mix_selection_only=(mix[0] * p / (mix[0] * p).sum()).tolist(), rates=p.tolist(),
                n=[int(cube.sum((1, 2))[t, 0]) for t in (0, 1)])


def same_job(cap, target, prev, weighted, reps=1000):
    """Pay change inside the same employer x occupation x state x required level, undoing selection."""
    d = cap[cap.yr.isin([prev, target])].copy()
    p = np.ones(4)
    if weighted:
        # weights 1/p use the registration mix implied by the selected filings
        a = np.bincount(d.level[d.yr == target], minlength=5)[1:].astype(float)
        r = a.copy()
        for _ in range(200):
            p = selection_rates(r, SELECTED / REGISTERED)
            r = a / p
    d["w"] = np.where(d.yr == target, 1 / p[d.level.values - 1], 1.0)
    d["y1"], d["y2"] = np.log(d.offer) * d.w, np.log(d.offer / d.c1) * d.w
    g = d.groupby(["employer", "soc", "state", "required_level", "yr"])[["w", "y1", "y2"]].sum().unstack("yr").dropna()
    h = g["w"][prev] * g["w"][target] / (g["w"][prev] + g["w"][target])
    diff = pd.DataFrame({k: g[k][target] / g["w"][target] - g[k][prev] / g["w"][prev] for k in ("y1", "y2")})
    e = pd.DataFrame({"h": h, "a": diff.y1 * h, "b": diff.y2 * h}).groupby("employer").sum().values
    rng = np.random.default_rng(5)
    z = rng.poisson(1.0, (reps, len(e))).astype(float) @ e
    f = lambda i: dict(change=float(e[:, i].sum() / e[:, 0].sum()),
                       ci=np.quantile(z[:, i] / z[:, 0], [.025, .975]).tolist())
    return dict(cells=int(len(g)), employers=int(len(e)), offer=f(1), pay_vs_local_level1=f(2))


def specs(cap, target, base):
    """The main number under other reasonable choices, all listed before the 2026 run."""
    kw = dict(target=target, base=base, reps=500)
    top = cap[cap.reached].employer.value_counts().index[:10]
    n_emp = cap[cap.reached].groupby(["employer", "yr"]).offer.transform("size").reindex(cap.index).fillna(1)
    late = [max(base)]
    s = {
        "Main": near_change(cap, **kw),
        "Window 1%": near_change(cap, window=.01, **kw), "Window 3%": near_change(cap, window=.03, **kw),
        "Window 5%": near_change(cap, window=.05, **kw),
        "Compare with the year before only": near_change(cap, **{**kw, "base": late}),
        "One worksite only": near_change(cap[cap.n_sites == 1], **kw),
        "Drop the 10 largest employers": near_change(cap[~cap.employer.isin(top)], **kw),
        "Each employer counts once a year": near_change(cap, weight=(1 / n_emp)[cap.reached], **kw),
        "Weight by number of workers": near_change(cap, weight=cap.workers.clip(1, 50)[cap.reached], **kw),
        "Drop round $5,000 salaries": near_change(cap[cap.offer % 5000 != 0], **kw),
        "Computer jobs only": near_change(cap[cap.soc.str.startswith("15-")], **kw),
        "Other jobs only": near_change(cap[~cap.soc.str.startswith("15-")], **kw),
        "Not H-1B dependent employers": near_change(cap[cap.h1b_dependent == False], **kw),  # noqa: E712
        "No third-party worksite": near_change(cap[cap.third_party_site == False], **kw),  # noqa: E712
    }
    # hold employer type, job family and worksite type at the base-year mix
    r = cap[cap.reached]
    cell = (r.required_level * 10 + r.level).astype(str) + r.h1b_dependent.astype(str) + r.third_party_site.astype(str) + r.soc.str[:2]
    n0 = cell[r.yr.isin(base)].value_counts()
    n1 = cell[r.yr == target].value_counts()
    w = np.where(r.yr == target, cell.map(n0).fillna(0) / cell.map(n1).replace(0, np.nan), 1.0)
    s["Hold employer and job mix fixed"] = near_change(cap, weight=np.nan_to_num(w), **kw)
    both = set(r.employer[r.yr == target]) & set(r.employer[r.yr.isin(base)])
    s["Employers seen before and after"] = near_change(cap[cap.employer.isin(both)], **kw)
    return s


def run(con, target, weighted):
    df = load(con)
    base = [b for b in BASE if b < target]
    prev = target - 1
    g = {k: v.reset_index(drop=True) for k, v in df.groupby("grp")}
    cap = g["cap"]
    out = dict(target=target, base=base, weighted=weighted)
    main = near_change(cap, target, base=base, reps=4000)
    out["main"] = slim(main)
    out["main"]["cap_offers"] = int((cap.yr == target).sum())
    out["groups"], out["did"] = {}, {}
    for k in ("exempt", "extension", "change"):
        e = near_change(g[k], target, base=base, reps=4000, seed=11)
        d = main["draws"] - e["draws"]
        out["groups"][k] = slim(e)
        out["did"][k] = dict(change=main["change"] - e["change"], ci=np.quantile(d, [.025, .975]).tolist())
    ok = main["lo"] > 0 and main["change"] >= .02 and out["did"]["exempt"]["ci"][0] > 0
    none = main["lo"] > -.02 and main["hi"] < .02
    out["verdict"] = "packing" if ok else "no meaningful packing" if none else "inconclusive"
    # fake rule years: leave one earlier year out
    out["fake_years"] = {y: slim(near_change(cap, y, base=base, reps=1000)) for y in base}
    # fake cutoffs inside a level, and the gap just below a real cutoff; floor offers excluded
    low = cap[(cap.level < 4) & (cap.offer > cap.required_wage * 1.005)].copy()
    out["fake_cutoffs"] = {}
    for f in (.25, .5, .75):
        x = low.cutoff + f * (low.next_cutoff - low.cutoff)
        flag = ((low.offer >= x) & (low.offer < x * 1.02)).values
        out["fake_cutoffs"][f] = slim(flag_change(low, flag, target, base=base, pairs=LOW_PAIRS, reps=1000))
    out["just_below"] = slim(flag_change(low, (low.offer >= low.next_cutoff * .98).values, target, base=base,
                                         pairs=LOW_PAIRS, reps=2000))
    # everyone at or above a cutoff, including offers that only meet their required level
    up = cap[cap.level >= 2]
    out["all_offers_near"] = slim(flag_change(up, (up.offer < up.cutoff * 1.02).values, target, base=base,
                                              pairs=ALL_PAIRS, reps=2000))
    out["decomposition"] = decompose(cap, target, prev, weighted)
    if weighted:
        out["decomposition_by_rate"] = {r: decompose(cap, target, prev, True, reps=2, rate=r / REGISTERED)
                                        for r in (100000, 135000)}
    out["usual_drift"] = {f"{a}-{a + 1}": decompose(cap, a + 1, a, False, reps=2)["metrics"]
                          for a in base[:-1] + ([prev] if prev not in base else [])}
    out["same_job"] = same_job(cap, target, prev, weighted)
    out["same_job_drift"] = {f"{a}-{a + 1}": same_job(cap, a + 1, a, False, reps=200) for a in base[:-1]}
    out["specs"] = {k: slim(v) for k, v in specs(cap, target, base).items()}
    # bins for the main chart: 1% steps from 10% below to 15% above the cutoff that was reached or is next
    r = cap[cap.reached]
    h = pd.DataFrame({"yr": r.yr, "bin": np.floor((r.offer + 1) / r.cutoff * 100 - 100 + 1e-9).clip(0, 60)})
    out["bins"] = {int(y): (x.bin.value_counts(normalize=True).reindex(range(0, 30), fill_value=0)).round(5).tolist()
                   for y, x in h.groupby("yr")}
    out["counts"] = {f"{k}|{y}": int(v) for (k, y), v in df.groupby(["grp", "yr"]).size().items()}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=2025)
    t = ap.parse_args().target
    con = duckdb.connect(str(ROOT / "data" / ("final.duckdb" if t == 2026 else "dev.duckdb")), read_only=True)
    res = run(con, t, weighted=t == 2026)
    path = ROOT / f"reports/results_{t}.json"
    path.write_text(json.dumps(res, indent=1, default=float))
    print(path)

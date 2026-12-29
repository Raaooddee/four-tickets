import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from estimate import near_change, selection_rates  # noqa: E402


def sql(con, name):
    con.execute((ROOT / "sql" / name).read_text())


@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    """A tiny made-up world run through the real SQL files."""
    d = tmp_path_factory.mktemp("w")
    (d / "data/wages/2025-26").mkdir(parents=True)
    w = d / "data/wages/2025-26"
    head = '"Area","SocCode","GeoLvl","Level1","Level2","Level3","Level4","Average","Label"\n'
    (w / "ALC_Export.csv").write_text(head + '"100 ","15-1252",1,"40","50","60","70","55",""\n')
    (w / "EDC_Export.csv").write_text(head + '"100","15-1252",1,"30","35","40","45","38",""\n')
    (w / "Geography.csv").write_text("Area,AreaName,StateAb,State,CountyTownName\n"
                                     "100,Testville,VA,Virginia,Saint Mary's County\n100,Testville,VA,Virginia,Richmond city\n"
                                     "200,Else,VA,Virginia,Richmond County\n")
    row = dict(CASE_NUMBER="1", CASE_STATUS="Certified", RECEIVED_DATE="46113", VISA_CLASS="H-1B", SOC_CODE="15-1252.00",
               FULL_TIME_POSITION="Y", BEGIN_DATE="46296", TOTAL_WORKER_POSITIONS="1", NEW_EMPLOYMENT="1",
               CONTINUED_EMPLOYMENT="0", CHANGE_PREVIOUS_EMPLOYMENT="0", NEW_CONCURRENT_EMPLOYMENT="0", CHANGE_EMPLOYER="0",
               AMENDED_PETITION="0", EMPLOYER_NAME="Acme, Inc.", NAICS_CODE="541511", SECONDARY_ENTITY="No",
               WORKSITE_CITY="X", WORKSITE_COUNTY="ST. MARY'S", WORKSITE_STATE="VA", WORKSITE_POSTAL_CODE="22222",
               WAGE_RATE_OF_PAY_FROM="104000", WAGE_UNIT_OF_PAY="Year", PREVAILING_WAGE="83200", PW_UNIT_OF_PAY="Year",
               PW_WAGE_LEVEL="I", PW_OES_YEAR="7/1/2025 - 6/30/2026", TOTAL_WORKSITE_LOCATIONS="1", H_1B_DEPENDENT="No",
               JOB_TITLE="dev", SOURCE_FILE="A", SOURCE_ROW=2)
    rows = [row,
            {**row, "CASE_NUMBER": "2", "WAGE_RATE_OF_PAY_FROM": "103998"},                       # $2 short of level II
            {**row, "CASE_NUMBER": "3", "WAGE_RATE_OF_PAY_FROM": "70.00", "WAGE_UNIT_OF_PAY": "Hour"},  # level IV
            {**row, "CASE_NUMBER": "4", "PREVAILING_WAGE": "62400"},                              # university table
            {**row, "CASE_NUMBER": "5", "PREVAILING_WAGE": "90000"},                              # does not match: out
            {**row, "CASE_NUMBER": "6", "WORKSITE_COUNTY": "RICHMOND CITY"},
            {**row, "CASE_NUMBER": "7", "WORKSITE_COUNTY": None},                                 # filled from ZIP
            {**row, "CASE_NUMBER": "8", "CASE_STATUS": "Withdrawn"},
            {**row, "SOURCE_FILE": "B", "WAGE_RATE_OF_PAY_FROM": "124800"},                       # newer copy of case 1
            {**row, "CASE_NUMBER": "9", "RECEIVED_DATE": "2026-04-01", "NEW_EMPLOYMENT": "0", "CONTINUED_EMPLOYMENT": "1"}]
    df = pd.DataFrame(rows)  # noqa: F841
    con = duckdb.connect()
    con.execute(f"COPY df TO '{d}/lca.parquet'")
    con.execute("SET file_search_path = $1", [str(d)])
    con.execute("SET VARIABLE lca_glob = $1", [[f"{d}/lca.parquet"]])
    for f in ("01_wages.sql", "02_lca.sql", "03_offers.sql"):
        sql(con, f)
    return con.execute("SELECT * FROM offers").fetchdf().set_index("case_number")


def test_wage_matching_and_levels(tiny):
    assert sorted(tiny.index) == ["1", "2", "3", "4", "6", "7", "9"]
    assert tiny.level.to_dict() == {"1": 3, "2": 1, "3": 4, "4": 4, "6": 2, "7": 2, "9": 2}
    assert tiny.cutoff["2"] == 83200 and tiny.next_cutoff["2"] == 104000
    assert tiny.tbl["4"] == "EDC" and tiny.likely_exempt["4"]
    assert tiny.grp.to_dict() == {"1": "cap", "2": "cap", "3": "cap", "4": "exempt", "6": "cap", "7": "cap", "9": "extension"}


def test_newer_copy_of_a_case_wins(tiny):
    assert tiny.offer["1"] == 124800


def test_selection_rates_match_a_real_draw():
    """The formula agrees with drawing 1-4 entries without replacement until the cap is full."""
    mix, n, rate = np.array([.3, .4, .2, .1]), 200000, .57
    rng = np.random.default_rng(0)
    lvl = rng.choice(4, n, p=mix)
    order = np.argsort(rng.exponential(1 / (lvl + 1)))[: int(n * rate)]
    drawn = np.bincount(lvl[order], minlength=4) / np.bincount(lvl, minlength=4)
    assert np.allclose(drawn, selection_rates(mix, rate), atol=.01)


def fake(n=60000, seed=0, bump=0.0, thin=None):
    rng = np.random.default_rng(seed)
    req = rng.choice([1, 2, 3], n)
    lvl = np.minimum(req + rng.integers(1, 3, n), 4)
    x = rng.random(n) * .2
    yr = rng.choice([2022, 2023, 2024, 2025, 2026], n)
    x = np.where((yr == 2026) & (rng.random(n) < bump), rng.random(n) * .01, x)
    d = pd.DataFrame(dict(employer=rng.integers(0, 3000, n).astype(str), yr=yr, required_level=req, level=lvl,
                          cutoff=1e5, offer=1e5 * (1 + x), reached=True))
    if thin is not None:
        d = d[(d.yr != 2026) | (rng.random(n) < np.array(thin)[d.level - 1])]
    return d


def test_level_wide_selection_does_not_move_the_main_number():
    e = near_change(fake(thin=[.1, .3, .6, 1.0]), 2026, reps=400)
    assert abs(e["change"]) < .01 and e["lo"] < 0 < e["hi"]


def test_packing_is_recovered():
    e = near_change(fake(bump=.10, thin=[.1, .3, .6, 1.0]), 2026, reps=400)
    assert e["change"] == pytest.approx(.09, abs=.012) and e["lo"] > 0
    assert e["extra"] / e["n_target"] == pytest.approx(.10, abs=.015)


def test_interval_covers_the_truth_about_95_percent_of_the_time():
    hit = [(e := near_change(fake(6000, seed=s), 2026, reps=300))["lo"] < 0 < e["hi"] for s in range(100)]
    assert np.mean(hit) >= .88


@pytest.mark.skipif(not (ROOT / "data/dev.duckdb").exists(), reason="needs the DOL data")
def test_real_match_rate_and_official_value():
    con = duckdb.connect(str(ROOT / "data/dev.duckdb"), read_only=True)
    assert con.execute("SELECT avg(verified::INT) FROM matched WHERE required_level IS NOT NULL AND received < '2025-07-01'").fetchone()[0] > .99
    # Dallas software developers, 2024-25, read by hand from the official ALC_Export.csv
    raw = [x for x in (ROOT / "data/wages/2024-25/ALC_Export.csv").read_text().splitlines() if x.startswith('"19100","15-1252"')][0]
    hourly = [float(v.strip('"')) for v in raw.split(",")[3:7]]
    got = con.execute("SELECT l1, l2, l3, l4 FROM oews WHERE wage_year='2024-25' AND tbl='ALC' AND area='19100' AND soc='15-1252'").fetchone()
    assert got == tuple(round(h * 2080, 2) for h in hourly)

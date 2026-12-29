"""Convert each DOL workbook to Parquet, one at a time, keeping only needed columns.

No contact, attorney or preparer fields are kept.  Row counts and hashes go to
data/parquet/manifest.csv so the source can be checked later.
"""
import csv
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW, PQ = ROOT / "data/raw", ROOT / "data/parquet"
KEEP = """CASE_NUMBER CASE_STATUS RECEIVED_DATE DECISION_DATE VISA_CLASS JOB_TITLE SOC_CODE SOC_TITLE
FULL_TIME_POSITION BEGIN_DATE END_DATE TOTAL_WORKER_POSITIONS NEW_EMPLOYMENT CONTINUED_EMPLOYMENT
CHANGE_PREVIOUS_EMPLOYMENT NEW_CONCURRENT_EMPLOYMENT CHANGE_EMPLOYER AMENDED_PETITION EMPLOYER_NAME
EMPLOYER_STATE NAICS_CODE EMPLOYER_FEIN SECONDARY_ENTITY WORKSITE_CITY WORKSITE_COUNTY WORKSITE_STATE
WORKSITE_POSTAL_CODE WAGE_RATE_OF_PAY_FROM WAGE_RATE_OF_PAY_TO WAGE_UNIT_OF_PAY PREVAILING_WAGE
PW_UNIT_OF_PAY PW_WAGE_LEVEL PW_OES_YEAR PW_OTHER_SOURCE PW_TRACKING_NUMBER TOTAL_WORKSITE_LOCATIONS
H_1B_DEPENDENT STATUTORY_BASIS""".split()


def convert(xlsx: Path) -> None:
    _, fy, q = xlsx.stem.split("_")
    out = PQ / f"lca_{fy[2:]}_{q.lower()}.parquet"
    con = duckdb.connect()
    con.execute("INSTALL excel; LOAD excel; SET memory_limit='5GB'; SET preserve_insertion_order=true")
    src = f"read_xlsx('{xlsx}', all_varchar=true)"
    have = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()}
    cols = ", ".join(f'"{c}"' if c in have else f'NULL::VARCHAR AS "{c}"' for c in KEEP)
    tmp = out.with_name("tmp_" + out.name)
    con.execute(f"""COPY (SELECT {cols}, '{fy}{q}' AS SOURCE_FILE, row_number() OVER () + 1 AS SOURCE_ROW
                    FROM {src}) TO '{tmp}' (FORMAT parquet, COMPRESSION zstd)""")
    n, cases = con.execute(f"SELECT count(*), count(DISTINCT CASE_NUMBER) FROM '{tmp}'").fetchone()
    tmp.rename(out)
    url, sha = Path(f"{xlsx}.src").read_text().split()
    missing = " ".join(c for c in KEEP if c not in have)
    manifest = PQ / "manifest.csv"
    new = not manifest.exists()
    with manifest.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["file", "rows", "distinct_cases", "source_columns", "missing_columns", "sha256", "url"])
        w.writerow([out.name, n, cases, len(have), missing, sha, url])
    print(out.name, n, cases, len(have), "missing:", missing or "-", flush=True)


if __name__ == "__main__":
    for x in sorted(RAW.glob("LCA_*.xlsx")):
        if not (PQ / f"lca_{x.stem[6:10]}_{x.stem[-2:].lower()}.parquet").exists():
            convert(x)
            if "--delete" in sys.argv:
                x.unlink()

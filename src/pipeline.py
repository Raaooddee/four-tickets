"""Run the SQL pipeline. By default 2026 filings are left out; --with-2026 adds them."""
import glob
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def build(with_2026: bool) -> Path:
    db = ROOT / "data" / ("final.duckdb" if with_2026 else "dev.duckdb")
    files = sorted(glob.glob(str(ROOT / "data/parquet/lca_*.parquet")))
    if not with_2026:
        files = [f for f in files if "lca_2026" not in f]
    con = duckdb.connect(str(db))
    con.execute("SET memory_limit='6GB'; SET file_search_path = $1", [str(ROOT)])
    con.execute("SET VARIABLE lca_glob = $1", [files])
    for f in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(f.read_text())
    con.close()
    return db


if __name__ == "__main__":
    print(build("--with-2026" in sys.argv))

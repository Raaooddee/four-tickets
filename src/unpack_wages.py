"""Unpack the OFLC wage zips and store every table as UTF-8 (some years ship Windows-1252)."""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WANT = {"ALC_Export.csv", "EDC_Export.csv", "Geography.csv", "oes_soc_occs.csv", "xwalk_plus.csv"}

for z in sorted((ROOT / "data/raw").glob("OFLC_Wages_*.zip")):
    out = ROOT / "data/wages" / z.stem[-7:]
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(z) as f:
        for name in f.namelist():
            base = name.rsplit("/", 1)[-1]
            if base in WANT:
                b = f.read(name)
                try:
                    text = b.decode("utf-8-sig")
                except UnicodeDecodeError:
                    text = b.decode("cp1252", errors="replace")
                (out / base).write_text(text, encoding="utf-8")

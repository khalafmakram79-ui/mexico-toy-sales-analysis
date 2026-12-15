"""Fetch the raw data for this project.

Source: the Maven Analytics Data Playground, dataset "Mexico Toy Sales"
(https://mavenanalytics.io/data-playground/mexico-toy-sales). Maven states the
licence as public domain.

By default this script only uses files you already have:

  data/raw/sales.csv, products.csv, stores.csv, inventory.csv

Download the four tables from the Maven page (a free account is required) and
put them there, or pass --from-mirror to pull a public copy of the same tables
from a third-party repository. That copy is a convenience, not the official
download, and the script says so when it uses it.

Row counts are checked either way, so a wrong or truncated file fails loudly.

Usage:
    python fetch_data.py                 # local files only
    python fetch_data.py --from-mirror   # also download from the public mirror
"""
import sys
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

BASE_A = "https://raw.githubusercontent.com/Mo-Valery/Maven-Toys-Sales-Analysis-with-Power-Bi/main/"
BASE_B = "https://raw.githubusercontent.com/DaCruzEmanuel/SQL_Sales-analysis/main/Datasets/"

FILES = {
    "sales.csv": (BASE_A + "sales.csv", 829262),
    "products.csv": (BASE_A + "products.csv", 35),
    "stores.csv": (BASE_A + "stores.csv", 50),
    "inventory.csv": (BASE_B + "inventory.csv", 1593),
}

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    allow_mirror = "--from-mirror" in sys.argv[1:]

    missing = [name for name in FILES if not (RAW / name).exists()]
    if missing and not allow_mirror:
        raise SystemExit(
            "Missing " + ", ".join(missing) + f" in {RAW}\n"
            "Download the four tables from https://mavenanalytics.io/data-playground/mexico-toy-sales\n"
            "and save them there, or run `python fetch_data.py --from-mirror` to use a public copy."
        )
    if missing:
        print("Downloading a public copy of the missing tables from a third-party mirror.\n"
              "The official download is the Maven page above; row counts are checked below.")

    for name, (url, expected_rows) in FILES.items():
        dest = RAW / name
        if not dest.exists():
            print(f"downloading {url}")
            req = Request(url, headers={"User-Agent": "portfolio-fetch/1.0"})
            dest.write_bytes(urlopen(req, timeout=300).read())
        rows = len(pd.read_csv(dest))
        if rows != expected_rows:
            raise SystemExit(f"{name}: {rows:,} rows, expected {expected_rows:,}")
        print(f"  ok: {name}: {rows:,} rows")


if __name__ == "__main__":
    main()

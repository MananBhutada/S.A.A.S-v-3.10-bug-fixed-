"""Inspect downloaded Kaggle CSVs and optionally create a Delhi-only copy.

Does not train a model, infer ward mappings, or overwrite source files.
Run after downloading the dataset into data/raw/kaggle/.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd

REQUIRED = {"City", "Datetime", "PM2_5_ugm3", "PM10_ugm3"}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", default="data/raw/kaggle")
    parser.add_argument("--city", default="Delhi")
    parser.add_argument("--output", default="data/processed/delhi_city_hourly.csv")
    parser.add_argument("--write-delhi", action="store_true")
    args = parser.parse_args()
    root = Path(args.input_dir)
    files = sorted(root.rglob("*.csv"))
    if not files:
        raise SystemExit(f"No CSV files found under {root}. Download the Kaggle dataset first.")
    found = False
    for path in files:
        try:
            sample = pd.read_csv(path, nrows=5)
        except Exception as exc:
            print(f"SKIP {path}: {exc}")
            continue
        if not REQUIRED.issubset(set(sample.columns)):
            continue
        found = True
        frame = pd.read_csv(path)
        print(f"\nSOURCE: {path}\nrows={len(frame):,}; columns={len(frame.columns)}")
        print("columns=" + ", ".join(map(str, frame.columns)))
        print("cities=" + ", ".join(sorted(frame["City"].dropna().astype(str).unique())))
        if args.write_delhi:
            selected = frame[frame["City"].astype(str).str.casefold() == args.city.casefold()].copy()
            if selected.empty:
                raise SystemExit(f"No rows found for city label {args.city!r}.")
            selected["Datetime"] = pd.to_datetime(selected["Datetime"], errors="coerce")
            selected = selected.dropna(subset=["Datetime"]).sort_values("Datetime")
            dest = Path(args.output)
            dest.parent.mkdir(parents=True, exist_ok=True)
            selected.to_csv(dest, index=False)
            print(f"WROTE {len(selected):,} rows to {dest}")
    if not found:
        raise SystemExit(f"No CSV contained required fields {sorted(REQUIRED)}. Inspect actual dataset schema.")
    if not args.write_delhi:
        print("\nInspection only. Re-run with --write-delhi to create a filtered copy.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

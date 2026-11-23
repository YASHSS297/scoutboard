from pathlib import Path
import pandas as pd

RAW = Path("data/raw")
FILES = ["players", "appearances", "games", "clubs",
         "competitions", "player_valuations", "transfers"]

for name in FILES:
    path = RAW / f"{name}.csv"
    size_mb = path.stat().st_size / 1e6
    sample = pd.read_csv(path, nrows=3)
    print(f"\n=== {name}.csv  ({size_mb:.1f} MB) ===")
    print("Columns:", list(sample.columns))
    print(sample.head(2).to_string())

    rows = 0
    for chunk in pd.read_csv(path, usecols=[0], chunksize=200_000):
        rows += len(chunk)
    print("Rows:", f"{rows:,}")
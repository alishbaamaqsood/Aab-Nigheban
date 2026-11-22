"""
Data cleaning of the Mendeley Tank 1 data

Turns the 13 raw Excel files into one cleaned, equally spaced CSV that the
interpolation, k-NN and Back End II modules all read.

What field1 is
--------------
field1 = distance (cm) from the ultrasonic sensor down to the water surface.
It rises slowly over days (water being used) and drops suddenly when the
tank is refilled. So:
    water level (cm) = 88 - field1
measured upward from the lowest observed water surface (field1 = 88).

Steps
-----
1. Merge the 13 files (89,397 readings, ~40 s apart), sort by time.
2. Keep readings with 19 <= field1 <= 88 cm (sensor's valid range).
3. Convert to water level.
4. 5-minute MEDIAN (robust to single-reading spikes), labelled at bin centre.
5. Fill gaps of up to 15 minutes linearly; longer gaps stay empty.

Output (team format: time in minutes since `timestamp` of time = 0)
    data/tank1_clean.csv   time,level,timestamp   (5-min, used by the API)
    data/tank1_raw.csv     time,level,timestamp   (valid raw readings, for comparison)

Run once, offline (needs pandas + openpyxl, both included in Anaconda;
the deployed API only reads the CSV, so pandas is not needed there):
    python -m backend.data_cleaning
"""

import glob
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # project root
DATA = os.path.join(ROOT, "data")
MIN_D, MAX_D = 19, 88          # valid sensor distance, cm
STEP = "5min"
MAX_FILL_BINS = 3              # fill gaps up to 3 x 5 min = 15 min


def load_raw(folder: str = DATA) -> pd.DataFrame:
    files = [f for f in glob.glob(os.path.join(folder, "*.xlsx")) if os.path.basename(f)[0].isdigit()]
    if not files:
        sys.exit(f"no numbered .xlsx files in {folder}")
    df = pd.concat([pd.read_excel(f) for f in files], ignore_index=True)
    return df.sort_values("created_at").drop_duplicates("created_at").reset_index(drop=True)


def main():
    raw = load_raw()
    n_all = len(raw)
    raw = raw[(raw.field1 >= MIN_D) & (raw.field1 <= MAX_D)].copy()
    raw["level"] = MAX_D - raw.field1

    t0 = raw.created_at.min().floor(STEP)
    s = raw.set_index("created_at").level.resample(STEP).median()
    s.index = s.index + pd.Timedelta(STEP) / 2                      # bin centre
    s = s.interpolate(limit=MAX_FILL_BINS, limit_area="inside")
    # interpolate(limit=...) also fills the first bins of long gaps; undo that
    raw_bins = raw.set_index("created_at").level.resample(STEP).count()
    raw_bins.index = raw_bins.index + pd.Timedelta(STEP) / 2
    empty = (raw_bins == 0).astype(int)
    run = empty.groupby((empty == 0).cumsum()).transform("sum")
    s[(empty == 1) & (run > MAX_FILL_BINS)] = float("nan")

    minutes = lambda idx: (idx - t0).total_seconds() / 60
    out5 = pd.DataFrame({"time": minutes(s.index), "level": s.round(3).values,
                         "timestamp": s.index.strftime("%Y-%m-%d %H:%M:%S")})
    outr = pd.DataFrame({"time": minutes(pd.DatetimeIndex(raw.created_at)).round(3),
                         "level": raw.level.values,
                         "timestamp": raw.created_at.dt.strftime("%Y-%m-%d %H:%M:%S").values})
    out5.to_csv(os.path.join(DATA, "tank1_clean.csv"), index=False)
    outr.to_csv(os.path.join(DATA, "tank1_raw.csv"), index=False)

    print(f"raw readings: {n_all}, kept in {MIN_D}-{MAX_D} cm: {len(raw)} (removed {n_all - len(raw)})")
    print(f"5-min bins: {len(out5)}, with data: {out5.level.notna().sum()}, empty (long gaps): {out5.level.isna().sum()}")
    print(f"time = 0 at {t0}; level range {out5.level.min()}-{out5.level.max()} cm")


if __name__ == "__main__":
    main()

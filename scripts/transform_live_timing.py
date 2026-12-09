from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "motogp_live_timing_latest.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_FILE = PROCESSED_DIR / "motogp_live_timing_transformed.csv"

INTEGER_COLUMNS = [
    "order", "rider_id", "rider_number", "position",
    "number_of_laps", "last_lap", "status_id", "bike_id",
]
TEXT_COLUMNS = [
    "event_name", "session_name", "session_status", "rider_shortname",
    "rider_name", "rider_surname", "rider_nation", "lap_time",
    "last_lap_time", "status_name", "gap_previous", "team_name",
    "bike_name",
]
REQUIRED_COLUMNS = [
    "fetched_at_utc", "event_name", "session_name", "session_status",
    "order", "rider_id", "rider_number", "rider_shortname", "rider_name",
    "rider_surname", "rider_nation", "position", "lap_time",
    "number_of_laps", "last_lap_time", "last_lap", "status_name",
    "status_id", "gap_first", "gap_previous", "on_pit", "team_name",
    "bike_name", "bike_id",
]


def main():
    print("=" * 65)
    print("MotoGP Live Timing - Data Transformation")
    print("=" * 65)

    if not RAW_FILE.exists():
        raise FileNotFoundError(f"Raw CSV not found: {RAW_FILE}")

    df = pd.read_csv(RAW_FILE, dtype={"gap_previous": "string"})
    missing_columns = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing expected columns: {missing_columns}")

    df = df[REQUIRED_COLUMNS].copy()

    # Normalize timestamp to UTC ISO-8601.
    df["fetched_at_utc"] = pd.to_datetime(
        df["fetched_at_utc"], utc=True, errors="coerce"
    ).dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Convert numeric fields safely; invalid values become null, not zero.
    for column in INTEGER_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce").astype("Int64")

    df["gap_first"] = pd.to_numeric(df["gap_first"], errors="coerce")

    # Keep timing and gap strings intact (e.g. 1'53.940 and 0.531).
    for column in TEXT_COLUMNS:
        df[column] = df[column].astype("string").str.strip()

    # Normalize boolean values.
    df["on_pit"] = (
        df["on_pit"].astype("string").str.strip().str.lower()
        .map({"true": True, "1": True, "yes": True,
              "false": False, "0": False, "no": False})
        .astype("boolean")
    )

    # Remove exact duplicate rider rows within the same snapshot only.
    before = len(df)
    df = df.drop_duplicates(
        subset=["fetched_at_utc", "session_name", "rider_id"],
        keep="last"
    ).sort_values(["fetched_at_utc", "position"], na_position="last")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print("RAW RECORDS:", before)
    print("TRANSFORMED RECORDS:", len(df))
    print("COLUMNS:", len(df.columns))
    print("DUPLICATES REMOVED:", before - len(df))
    print("MISSING VALUES AFTER TRANSFORM:", int(df.isna().sum().sum()))
    print("SESSION:", ", ".join(df["session_name"].dropna().unique()))
    print("STATUS:", ", ".join(df["session_status"].dropna().unique()))
    print("OUTPUT:", OUTPUT_FILE)
    print("\nDATA TYPES:")
    print(df.dtypes.to_string())
    print("\nPREVIEW:")
    print(df.head(3).to_string(index=False))


if __name__ == "__main__":
    main()

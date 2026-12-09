from pathlib import Path

import pandas as pd

from etl.hive_connector import HiveConnector


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

EXCLUDED_SESSION_IDS = [
    "ee5f8b4a-0910-469d-98f0-19b3769cd6d2",
    "c95eb694-faee-43ce-a5f0-7142acf8685e",
    "58452c1f-d739-49a3-aa71-046010b64ff1",
]

OUTPUT_DIR = Path("data/processed")
OUTPUT_FILE = OUTPUT_DIR / "motogp_ml_features.csv"


# --------------------------------------------------
# 2. EXTRACT DATA FROM HIVE
# --------------------------------------------------

print("=" * 60)
print("MOTOGP HISTORICAL FEATURE ENGINEERING")
print("=" * 60)

print("\n[1] Reading data from Hive Data Warehouse...")

df = HiveConnector().get_results()
df.columns = [column.split(".")[-1] for column in df.columns]

print("Hive records:", len(df))


# --------------------------------------------------
# 3. DATA CLEANING FOR MACHINE LEARNING
# --------------------------------------------------

print("\n[2] Preparing ML dataset...")

df = df[
    ~df["session_id"].isin(EXCLUDED_SESSION_IDS)
    & df["position"].notna()
].copy()

df["position"] = pd.to_numeric(df["position"], errors="coerce")
df["points"] = pd.to_numeric(df["points"], errors="coerce")
df["season_year"] = pd.to_numeric(df["season_year"], errors="coerce")

df = df.dropna(
    subset=[
        "position",
        "season_year",
        "session_date",
        "event_id",
        "rider_name",
        "session_type",
    ]
).copy()

df["session_date"] = pd.to_datetime(df["session_date"])

# Target variable: 1 = Top-10, 0 = Not Top-10
df["top_10"] = (df["position"] <= 10).astype(int)

# Ensure one rider record per event and session type
duplicate_count = df.duplicated(
    ["event_id", "session_type", "rider_name"]
).sum()

if duplicate_count > 0:
    raise ValueError(
        f"Found {duplicate_count} duplicate rider-event-session records."
    )

print("Clean ML records:", len(df))
print("Duplicate records:", duplicate_count)


# --------------------------------------------------
# 4. SORT HISTORICAL EVENTS
# --------------------------------------------------

print("\n[3] Sorting events chronologically...")

df = df.sort_values(
    [
        "rider_name",
        "session_type",
        "session_date",
        "event_id",
    ]
).reset_index(drop=True)

history_groups = df.groupby(
    ["rider_name", "session_type"],
    sort=False,
)


# --------------------------------------------------
# 5. BUILD HISTORICAL FEATURES
# --------------------------------------------------

print("\n[4] Building historical performance features...")

# Only previous events are used.
# Current event results are excluded using shift(1).

df["previous_position_mean"] = history_groups["position"].transform(
    lambda values: values.shift(1).expanding(min_periods=1).mean()
)

df["previous_points_mean"] = history_groups["points"].transform(
    lambda values: values.shift(1).expanding(min_periods=1).mean()
)

df["previous_top10_rate"] = history_groups["top_10"].transform(
    lambda values: values.shift(1).expanding(min_periods=1).mean()
)

df["previous_events_count"] = history_groups.cumcount()

# Riders with no previous event history receive zero values.
history_columns = [
    "previous_position_mean",
    "previous_points_mean",
    "previous_top10_rate",
]

df[history_columns] = df[history_columns].fillna(0)

df["has_previous_history"] = (
    df["previous_events_count"] > 0
).astype(int)


# --------------------------------------------------
# 6. CHRONOLOGICAL DATA SPLIT
# --------------------------------------------------

print("\n[5] Assigning chronological dataset splits...")

df["dataset_split"] = "UNASSIGNED"

df.loc[
    df["season_year"].between(2020, 2024),
    "dataset_split",
] = "TRAIN"

df.loc[
    df["season_year"] == 2025,
    "dataset_split",
] = "VALIDATION"

df.loc[
    df["season_year"] == 2026,
    "dataset_split",
] = "TEST"

df = df[df["dataset_split"] != "UNASSIGNED"].copy()


# --------------------------------------------------
# 7. SELECT ML FEATURES AND OUTPUT
# --------------------------------------------------

# Do not include current-event finishing results as predictors.
# Position is retained only for reference, not as an input feature.

output_columns = [
    "season_year",
    "event_name",
    "event_id",
    "session_date",
    "session_type",
    "rider_name",
    "constructor_name",
    "team_name",
    "circuit_name",
    "position",
    "top_10",
    "previous_position_mean",
    "previous_points_mean",
    "previous_top10_rate",
    "previous_events_count",
    "has_previous_history",
    "dataset_split",
]

result = df[output_columns].copy()

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
result.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")


# --------------------------------------------------
# 8. VALIDATION REPORT
# --------------------------------------------------

print("\n[6] Feature engineering completed.")

print("\nDataset summary:")
print("Total records:", len(result))
print("Total columns:", len(result.columns))

print("\nTarget distribution:")
print(result["top_10"].value_counts().sort_index())

print("\nDataset split:")
print(result["dataset_split"].value_counts())

print("\nHistorical feature preview:")
print(
    result[
        [
            "rider_name",
            "session_type",
            "previous_position_mean",
            "previous_points_mean",
            "previous_top10_rate",
            "previous_events_count",
        ]
    ].head(10).to_string(index=False)
)

print("\nMissing values in historical features:")
print(result[history_columns].isna().sum())

print("\nOutput file:", OUTPUT_FILE.resolve())
print("\nFEATURE ENGINEERING SUCCESSFUL")

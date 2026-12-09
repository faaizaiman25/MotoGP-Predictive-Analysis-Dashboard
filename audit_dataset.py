
import pandas as pd
import json
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data" / "raw" / "motogp_historical_2020_2026.csv"
OUTPUT_DIR = BASE_DIR / "documentation" / "audit"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("MOTOGP FYP - DATASET AUDIT")
print("=" * 65)

# Check file
if not DATA_FILE.exists():
    raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

# Load dataset
df = pd.read_csv(DATA_FILE, low_memory=False)

# Basic information
print("\n1. DATASET INFORMATION")
print("-" * 65)
print(f"Filename       : {DATA_FILE.name}")
print(f"Total records  : {len(df):,}")
print(f"Total columns  : {len(df.columns)}")
print(f"File size      : {DATA_FILE.stat().st_size:,} bytes")

# Column information
print("\n2. COLUMN NAMES")
print("-" * 65)

for number, column in enumerate(df.columns, 1):
    print(f"{number:02d}. {column}")

# Data types
print("\n3. DATA TYPES")
print("-" * 65)
print(df.dtypes.to_string())

# Missing values
print("\n4. MISSING VALUES")
print("-" * 65)

missing = df.isnull().sum()
missing_report = pd.DataFrame({
    "column": missing.index,
    "missing_count": missing.values,
    "missing_percentage": (
        missing.values / len(df) * 100
    ).round(2)
})

print(missing_report.to_string(index=False))

missing_report.to_csv(
    OUTPUT_DIR / "missing_values.csv",
    index=False
)

# Duplicate records
print("\n5. DUPLICATE RECORDS")
print("-" * 65)

duplicates = int(df.duplicated().sum())
print(f"Duplicate rows: {duplicates:,}")

# Season distribution
print("\n6. RECORDS BY SEASON")
print("-" * 65)

if "season_year" in df.columns:
    season_counts = df["season_year"].value_counts().sort_index()
    print(season_counts.to_string())

    season_counts.to_csv(
        OUTPUT_DIR / "season_distribution.csv"
    )
else:
    print("season_year column not found.")

# Session distribution
print("\n7. RECORDS BY SESSION TYPE")
print("-" * 65)

if "session_type" in df.columns:
    session_counts = df["session_type"].value_counts(dropna=False)
    print(session_counts.to_string())

    session_counts.to_csv(
        OUTPUT_DIR / "session_distribution.csv"
    )
else:
    print("session_type column not found.")

# Rider analysis
print("\n8. RIDER ANALYSIS")
print("-" * 65)

rider_candidates = [
    "rider_name",
    "rider",
    "rider_full_name",
    "rider_id"
]

rider_column = next(
    (column for column in rider_candidates if column in df.columns),
    None
)

if rider_column:
    print(f"Rider column: {rider_column}")
    print(f"Unique riders: {df[rider_column].nunique(dropna=True)}")
else:
    print("Rider column not identified.")

# Save audit summary
summary = {
    "filename": DATA_FILE.name,
    "total_records": int(len(df)),
    "total_columns": int(len(df.columns)),
    "file_size_bytes": int(DATA_FILE.stat().st_size),
    "duplicate_records": duplicates,
    "unique_riders": (
        int(df[rider_column].nunique(dropna=True))
        if rider_column else None
    ),
    "missing_values_total": int(df.isnull().sum().sum()),
    "columns": df.columns.tolist()
}

with open(
    OUTPUT_DIR / "audit_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4)

print("\n" + "=" * 65)
print("DATASET AUDIT COMPLETED")
print(f"Reports saved in: {OUTPUT_DIR}")
print("=" * 65)

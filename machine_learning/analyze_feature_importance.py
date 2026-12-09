from pathlib import Path

import joblib
import pandas as pd

from sklearn.inspection import permutation_importance


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

DATA_FILE = Path("data/processed/motogp_ml_features.csv")
MODEL_FILE = Path("machine_learning/models/best_model.joblib")
OUTPUT_DIR = Path("machine_learning/evaluation")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FEATURES = [
    "previous_position_mean",
    "previous_points_mean",
    "previous_top10_rate",
    "previous_events_count",
    "has_previous_history",
    "season_year",
    "session_type",
    "rider_name",
    "constructor_name",
    "team_name",
    "circuit_name",
]


# --------------------------------------------------
# 2. LOAD DATA AND MODEL
# --------------------------------------------------

print("=" * 60)
print("MOTOGP FEATURE IMPORTANCE ANALYSIS")
print("=" * 60)

df = pd.read_csv(DATA_FILE)

test = df[df["dataset_split"] == "TEST"].copy()

model = joblib.load(MODEL_FILE)

X_test = test[FEATURES]
y_test = test["top_10"]

print("\nTEST records:", len(test))
print("Loaded model:", MODEL_FILE)


# --------------------------------------------------
# 3. DECISION TREE FEATURE IMPORTANCE
# --------------------------------------------------

print("\n[1] Calculating Decision Tree Feature Importance...")

preprocessor = model.named_steps["preprocessor"]
classifier = model.named_steps["classifier"]

feature_names = preprocessor.get_feature_names_out()

tree_importance = pd.DataFrame({
    "feature": feature_names,
    "importance": classifier.feature_importances_,
})

tree_importance = tree_importance.sort_values(
    "importance",
    ascending=False,
).reset_index(drop=True)

tree_file = (
    OUTPUT_DIR / "decision_tree_feature_importance.csv"
)

tree_importance.to_csv(tree_file, index=False)


# --------------------------------------------------
# 4. PERMUTATION IMPORTANCE
# --------------------------------------------------

print("\n[2] Calculating Permutation Importance...")

permutation_result = permutation_importance(
    model,
    X_test,
    y_test,
    n_repeats=10,
    random_state=42,
    scoring="f1",
    n_jobs=-1,
)

permutation_df = pd.DataFrame({
    "feature": FEATURES,
    "importance_mean": permutation_result.importances_mean,
    "importance_std": permutation_result.importances_std,
})

permutation_df = permutation_df.sort_values(
    "importance_mean",
    ascending=False,
).reset_index(drop=True)

permutation_file = (
    OUTPUT_DIR / "permutation_feature_importance.csv"
)

permutation_df.to_csv(permutation_file, index=False)


# --------------------------------------------------
# 5. DISPLAY RESULTS
# --------------------------------------------------

print("\n[3] TOP 15 DECISION TREE FEATURES")

print(
    tree_importance.head(15).to_string(index=False)
)

print("\n[4] PERMUTATION IMPORTANCE")

print(
    permutation_df.to_string(index=False)
)

print("\nSaved files:")
print(tree_file)
print(permutation_file)

print("\nFEATURE IMPORTANCE ANALYSIS COMPLETED")

from pathlib import Path

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
)

from xgboost import XGBClassifier


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

DATA_FILE = Path("data/processed/motogp_ml_features.csv")
MODEL_DIR = Path("machine_learning/models")
EVALUATION_DIR = Path("machine_learning/evaluation")

MODEL_DIR.mkdir(parents=True, exist_ok=True)
EVALUATION_DIR.mkdir(parents=True, exist_ok=True)

NUMERIC_FEATURES = [
    "previous_position_mean",
    "previous_points_mean",
    "previous_top10_rate",
    "previous_events_count",
    "has_previous_history",
    "season_year",
]

CATEGORICAL_FEATURES = [
    "session_type",
    "rider_name",
    "constructor_name",
    "team_name",
    "circuit_name",
]

FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "top_10"

RANDOM_STATE = 42


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

print("=" * 65)
print("MOTOGP MACHINE LEARNING MODEL TRAINING")
print("=" * 65)

df = pd.read_csv(DATA_FILE)

print("\n[1] Dataset loaded:", len(df), "records")

train = df[df["dataset_split"] == "TRAIN"].copy()
validation = df[df["dataset_split"] == "VALIDATION"].copy()
test = df[df["dataset_split"] == "TEST"].copy()

X_train = train[FEATURES]
y_train = train[TARGET]

X_validation = validation[FEATURES]
y_validation = validation[TARGET]

X_test = test[FEATURES]
y_test = test[TARGET]

print("Training records:", len(train))
print("Validation records:", len(validation))
print("Testing records:", len(test))


# --------------------------------------------------
# 3. PREPROCESSING
# --------------------------------------------------

def create_preprocessor():

    numeric_transformer = StandardScaler(with_mean=False)

    categorical_transformer = OneHotEncoder(
        handle_unknown="ignore",
        sparse_output=True,
    )

    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_transformer, NUMERIC_FEATURES),
            ("categorical", categorical_transformer, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )


# --------------------------------------------------
# 4. DEFINE FOUR MODELS
# --------------------------------------------------

models = {
    "Logistic Regression": LogisticRegression(
        max_iter=2000,
        random_state=RANDOM_STATE,
    ),

    "Decision Tree": DecisionTreeClassifier(
        max_depth=8,
        min_samples_split=10,
        class_weight="balanced",
        random_state=RANDOM_STATE,
    ),

    "Random Forest": RandomForestClassifier(
        n_estimators=400,
        max_depth=12,
        min_samples_split=5,
        class_weight="balanced_subsample",
        random_state=RANDOM_STATE,
        n_jobs=-1,
    ),

    "XGBoost": XGBClassifier(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        objective="binary:logistic",
        eval_metric="logloss",
        random_state=RANDOM_STATE,
        n_jobs=-1,
    ),
}


# --------------------------------------------------
# 5. METRIC FUNCTION
# --------------------------------------------------

def calculate_metrics(y_true, predictions, probabilities):

    return {
        "accuracy": accuracy_score(y_true, predictions),
        "precision": precision_score(
            y_true, predictions, zero_division=0
        ),
        "recall": recall_score(
            y_true, predictions, zero_division=0
        ),
        "f1": f1_score(
            y_true, predictions, zero_division=0
        ),
        "roc_auc": roc_auc_score(
            y_true, probabilities
        ),
    }


# --------------------------------------------------
# 6. TRAIN AND VALIDATE MODELS
# --------------------------------------------------

print("\n[2] Training four machine learning models...")

validation_results = []
trained_models = {}

for model_name, classifier in models.items():

    print("\nTraining:", model_name)

    pipeline = Pipeline(
        steps=[
            ("preprocessor", create_preprocessor()),
            ("classifier", classifier),
        ]
    )

    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_validation)
    probabilities = pipeline.predict_proba(X_validation)[:, 1]

    metrics = calculate_metrics(
        y_validation,
        predictions,
        probabilities,
    )

    result = {
        "model": model_name,
        "dataset": "VALIDATION",
        **metrics,
    }

    validation_results.append(result)
    trained_models[model_name] = pipeline

    print(
        f"Accuracy: {metrics['accuracy']:.4f} | "
        f"Precision: {metrics['precision']:.4f} | "
        f"Recall: {metrics['recall']:.4f} | "
        f"F1: {metrics['f1']:.4f} | "
        f"ROC-AUC: {metrics['roc_auc']:.4f}"
    )

    model_filename = (
        model_name.lower().replace(" ", "_") + ".joblib"
    )

    joblib.dump(
        pipeline,
        MODEL_DIR / model_filename,
    )


# --------------------------------------------------
# 7. SELECT BEST MODEL USING VALIDATION F1
# --------------------------------------------------

print("\n[3] Comparing validation performance...")

validation_df = pd.DataFrame(validation_results)

validation_df = validation_df.sort_values(
    ["f1", "roc_auc"],
    ascending=False,
).reset_index(drop=True)

validation_file = (
    EVALUATION_DIR / "model_comparison_validation.csv"
)

validation_df.to_csv(validation_file, index=False)

print(validation_df.to_string(index=False))

best_model_name = validation_df.iloc[0]["model"]

print("\nBest model:", best_model_name)
print("Selection criteria: Validation F1-score")


# --------------------------------------------------
# 8. REFIT BEST MODEL USING TRAIN + VALIDATION
# --------------------------------------------------

print("\n[4] Refitting best model using TRAIN + VALIDATION...")

final_training_data = pd.concat(
    [train, validation],
    ignore_index=True,
)

X_final_train = final_training_data[FEATURES]
y_final_train = final_training_data[TARGET]

best_pipeline = Pipeline(
    steps=[
        ("preprocessor", create_preprocessor()),
        ("classifier", models[best_model_name]),
    ]
)

best_pipeline.fit(X_final_train, y_final_train)

final_model_file = MODEL_DIR / "best_model.joblib"

joblib.dump(best_pipeline, final_model_file)


# --------------------------------------------------
# 9. FINAL TEST EVALUATION
# --------------------------------------------------

print("\n[5] Evaluating best model on TEST 2026...")

test_predictions = best_pipeline.predict(X_test)
test_probabilities = best_pipeline.predict_proba(X_test)[:, 1]

test_metrics = calculate_metrics(
    y_test,
    test_predictions,
    test_probabilities,
)

test_result = {
    "model": best_model_name,
    "dataset": "TEST_2026",
    **test_metrics,
}

test_file = EVALUATION_DIR / "best_model_test_2026.csv"

pd.DataFrame([test_result]).to_csv(
    test_file,
    index=False,
)

prediction_file = (
    EVALUATION_DIR / "test_2026_predictions.csv"
)

pd.DataFrame({
    "actual_top_10": y_test.to_numpy(),
    "predicted_top_10": test_predictions,
    "probability_top_10": test_probabilities,
}).to_csv(prediction_file, index=False)


# --------------------------------------------------
# 10. FINAL REPORT
# --------------------------------------------------

print("\n" + "=" * 65)
print("MACHINE LEARNING TRAINING COMPLETED")
print("=" * 65)

print("\nSelected model:", best_model_name)

print("\nFinal TEST 2026 metrics:")

for metric, value in test_metrics.items():
    print(f"{metric.upper():12s}: {value:.4f}")

print("\nSaved model:", final_model_file)
print("Validation comparison:", validation_file)
print("Test evaluation:", test_file)
print("Test predictions:", prediction_file)

print("\nALL FOUR MODELS TRAINED SUCCESSFULLY")

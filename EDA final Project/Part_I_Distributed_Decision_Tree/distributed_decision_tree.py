
# ============================================================
# PART I - DISTRIBUTED DECISION TREE CLASSIFICATION
# MEDICARE DISTRIBUTED DATA WAREHOUSE
#
# FINAL TUNED DECISION TREE
# Citus PostgreSQL + Python + Scikit-learn
# ============================================================

import os
from pathlib import Path

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import psycopg2

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier, plot_tree

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay,
)


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# Save final tuned results in a separate folder.
# This preserves the existing outputs and tuning_outputs.
OUTPUT_DIR = BASE_DIR / "final_tuned_outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

NUMERIC_FEATURES = [
    "total_discharges",
    "reporting_year",
]

CATEGORICAL_FEATURES = [
    "drg_code",
    "state_abbreviation",
    "provider_volume_band",
]

FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

TARGET = "payment_band"

CLASS_LABELS = [
    "Low",
    "Medium",
    "High",
]


# ============================================================
# 2. BEST HYPERPARAMETERS FROM TUNING
# ============================================================

MAX_DEPTH = None

MIN_SAMPLES_SPLIT = 100

MIN_SAMPLES_LEAF = 5

CRITERION = "entropy"

CLASS_WEIGHT = None

print("=" * 65)
print("PART I - DISTRIBUTED DECISION TREE CLASSIFICATION")
print("FINAL TUNED MODEL")
print("=" * 65)


# ============================================================
# 3. CONNECT TO CITUS POSTGRESQL
# ============================================================

print("\n[1/8] Connecting to Citus PostgreSQL...")

password = os.environ.get("CITUS_DB_PASSWORD")

if not password:
    raise RuntimeError(
        "CITUS_DB_PASSWORD is not set. "
        "Set it in PowerShell before running."
    )

connection = psycopg2.connect(
    host="localhost",
    port=5435,
    dbname="medicare_distributed_dw",
    user="postgres",
    password=password,
    sslmode="disable",
)

query = """
SELECT
    f.fact_key,
    f.total_discharges,
    f.provider_volume_band,
    f.payment_band,
    d.drg_code,
    g.state_abbreviation,
    y.reporting_year

FROM dw.fact_medicare AS f

LEFT JOIN dw.dim_drg AS d
    ON f.drg_key = d.drg_key

LEFT JOIN dw.dim_geography AS g
    ON f.geography_key = g.geography_key

LEFT JOIN dw.dim_year AS y
    ON f.year_key = y.year_key

ORDER BY f.fact_key
"""

try:
    with connection.cursor() as cursor:

        cursor.execute(query)

        records = cursor.fetchall()

        columns = [
            description[0]
            for description in cursor.description
        ]

finally:
    connection.close()

df = pd.DataFrame(
    records,
    columns=columns,
)

print("Extracted records:", len(df))

if df.empty:
    raise ValueError(
        "No records were extracted from Citus."
    )


# ============================================================
# 4. DATA PREPROCESSING
# ============================================================

print("\n[2/8] Preparing classification dataset...")

df[TARGET] = (
    df[TARGET]
    .astype("string")
    .str.strip()
)

df = df[
    df[TARGET].isin(CLASS_LABELS)
].copy()

if df.empty:
    raise ValueError(
        "No valid payment band records found."
    )

for column in NUMERIC_FEATURES:

    df[column] = pd.to_numeric(
        df[column],
        errors="coerce",
    )

for column in CATEGORICAL_FEATURES:

    df[column] = (
        df[column]
        .astype("string")
        .fillna("Unknown")
        .str.strip()
        .replace("", "Unknown")
        .astype(str)
    )

X = df[FEATURES]

y = df[TARGET].astype(str)

print("\nPAYMENT BAND DISTRIBUTION")
print(y.value_counts().to_string())

print("\nTotal valid records:", len(df))


# ============================================================
# 5. TRAIN-TEST SPLIT
# ============================================================

print("\n[3/8] Splitting training and testing data...")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=RANDOM_STATE,
    stratify=y,
)

print("Training records:", len(X_train))
print("Testing records:", len(X_test))


# ============================================================
# 6. PREPROCESSING PIPELINE
# ============================================================

numeric_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(
                strategy="median"
            ),
        ),
    ]
)

categorical_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(
                strategy="most_frequent"
            ),
        ),
        (
            "encoder",
            OneHotEncoder(
                handle_unknown="ignore"
            ),
        ),
    ]
)

preprocessor = ColumnTransformer(
    transformers=[
        (
            "numeric",
            numeric_transformer,
            NUMERIC_FEATURES,
        ),
        (
            "categorical",
            categorical_transformer,
            CATEGORICAL_FEATURES,
        ),
    ]
)


# ============================================================
# 7. FINAL TUNED DECISION TREE MODEL
# ============================================================

print("\n[4/8] Training Final Tuned Decision Tree...")

model = Pipeline(
    steps=[
        (
            "preprocessor",
            preprocessor,
        ),
        (
            "classifier",
            DecisionTreeClassifier(
                max_depth=MAX_DEPTH,
                min_samples_split=MIN_SAMPLES_SPLIT,
                min_samples_leaf=MIN_SAMPLES_LEAF,
                criterion=CRITERION,
                class_weight=CLASS_WEIGHT,
                random_state=RANDOM_STATE,
            ),
        ),
    ]
)

model.fit(
    X_train,
    y_train,
)

train_predictions = model.predict(X_train)

test_predictions = model.predict(X_test)


# ============================================================
# 8. MODEL EVALUATION
# ============================================================

print("\n[5/8] Evaluating classification performance...")

train_accuracy = accuracy_score(
    y_train,
    train_predictions,
)

test_accuracy = accuracy_score(
    y_test,
    test_predictions,
)

balanced_accuracy = balanced_accuracy_score(
    y_test,
    test_predictions,
)

weighted_precision = precision_score(
    y_test,
    test_predictions,
    average="weighted",
    zero_division=0,
)

weighted_recall = recall_score(
    y_test,
    test_predictions,
    average="weighted",
    zero_division=0,
)

weighted_f1 = f1_score(
    y_test,
    test_predictions,
    average="weighted",
    zero_division=0,
)

macro_f1 = f1_score(
    y_test,
    test_predictions,
    average="macro",
    zero_division=0,
)

metrics_df = pd.DataFrame(
    [
        {
            "Model": "Final Tuned Decision Tree",
            "Training Accuracy": train_accuracy,
            "Testing Accuracy": test_accuracy,
            "Balanced Accuracy": balanced_accuracy,
            "Precision Weighted": weighted_precision,
            "Recall Weighted": weighted_recall,
            "F1 Weighted": weighted_f1,
            "F1 Macro": macro_f1,
        }
    ]
)

metrics_df.to_csv(
    OUTPUT_DIR / "decision_tree_metrics.csv",
    index=False,
)

print("\nFINAL TUNED DECISION TREE RESULTS")

print(
    metrics_df.to_string(index=False)
)

report = classification_report(
    y_test,
    test_predictions,
    labels=CLASS_LABELS,
    zero_division=0,
)

print("\nCLASSIFICATION REPORT")

print(report)


# ============================================================
# 9. SAVE PREDICTIONS
# ============================================================

print("\n[6/8] Saving predictions...")

predictions_df = pd.DataFrame(
    {
        "fact_key": df.loc[
            X_test.index,
            "fact_key",
        ].values,
        "actual_payment_band": y_test.values,
        "predicted_payment_band": test_predictions,
    }
)

predictions_df["correct_prediction"] = (
    predictions_df["actual_payment_band"]
    == predictions_df["predicted_payment_band"]
)

predictions_df.to_csv(
    OUTPUT_DIR / "decision_tree_predictions.csv",
    index=False,
)


# ============================================================
# 10. CONFUSION MATRIX
# ============================================================

print("\n[7/8] Generating final charts...")

cm = confusion_matrix(
    y_test,
    test_predictions,
    labels=CLASS_LABELS,
)

disp = ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=CLASS_LABELS,
)

fig, ax = plt.subplots(
    figsize=(9, 7)
)

disp.plot(
    ax=ax,
    cmap="Blues",
    values_format="d",
)

ax.set_title(
    "Final Tuned Decision Tree - Confusion Matrix"
)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "confusion_matrix.png",
    dpi=200,
    bbox_inches="tight",
)

plt.close()


# ============================================================
# 11. FEATURE IMPORTANCE
# ============================================================

feature_names = (
    model.named_steps["preprocessor"]
    .get_feature_names_out()
)

classifier = model.named_steps["classifier"]

importances = classifier.feature_importances_

importance_df = pd.DataFrame(
    {
        "feature": feature_names,
        "importance": importances,
    }
)

importance_df = importance_df.sort_values(
    "importance",
    ascending=False,
).reset_index(drop=True)

importance_df.to_csv(
    OUTPUT_DIR / "feature_importance.csv",
    index=False,
)

top_features = importance_df.head(15).iloc[::-1]

plt.figure(
    figsize=(12, 8)
)

plt.barh(
    top_features["feature"],
    top_features["importance"],
)

plt.xlabel("Feature Importance")

plt.title(
    "Top 15 Features - Final Tuned Decision Tree"
)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "feature_importance.png",
    dpi=200,
    bbox_inches="tight",
)

plt.close()


# ============================================================
# 12. DECISION TREE VISUALIZATION
# ============================================================

fig, ax = plt.subplots(
    figsize=(24, 12)
)

plot_tree(
    classifier,
    feature_names=feature_names,
    class_names=[
        str(value)
        for value in classifier.classes_
    ],
    filled=True,
    rounded=True,
    max_depth=3,
    fontsize=8,
    ax=ax,
)

ax.set_title(
    "Final Tuned Medicare Decision Tree - First Four Levels"
)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "decision_tree_visualization.png",
    dpi=200,
    bbox_inches="tight",
)

plt.close()


# ============================================================
# 13. ACTUAL VS PREDICTED PAYMENT BANDS
# ============================================================

actual_counts = (
    y_test.value_counts()
    .reindex(CLASS_LABELS, fill_value=0)
)

predicted_counts = (
    pd.Series(test_predictions)
    .value_counts()
    .reindex(CLASS_LABELS, fill_value=0)
)

comparison = pd.DataFrame(
    {
        "Actual": actual_counts,
        "Predicted": predicted_counts,
    }
)

ax = comparison.plot(
    kind="bar",
    figsize=(10, 6),
)

ax.set_title(
    "Final Tuned Decision Tree - Actual vs Predicted"
)

ax.set_xlabel("Payment Band")
ax.set_ylabel("Number of Records")

plt.xticks(rotation=0)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "actual_vs_predicted_bands.png",
    dpi=200,
    bbox_inches="tight",
)

plt.close()


# ============================================================
# 14. MODEL COMPARISON
# ============================================================

# Previous results from completed experiments.
baseline_accuracy = 0.5672
baseline_weighted_f1 = 0.472877

balanced_model_accuracy = 0.48725
balanced_model_weighted_f1 = 0.488184

comparison_df = pd.DataFrame(
    [
        {
            "Model": "Original Decision Tree",
            "Testing Accuracy": baseline_accuracy,
            "Weighted F1": baseline_weighted_f1,
        },
        {
            "Model": "Balanced Decision Tree",
            "Testing Accuracy": balanced_model_accuracy,
            "Weighted F1": balanced_model_weighted_f1,
        },
        {
            "Model": "Final Tuned Decision Tree",
            "Testing Accuracy": test_accuracy,
            "Weighted F1": weighted_f1,
        },
    ]
)

comparison_df.to_csv(
    OUTPUT_DIR / "model_comparison.csv",
    index=False,
)

print("\nMODEL COMPARISON")

print(
    comparison_df.to_string(index=False)
)

ax = comparison_df.set_index("Model")[
    ["Testing Accuracy", "Weighted F1"]
].plot(
    kind="bar",
    figsize=(12, 7),
)

ax.set_title(
    "Comparison of Three Decision Tree Models"
)

ax.set_ylabel("Score")
ax.set_ylim(0, 1)

plt.xticks(rotation=0)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "model_comparison.png",
    dpi=200,
    bbox_inches="tight",
)

plt.close()


# ============================================================
# 15. SAVE FINAL SUMMARY
# ============================================================

print("\n[8/8] Writing final summary report...")

summary = f"""
PART I - DISTRIBUTED DECISION TREE CLASSIFICATION
=================================================

Architecture: Citus PostgreSQL Distributed DW
Database: medicare_distributed_dw

FINAL MODEL
-----------
Tuned Decision Tree Classifier

DATASET
-------
Total valid records: {len(df)}
Training records: {len(X_train)}
Testing records: {len(X_test)}

TARGET
------
{TARGET}

FEATURES
--------
{", ".join(FEATURES)}

BEST HYPERPARAMETERS
--------------------
max_depth: {MAX_DEPTH}
min_samples_split: {MIN_SAMPLES_SPLIT}
min_samples_leaf: {MIN_SAMPLES_LEAF}
criterion: {CRITERION}
class_weight: {CLASS_WEIGHT}
random_state: {RANDOM_STATE}

FINAL MODEL RESULTS
-------------------
Training Accuracy: {train_accuracy:.4f}
Testing Accuracy: {test_accuracy:.4f}
Balanced Accuracy: {balanced_accuracy:.4f}
Weighted Precision: {weighted_precision:.4f}
Weighted Recall: {weighted_recall:.4f}
Weighted F1 Score: {weighted_f1:.4f}
Macro F1 Score: {macro_f1:.4f}

CLASSIFICATION REPORT
---------------------
{report}

MODEL COMPARISON
----------------
{comparison_df.to_string(index=False)}

VALIDATION NOTES
----------------
The hyperparameters were selected using
3-fold cross-validation on the training data.

The final evaluation uses a stratified
80/20 random record-level split.

Results should not be interpreted as
performance on unseen hospitals or
future reporting years without
additional validation.

OUTPUT FILES
------------
1. decision_tree_metrics.csv
2. decision_tree_predictions.csv
3. feature_importance.csv
4. confusion_matrix.png
5. feature_importance.png
6. decision_tree_visualization.png
7. actual_vs_predicted_bands.png
8. model_comparison.csv
9. model_comparison.png
10. decision_tree_summary.txt
"""

(OUTPUT_DIR / "decision_tree_summary.txt").write_text(
    summary,
    encoding="utf-8",
)

print(summary)

print("=" * 65)
print("SUCCESS: FINAL TUNED DECISION TREE COMPLETED!")
print("=" * 65)

print("\nFinal outputs saved to:")
print(OUTPUT_DIR)

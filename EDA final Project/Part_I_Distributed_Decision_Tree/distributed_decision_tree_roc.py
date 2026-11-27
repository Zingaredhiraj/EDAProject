
# ============================================================
# PART I - DISTRIBUTED DECISION TREE CLASSIFICATION
# MULTICLASS ROC CURVE AND AUC ANALYSIS
# Citus PostgreSQL + Scikit-learn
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
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import label_binarize

from sklearn.metrics import (
    roc_curve,
    auc,
    roc_auc_score,
    accuracy_score,
)


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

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
# 2. CONNECT TO CITUS POSTGRESQL
# ============================================================

print("=" * 65)
print("PART I - DISTRIBUTED DECISION TREE ROC ANALYSIS")
print("=" * 65)

print("\n[1/6] Connecting to Citus PostgreSQL...")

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
# 3. PREPARE DATA
# ============================================================

print("\n[2/6] Preparing classification dataset...")

df[TARGET] = (
    df[TARGET]
    .astype("string")
    .str.strip()
)

df = df[
    df[TARGET].isin(CLASS_LABELS)
].copy()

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

print("Valid records:", len(df))

print("\nPayment Band Distribution:")
print(y.value_counts().to_string())


# ============================================================
# 4. TRAIN-TEST SPLIT
# ============================================================

print("\n[3/6] Splitting training and testing data...")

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
# 5. FINAL TUNED DECISION TREE
# ============================================================

print("\n[4/6] Training final tuned Decision Tree...")

numeric_transformer = SimpleImputer(
    strategy="median"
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

model = Pipeline(
    steps=[
        (
            "preprocessor",
            preprocessor,
        ),
        (
            "classifier",
            DecisionTreeClassifier(
                max_depth=None,
                min_samples_split=100,
                min_samples_leaf=5,
                criterion="entropy",
                class_weight=None,
                random_state=RANDOM_STATE,
            ),
        ),
    ]
)

model.fit(
    X_train,
    y_train,
)

predictions = model.predict(X_test)

probabilities = model.predict_proba(X_test)

accuracy = accuracy_score(
    y_test,
    predictions,
)

print(
    "\nTesting Accuracy:",
    round(accuracy * 100, 2),
    "%"
)

# Ensure that the ROC evaluation uses the actual
# class order returned by the trained classifier.
model_classes = list(
    model.named_steps["classifier"].classes_
)

print("Model classes:", model_classes)


# ============================================================
# 6. MULTICLASS ROC CURVE - ONE VS REST
# ============================================================

print("\n[5/6] Calculating ROC curves and AUC scores...")

y_test_binary = label_binarize(
    y_test,
    classes=model_classes,
)

plt.figure(
    figsize=(11, 8)
)

roc_results = []

for i, class_name in enumerate(model_classes):

    fpr, tpr, thresholds = roc_curve(
        y_test_binary[:, i],
        probabilities[:, i],
    )

    class_auc = auc(
        fpr,
        tpr,
    )

    roc_results.append(
        {
            "Payment Band": class_name,
            "ROC AUC": class_auc,
        }
    )

    plt.plot(
        fpr,
        tpr,
        linewidth=2,
        label=f"{class_name} (AUC = {class_auc:.4f})",
    )

    print(
        f"{class_name} ROC AUC: {class_auc:.4f}"
    )


# Calculate macro-average multiclass ROC AUC.
macro_auc = roc_auc_score(
    y_test,
    probabilities,
    labels=model_classes,
    multi_class="ovr",
    average="macro",
)

weighted_auc = roc_auc_score(
    y_test,
    probabilities,
    labels=model_classes,
    multi_class="ovr",
    average="weighted",
)

print("\nMacro-average ROC AUC:", round(macro_auc, 4))
print("Weighted ROC AUC:", round(weighted_auc, 4))

plt.plot(
    [0, 1],
    [0, 1],
    linestyle="--",
    color="gray",
    label="Random Classifier (AUC = 0.50)",
)

plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")

plt.title(
    "Final Tuned Decision Tree - Multiclass ROC Curve (OvR)"
)

plt.legend(loc="lower right")
plt.grid(alpha=0.3)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "roc_curve_multiclass.png",
    dpi=200,
    bbox_inches="tight",
)

plt.close()


# ============================================================
# 7. SAVE ROC AUC RESULTS
# ============================================================

print("\n[6/6] Saving ROC results...")

roc_results.append(
    {
        "Payment Band": "Macro Average",
        "ROC AUC": macro_auc,
    }
)

roc_results.append(
    {
        "Payment Band": "Weighted Average",
        "ROC AUC": weighted_auc,
    }
)

roc_df = pd.DataFrame(roc_results)

roc_df.to_csv(
    OUTPUT_DIR / "roc_auc_scores.csv",
    index=False,
)

summary = f"""
PART I - DISTRIBUTED DECISION TREE ROC ANALYSIS
================================================

Model: Final Tuned Decision Tree

Total Records: {len(df)}
Training Records: {len(X_train)}
Testing Records: {len(X_test)}

Testing Accuracy: {accuracy:.4f}

ROC AUC SCORES
--------------
{roc_df.to_string(index=False)}

METHOD
------
Multiclass One-vs-Rest (OvR) ROC Analysis.

Predicted class probabilities were obtained
using the Decision Tree predict_proba method.

The model was trained using the same
hyperparameters and random train-test split
as the final tuned classification experiment.

OUTPUT FILES
------------
roc_curve_multiclass.png
roc_auc_scores.csv
roc_analysis_summary.txt
"""

(OUTPUT_DIR / "roc_analysis_summary.txt").write_text(
    summary,
    encoding="utf-8",
)

print("\nROC AUC RESULTS")
print(roc_df.to_string(index=False))

print("\n" + "=" * 65)
print("SUCCESS: MULTICLASS ROC ANALYSIS COMPLETED!")
print("=" * 65)

print("\nResults saved to:")
print(OUTPUT_DIR)

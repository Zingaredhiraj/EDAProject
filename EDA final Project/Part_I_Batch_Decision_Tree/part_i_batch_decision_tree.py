
# ============================================================
# PART I - BATCH DECISION TREE CLASSIFICATION
# MEDICARE HOSPITAL INPATIENT EDA PROJECT
#
# Baseline + Hyperparameter Tuning + ROC Analysis
# Generates 6 PNG charts and CSV reports
# ============================================================

from pathlib import Path
import warnings

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.model_selection import (
    train_test_split,
    RandomizedSearchCV,
    StratifiedKFold,
)
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, label_binarize
from sklearn.impute import SimpleImputer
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
    roc_curve,
    auc,
)

warnings.filterwarnings("ignore", category=FutureWarning)

# ============================================================
# 1. PATH CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

DATA_FILE = (
    PROJECT_ROOT
    / "reports"
    / "data_quality"
    / "final_audit"
    / "curated"
    / "medimetrics_curated.csv"
)

RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

TARGET = "PaymentBand"

NUMERIC_FEATURES = [
    "Tot_Dschrgs",
    "ReportingYear",
    "Rndrng_Prvdr_RUCA",
]

CATEGORICAL_FEATURES = [
    "DRG_Cd",
    "Rndrng_Prvdr_State_Abrvtn",
    "ProviderVolumeBand",
    "StateRegionGroup",
    "Rndrng_Prvdr_RUCA_Desc",
]

FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

CLASS_ORDER = [
    "Low",
    "Medium",
    "High",
    "VeryHigh",
]

print("=" * 65)
print("PART I - BATCH DECISION TREE CLASSIFICATION")
print("=" * 65)

# ============================================================
# 2. LOAD DATASET
# ============================================================

print("\n[1/10] Loading curated Medicare dataset...")

if not DATA_FILE.exists():
    raise FileNotFoundError(
        f"Dataset not found:\n{DATA_FILE}"
    )

df = pd.read_csv(
    DATA_FILE,
    low_memory=False,
)

print("Dataset location:", DATA_FILE)
print("Total original records:", len(df))

required_columns = FEATURES + [TARGET]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing dataset columns: {missing_columns}"
    )

# ============================================================
# 3. DATA PREPARATION
# ============================================================

print("\n[2/10] Preparing classification dataset...")

df = df[required_columns].copy()

df[TARGET] = (
    df[TARGET]
    .astype("string")
    .str.strip()
)

df = df[
    df[TARGET].isin(CLASS_ORDER)
].copy()

for col in NUMERIC_FEATURES:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce",
    )

for col in CATEGORICAL_FEATURES:
    df[col] = (
        df[col]
        .astype("string")
        .str.strip()
        .replace({
            "": pd.NA,
            "nan": pd.NA,
            "None": pd.NA,
        })
        .astype(object)
    )

    df[col] = df[col].where(
        pd.notna(df[col]),
        np.nan,
    )

df = df.reset_index(drop=True)

if df.empty:
    raise ValueError(
        "No valid PaymentBand records were found."
    )

print("\nPAYMENT BAND DISTRIBUTION")
print(df[TARGET].value_counts())

print("\nTotal valid records:", len(df))

class_counts = df[TARGET].value_counts()

if len(class_counts) < 3:
    raise ValueError(
        "Expected at least three payment classes."
    )

if class_counts.min() < 6:
    raise ValueError(
        "Too few records in one or more payment classes."
    )

X = df[FEATURES].copy()
y = df[TARGET].copy()

# ============================================================
# 4. TRAIN / TEST SPLIT
# ============================================================

print("\n[3/10] Splitting training and testing data...")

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
# 5. PREPROCESSING PIPELINE
# ============================================================

numeric_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="median"),
        ),
    ]
)

categorical_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="most_frequent"),
        ),
        (
            "encoder",
            OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=True,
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
# 6. BASELINE DECISION TREE
# ============================================================

print("\n[4/10] Training baseline Decision Tree...")

baseline_model = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        (
            "classifier",
            DecisionTreeClassifier(
                max_depth=8,
                min_samples_split=20,
                min_samples_leaf=10,
                random_state=RANDOM_STATE,
            ),
        ),
    ]
)

baseline_model.fit(X_train, y_train)

baseline_pred = baseline_model.predict(X_test)

baseline_accuracy = accuracy_score(
    y_test,
    baseline_pred,
)

baseline_precision = precision_score(
    y_test,
    baseline_pred,
    average="weighted",
    zero_division=0,
)

baseline_f1 = f1_score(
    y_test,
    baseline_pred,
    average="weighted",
    zero_division=0,
)

print(
    f"Baseline Accuracy: {baseline_accuracy * 100:.2f}%"
)

print(
    f"Baseline Weighted Precision: "
    f"{baseline_precision * 100:.2f}%"
)

# ============================================================
# 7. HYPERPARAMETER TUNING
# ============================================================

print("\n[5/10] Running hyperparameter tuning...")
print("This may take several minutes.")

tuning_pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        (
            "classifier",
            DecisionTreeClassifier(
                random_state=RANDOM_STATE,
            ),
        ),
    ]
)

param_distributions = {
    "classifier__criterion": [
        "gini",
        "entropy",
    ],
    "classifier__max_depth": [
        8,
        12,
        16,
        20,
        30,
        None,
    ],
    "classifier__min_samples_split": [
        2,
        10,
        20,
        50,
        100,
    ],
    "classifier__min_samples_leaf": [
        1,
        3,
        5,
        10,
        20,
    ],
    "classifier__class_weight": [
        None,
        "balanced",
    ],
}

cv = StratifiedKFold(
    n_splits=3,
    shuffle=True,
    random_state=RANDOM_STATE,
)

search = RandomizedSearchCV(
    estimator=tuning_pipeline,
    param_distributions=param_distributions,
    n_iter=20,
    scoring="f1_weighted",
    cv=cv,
    random_state=RANDOM_STATE,
    n_jobs=-1,
    verbose=1,
    refit=True,
    error_score="raise",
)

search.fit(X_train, y_train)

best_model = search.best_estimator_

print("\nBEST PARAMETERS")
for key, value in search.best_params_.items():
    print(f"{key}: {value}")

print(
    "\nBest Cross-Validation Weighted F1:",
    f"{search.best_score_ * 100:.2f}%",
)

search_results = pd.DataFrame(search.cv_results_)

search_results.to_csv(
    RESULTS_DIR / "hyperparameter_search_results.csv",
    index=False,
)

# ============================================================
# 8. FINAL MODEL EVALUATION
# ============================================================

print("\n[6/10] Evaluating final tuned model...")

y_pred = best_model.predict(X_test)

y_proba = best_model.predict_proba(X_test)

classes = best_model.named_steps[
    "classifier"
].classes_

train_pred = best_model.predict(X_train)

metrics = {
    "Model": "Final Tuned Batch Decision Tree",
    "Training_Accuracy": accuracy_score(
        y_train,
        train_pred,
    ),
    "Testing_Accuracy": accuracy_score(
        y_test,
        y_pred,
    ),
    "Balanced_Accuracy": balanced_accuracy_score(
        y_test,
        y_pred,
    ),
    "Weighted_Precision": precision_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0,
    ),
    "Weighted_Recall": recall_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0,
    ),
    "Weighted_F1": f1_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0,
    ),
    "Macro_F1": f1_score(
        y_test,
        y_pred,
        average="macro",
        zero_division=0,
    ),
}

metrics_df = pd.DataFrame([metrics])

metrics_df.to_csv(
    RESULTS_DIR / "decision_tree_metrics.csv",
    index=False,
)

print("\nFINAL DECISION TREE RESULTS")
print(metrics_df.to_string(index=False))

report = classification_report(
    y_test,
    y_pred,
    labels=classes,
    output_dict=True,
    zero_division=0,
)

report_df = pd.DataFrame(report).transpose()
report_df.index.name = "Payment_Band"

report_df.to_csv(
    RESULTS_DIR / "classification_report.csv"
)

report_text = classification_report(
    y_test,
    y_pred,
    labels=classes,
    zero_division=0,
)

print("\nCLASSIFICATION REPORT")
print(report_text)

# ============================================================
# 9. SAVE PREDICTIONS
# ============================================================

print("\n[7/10] Saving predictions...")

predictions_df = pd.DataFrame({
    "Actual_Payment_Band": y_test.to_numpy(),
    "Predicted_Payment_Band": y_pred,
})

for index, class_name in enumerate(classes):
    predictions_df[
        f"Probability_{class_name}"
    ] = y_proba[:, index]

predictions_df.to_csv(
    RESULTS_DIR / "decision_tree_predictions.csv",
    index=False,
)

# ============================================================
# 10. GENERATE CHARTS
# ============================================================

print("\n[8/10] Generating charts...")

# ------------------------------------------------------------
# CHART 1 - CONFUSION MATRIX
# ------------------------------------------------------------

labels = [
    label for label in CLASS_ORDER
    if label in classes
]

cm = confusion_matrix(
    y_test,
    y_pred,
    labels=labels,
)

fig, ax = plt.subplots(figsize=(9, 7))

display = ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=labels,
)

display.plot(
    ax=ax,
    cmap="Blues",
    values_format="d",
    colorbar=True,
)

ax.set_title(
    "Batch Decision Tree - Confusion Matrix"
)

fig.tight_layout()

fig.savefig(
    RESULTS_DIR / "confusion_matrix.png",
    dpi=200,
)

plt.close(fig)

# ------------------------------------------------------------
# CHART 2 - FEATURE IMPORTANCE
# ------------------------------------------------------------

fitted_preprocessor = best_model.named_steps[
    "preprocessor"
]

classifier = best_model.named_steps[
    "classifier"
]

feature_names = (
    fitted_preprocessor.get_feature_names_out()
)

importance_df = pd.DataFrame({
    "Feature": feature_names,
    "Importance": classifier.feature_importances_,
})

importance_df = importance_df.sort_values(
    "Importance",
    ascending=False,
)

importance_df.to_csv(
    RESULTS_DIR / "feature_importance.csv",
    index=False,
)

top_features = (
    importance_df.head(20).iloc[::-1]
)

fig, ax = plt.subplots(figsize=(12, 9))

ax.barh(
    top_features["Feature"],
    top_features["Importance"],
    color="steelblue",
)

ax.set_title(
    "Batch Decision Tree - Top 20 Feature Importances"
)

ax.set_xlabel("Feature Importance")

fig.tight_layout()

fig.savefig(
    RESULTS_DIR / "feature_importance.png",
    dpi=200,
    bbox_inches="tight",
)

plt.close(fig)

# ------------------------------------------------------------
# CHART 3 - DECISION TREE VISUALIZATION
# ------------------------------------------------------------

fig, ax = plt.subplots(figsize=(22, 11))

plot_tree(
    classifier,
    feature_names=feature_names,
    class_names=classes,
    filled=True,
    rounded=True,
    max_depth=3,
    fontsize=7,
    ax=ax,
)

ax.set_title(
    "Batch Decision Tree - First Four Levels"
)

fig.tight_layout()

fig.savefig(
    RESULTS_DIR / "decision_tree_visualization.png",
    dpi=180,
    bbox_inches="tight",
)

plt.close(fig)

# ------------------------------------------------------------
# CHART 4 - ACTUAL VS PREDICTED BANDS
# ------------------------------------------------------------

actual_counts = (
    pd.Series(y_test)
    .value_counts()
    .reindex(labels, fill_value=0)
)

predicted_counts = (
    pd.Series(y_pred)
    .value_counts()
    .reindex(labels, fill_value=0)
)

positions = np.arange(len(labels))
width = 0.35

fig, ax = plt.subplots(figsize=(11, 7))

ax.bar(
    positions - width / 2,
    actual_counts.values,
    width,
    label="Actual",
    color="steelblue",
)

ax.bar(
    positions + width / 2,
    predicted_counts.values,
    width,
    label="Predicted",
    color="darkorange",
)

ax.set_xticks(positions)
ax.set_xticklabels(labels)

ax.set_xlabel("Payment Band")
ax.set_ylabel("Number of Records")

ax.set_title(
    "Batch Decision Tree - Actual vs Predicted Bands"
)

ax.legend()

fig.tight_layout()

fig.savefig(
    RESULTS_DIR / "actual_vs_predicted_bands.png",
    dpi=200,
)

plt.close(fig)

# ------------------------------------------------------------
# CHART 5 - BASELINE VS TUNED MODEL
# ------------------------------------------------------------

comparison_df = pd.DataFrame([
    {
        "Model": "Baseline Decision Tree",
        "Testing_Accuracy": baseline_accuracy,
        "Weighted_Precision": baseline_precision,
        "Weighted_F1": baseline_f1,
    },
    {
        "Model": "Tuned Decision Tree",
        "Testing_Accuracy": metrics[
            "Testing_Accuracy"
        ],
        "Weighted_Precision": metrics[
            "Weighted_Precision"
        ],
        "Weighted_F1": metrics[
            "Weighted_F1"
        ],
    },
])

comparison_df.to_csv(
    RESULTS_DIR / "model_comparison.csv",
    index=False,
)

fig, ax = plt.subplots(figsize=(11, 7))

x = np.arange(len(comparison_df))
width = 0.25

for offset, column, label in [
    (-width, "Testing_Accuracy", "Accuracy"),
    (0, "Weighted_Precision", "Precision"),
    (width, "Weighted_F1", "F1 Score"),
]:
    ax.bar(
        x + offset,
        comparison_df[column] * 100,
        width,
        label=label,
    )

ax.set_xticks(x)

ax.set_xticklabels(
    comparison_df["Model"]
)

ax.set_ylabel("Score (%)")
ax.set_ylim(0, 100)

ax.set_title(
    "Batch Decision Tree - Model Comparison"
)

ax.legend()

fig.tight_layout()

fig.savefig(
    RESULTS_DIR / "model_comparison.png",
    dpi=200,
)

plt.close(fig)

# ------------------------------------------------------------
# CHART 6 - MULTICLASS ROC CURVE
# ------------------------------------------------------------

print("\n[9/10] Calculating multiclass ROC-AUC...")

y_binary = label_binarize(
    y_test,
    classes=classes,
)

fig, ax = plt.subplots(figsize=(10, 8))

roc_rows = []

for index, class_name in enumerate(classes):

    fpr, tpr, _ = roc_curve(
        y_binary[:, index],
        y_proba[:, index],
    )

    roc_auc = auc(fpr, tpr)

    roc_rows.append({
        "Payment_Band": class_name,
        "ROC_AUC": roc_auc,
    })

    ax.plot(
        fpr,
        tpr,
        linewidth=2,
        label=f"{class_name} (AUC={roc_auc:.3f})",
    )

ax.plot(
    [0, 1],
    [0, 1],
    "k--",
    label="Random Classifier",
)

ax.set_xlabel("False Positive Rate")
ax.set_ylabel("True Positive Rate")

ax.set_title(
    "Batch Decision Tree - Multiclass ROC Curves (OvR)"
)

ax.legend(loc="lower right")
ax.grid(alpha=0.25)

fig.tight_layout()

fig.savefig(
    RESULTS_DIR / "roc_curve_multiclass.png",
    dpi=200,
)

plt.close(fig)

roc_df = pd.DataFrame(roc_rows)

macro_auc = roc_df["ROC_AUC"].mean()

class_support = np.array([
    (y_test == class_name).sum()
    for class_name in classes
])

weighted_auc = np.average(
    roc_df["ROC_AUC"],
    weights=class_support,
)

roc_df = pd.concat([
    roc_df,
    pd.DataFrame([
        {
            "Payment_Band": "Macro Average",
            "ROC_AUC": macro_auc,
        },
        {
            "Payment_Band": "Weighted Average",
            "ROC_AUC": weighted_auc,
        },
    ]),
], ignore_index=True)

roc_df.to_csv(
    RESULTS_DIR / "roc_auc_scores.csv",
    index=False,
)

print("\nROC AUC SCORES")
print(roc_df.to_string(index=False))

# ============================================================
# 11. WRITE FINAL SUMMARY
# ============================================================

print("\n[10/10] Writing final summary...")

summary = f"""
PART I - BATCH DECISION TREE CLASSIFICATION
============================================

ARCHITECTURE
------------
Batch Processing

DATASET
-------
{DATA_FILE}

Total Valid Records: {len(df)}
Training Records: {len(X_train)}
Testing Records: {len(X_test)}

TARGET
------
{TARGET}

FEATURES
--------
{", ".join(FEATURES)}

CLASS DISTRIBUTION
------------------
{df[TARGET].value_counts().to_string()}

BASELINE MODEL
--------------
Accuracy: {baseline_accuracy:.4f}
Weighted Precision: {baseline_precision:.4f}
Weighted F1: {baseline_f1:.4f}

HYPERPARAMETER TUNING
---------------------
Search Method: RandomizedSearchCV
Iterations: 20
Cross-Validation Folds: 3
Optimization Metric: Weighted F1

Best Cross-Validation Weighted F1:
{search.best_score_:.4f}

Best Parameters:
{search.best_params_}

FINAL TUNED MODEL
-----------------
Training Accuracy:
{metrics["Training_Accuracy"]:.4f}

Testing Accuracy:
{metrics["Testing_Accuracy"]:.4f}

Balanced Accuracy:
{metrics["Balanced_Accuracy"]:.4f}

Weighted Precision:
{metrics["Weighted_Precision"]:.4f}

Weighted Recall:
{metrics["Weighted_Recall"]:.4f}

Weighted F1:
{metrics["Weighted_F1"]:.4f}

Macro F1:
{metrics["Macro_F1"]:.4f}

CLASSIFICATION REPORT
---------------------
{report_text}

ROC AUC
-------
{roc_df.to_string(index=False)}

VALIDATION NOTES
----------------
The model was selected using cross-validation
on the training data.

The final model was evaluated on a separate
stratified random record-level test set.

Payment-derived and charge-derived fields
were excluded from the predictor set.

Results do not establish performance on
unseen hospitals or future reporting years.

OUTPUT CHARTS
-------------
1. confusion_matrix.png
2. feature_importance.png
3. decision_tree_visualization.png
4. actual_vs_predicted_bands.png
5. model_comparison.png
6. roc_curve_multiclass.png

============================================
PART I - BATCH CLASSIFICATION COMPLETED
============================================
"""

(
    RESULTS_DIR / "decision_tree_summary.txt"
).write_text(
    summary,
    encoding="utf-8",
)

print("\nMODEL COMPARISON")
print(comparison_df.to_string(index=False))

print("\n" + "=" * 65)
print("SUCCESS: BATCH DECISION TREE COMPLETED!")
print("=" * 65)

print(
    f"\nFinal Testing Accuracy: "
    f"{metrics['Testing_Accuracy'] * 100:.2f}%"
)

print(
    f"Final Weighted Precision: "
    f"{metrics['Weighted_Precision'] * 100:.2f}%"
)

print(
    f"Final Weighted F1: "
    f"{metrics['Weighted_F1'] * 100:.2f}%"
)

print(
    f"Macro ROC AUC: {macro_auc:.4f}"
)

print("\nResults saved to:")
print(RESULTS_DIR)

print("\nGenerated PNG charts:")

for file in sorted(RESULTS_DIR.glob("*.png")):
    print("-", file.name)

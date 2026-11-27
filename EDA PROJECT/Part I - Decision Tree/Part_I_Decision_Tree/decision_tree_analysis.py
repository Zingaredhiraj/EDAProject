import pandas as pd
import numpy as np
from pathlib import Path

print("=" * 65)
print("PART I - DECISION TREE ANALYSIS")
print("=" * 65)

DATA_PATH = (
    "../reports/data_quality/final_audit/"
    "curated/medimetrics_curated.csv"
)

OUTPUT_DIR = Path(".")
OUTPUT_DIR.mkdir(exist_ok=True)

# 1. Load dataset
print("\n[1/8] Loading curated dataset...")

df = pd.read_csv(DATA_PATH)

# 2. Chronological split
print("\n[2/8] Creating chronological split...")

train_df = df[df["ReportingYear"].isin([2022, 2023])].copy()
test_df = df[df["ReportingYear"] == 2024].copy()

print("Training records:", len(train_df))
print("Testing records:", len(test_df))

# 3. Calculate thresholds using training data only
print("\n[3/8] Calculating DRG-specific payment thresholds...")

MIN_DRG_RECORDS = 10

global_threshold = train_df["Avg_Tot_Pymt_Amt"].median()

drg_stats = (
    train_df.groupby("DRG_Cd")["Avg_Tot_Pymt_Amt"]
    .agg(["median", "count"])
)

drg_thresholds = drg_stats["median"].where(
    drg_stats["count"] >= MIN_DRG_RECORDS,
    global_threshold
)

print("Global training median:", round(global_threshold, 2))
print("DRG-specific thresholds:", (drg_stats["count"] >= MIN_DRG_RECORDS).sum())
print("Fallback thresholds:", (drg_stats["count"] < MIN_DRG_RECORDS).sum())

# Apply the same training-derived thresholds to both datasets
train_threshold = train_df["DRG_Cd"].map(drg_thresholds).fillna(global_threshold)
test_threshold = test_df["DRG_Cd"].map(drg_thresholds).fillna(global_threshold)

train_df["HighPayment"] = (
    train_df["Avg_Tot_Pymt_Amt"] > train_threshold
).astype(int)

test_df["HighPayment"] = (
    test_df["Avg_Tot_Pymt_Amt"] > test_threshold
).astype(int)

# 4. Check target distribution
print("\n[4/8] Target distribution...")

print("\nTraining target:")
print(train_df["HighPayment"].value_counts().sort_index())

print("\nTesting target:")
print(test_df["HighPayment"].value_counts().sort_index())

print("\nTraining class percentages:")
print(
    (train_df["HighPayment"].value_counts(normalize=True) * 100)
    .round(2)
)

print("\nTesting class percentages:")
print(
    (test_df["HighPayment"].value_counts(normalize=True) * 100)
    .round(2)
)

print("\n[5/8] Threshold creation completed successfully.")

# ==========================================
# 6. FEATURE PREPARATION
# ==========================================

print("\n[6/8] Preparing decision tree features...")

FEATURES = [
    "DRG_Cd",
    "Tot_Dschrgs",
    "Rndrng_Prvdr_State_Abrvtn",
    "ReportingYear",
    "ProviderVolumeBand"
]

X_train = train_df[FEATURES].copy()
X_test = test_df[FEATURES].copy()

y_train = train_df["HighPayment"]
y_test = test_df["HighPayment"]

# Convert categorical features
CATEGORICAL_FEATURES = [
    "DRG_Cd",
    "Rndrng_Prvdr_State_Abrvtn",
    "ProviderVolumeBand"
]

X_train["DRG_Cd"] = X_train["DRG_Cd"].astype(str)
X_test["DRG_Cd"] = X_test["DRG_Cd"].astype(str)

# One-hot encoding
X_train = pd.get_dummies(
    X_train,
    columns=CATEGORICAL_FEATURES,
    dtype=int
)

X_test = pd.get_dummies(
    X_test,
    columns=CATEGORICAL_FEATURES,
    dtype=int
)

# Align test columns with training columns
X_test = X_test.reindex(
    columns=X_train.columns,
    fill_value=0
)

print("Training feature shape:", X_train.shape)
print("Testing feature shape:", X_test.shape)
print("Number of model features:", len(X_train.columns))

print("\nFeature preparation completed successfully.")


# ==========================================
# 7. DECISION TREE MODEL TRAINING
# ==========================================

print("\n[7/8] Training Decision Tree Classifier...")

from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    classification_report,
    confusion_matrix
)

# Model with complexity controls
dt_model = DecisionTreeClassifier(
    criterion="gini",
    max_depth=12,
    min_samples_split=200,
    min_samples_leaf=100,
    ccp_alpha=0.0,
    class_weight="balanced",
    random_state=42
)
# Train model
dt_model.fit(X_train, y_train)

# Predictions
y_pred = dt_model.predict(X_test)
y_prob = dt_model.predict_proba(X_test)[:, 1]

# Evaluation metrics
accuracy = accuracy_score(y_test, y_pred)
precision = precision_score(y_test, y_pred, zero_division=0)
recall = recall_score(y_test, y_pred, zero_division=0)
f1 = f1_score(y_test, y_pred, zero_division=0)
roc_auc = roc_auc_score(y_test, y_prob)

print("\n========== MODEL PERFORMANCE ==========")
print(f"Accuracy  : {accuracy:.4f}")
print(f"Precision : {precision:.4f}")
print(f"Recall    : {recall:.4f}")
print(f"F1-Score  : {f1:.4f}")
print(f"ROC-AUC   : {roc_auc:.4f}")

print("\nClassification Report:")
print(classification_report(y_test, y_pred))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))

print("\nTree Depth:", dt_model.get_depth())
print("Number of Leaves:", dt_model.get_n_leaves())

print("\nDecision Tree training completed.")


# ==========================================
# 8. HYPERPARAMETER TUNING
# ==========================================

print("\n[8/8] Comparing Decision Tree configurations...")

from sklearn.model_selection import train_test_split

X_subtrain, X_val, y_subtrain, y_val = train_test_split(
    X_train,
    y_train,
    test_size=0.20,
    random_state=42,
    stratify=y_train
)

configurations = [
    {"max_depth": 5, "min_samples_split": 100,
     "min_samples_leaf": 50, "ccp_alpha": 0.0},

    {"max_depth": 8, "min_samples_split": 100,
     "min_samples_leaf": 50, "ccp_alpha": 0.0},

    {"max_depth": 12, "min_samples_split": 200,
     "min_samples_leaf": 100, "ccp_alpha": 0.0},

    {"max_depth": 8, "min_samples_split": 100,
     "min_samples_leaf": 50, "ccp_alpha": 0.001}
]

results = []

for i, params in enumerate(configurations, start=1):

    model = DecisionTreeClassifier(
        criterion="gini",
        class_weight="balanced",
        random_state=42,
        **params
    )

    model.fit(X_subtrain, y_subtrain)

    val_pred = model.predict(X_val)

    results.append({
        "Configuration": i,
        "Max Depth": params["max_depth"],
        "Min Split": params["min_samples_split"],
        "Min Leaf": params["min_samples_leaf"],
        "CCP Alpha": params["ccp_alpha"],
        "Accuracy": accuracy_score(y_val, val_pred),
        "Precision": precision_score(y_val, val_pred),
        "Recall": recall_score(y_val, val_pred),
        "F1 Score": f1_score(y_val, val_pred)
    })

results_df = pd.DataFrame(results)

print("\nHYPERPARAMETER COMPARISON")
print(results_df.round(4).to_string(index=False))

results_df.to_csv(
    OUTPUT_DIR / "Hyperparameter_Comparison.csv",
    index=False
)

print("\nComparison saved successfully.")


# ================================================================
# [9/9] GENERATING DECISION TREE VISUALIZATIONS
# ================================================================

import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix, roc_curve, auc
from sklearn.tree import plot_tree

VISUAL_DIR = OUTPUT_DIR / "visualizations"
VISUAL_DIR.mkdir(parents=True, exist_ok=True)

print("\n[9/9] Generating visualizations...")

# 1. CONFUSION MATRIX HEATMAP

cm = confusion_matrix(y_test, y_pred)

plt.figure(figsize=(8, 6))
sns.heatmap(
    cm,
    annot=True,
    fmt="d",
    cmap="Blues",
    xticklabels=["Low Payment", "High Payment"],
    yticklabels=["Low Payment", "High Payment"]
)
plt.title("Decision Tree - Confusion Matrix")
plt.xlabel("Predicted Class")
plt.ylabel("Actual Class")
plt.tight_layout()
plt.savefig(VISUAL_DIR / "Confusion_Matrix.png", dpi=300)
plt.close()

# 2. FEATURE IMPORTANCE

importance_df = pd.DataFrame({
    "Feature": X_train.columns,
    "Importance": dt_model.feature_importances_
})

importance_df = importance_df.sort_values(
    by="Importance", ascending=False
).head(15)

plt.figure(figsize=(10, 7))
sns.barplot(
    data=importance_df,
    x="Importance",
    y="Feature"
)
plt.title("Top 15 Decision Tree Feature Importances")
plt.xlabel("Importance")
plt.ylabel("Feature")
plt.tight_layout()
plt.savefig(VISUAL_DIR / "Feature_Importance.png", dpi=300)
plt.close()

# 3. ROC CURVE

y_prob = dt_model.predict_proba(X_test)[:, 1]
fpr, tpr, thresholds = roc_curve(y_test, y_prob)
roc_auc = auc(fpr, tpr)

plt.figure(figsize=(8, 6))
plt.plot(
    fpr, tpr,
    label=f"Decision Tree (AUC = {roc_auc:.4f})"
)
plt.plot([0, 1], [0, 1], linestyle="--", label="Random Classifier")
plt.title("Decision Tree - ROC Curve")
plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")
plt.legend()
plt.tight_layout()
plt.savefig(VISUAL_DIR / "ROC_Curve.png", dpi=300)
plt.close()

# 4. DECISION TREE STRUCTURE

plt.figure(figsize=(24, 12))
plot_tree(
    dt_model,
    max_depth=3,
    feature_names=X_train.columns,
    class_names=["Low Payment", "High Payment"],
    filled=True,
    rounded=True,
    fontsize=7
)
plt.title("Decision Tree Structure - First Three Levels")
plt.tight_layout()
plt.savefig(VISUAL_DIR / "Decision_Tree_Structure.png", dpi=300)
plt.close()

print("\nAll four visualizations generated successfully.")
print("Visualization folder:", VISUAL_DIR)


# ================================================================
# [10/10] EXTRACTING THREE ACTUAL DECISION PATHS
# ================================================================

from sklearn.tree import _tree

print("\n[10/10] Extracting decision paths...")

tree_ = dt_model.tree_
feature_names = X_train.columns.tolist()
class_names = ["Low Payment", "High Payment"]

decision_paths = []

def extract_paths(node, conditions):

    if tree_.feature[node] != _tree.TREE_UNDEFINED:

        feature = feature_names[tree_.feature[node]]
        threshold = tree_.threshold[node]

        extract_paths(
            tree_.children_left[node],
            conditions + [f"{feature} <= {threshold:.4f}"]
        )

        extract_paths(
            tree_.children_right[node],
            conditions + [f"{feature} > {threshold:.4f}"]
        )

    else:

        counts = tree_.value[node][0]
        predicted_class = int(dt_model.classes_[counts.argmax()])

        decision_paths.append({
            "Conditions": " AND ".join(conditions),
            "Predicted_Class": predicted_class,
            "Prediction": class_names[predicted_class],
            "Samples": int(tree_.n_node_samples[node])
        })


extract_paths(0, [])

# Select representative paths from both prediction classes

low_paths = sorted(
    [p for p in decision_paths if p["Predicted_Class"] == 0],
    key=lambda x: x["Samples"],
    reverse=True
)

high_paths = sorted(
    [p for p in decision_paths if p["Predicted_Class"] == 1],
    key=lambda x: x["Samples"],
    reverse=True
)

top_paths = []

if low_paths:
    top_paths.append(low_paths[0])

if high_paths:
    top_paths.extend(high_paths[:2])

if len(top_paths) < 3:
    remaining = sorted(
        [p for p in decision_paths if p not in top_paths],
        key=lambda x: x["Samples"],
        reverse=True
    )
    top_paths.extend(remaining[:3 - len(top_paths)])
paths_df = pd.DataFrame(top_paths)

paths_df.to_csv(
    OUTPUT_DIR / "Decision_Tree_Three_Paths.csv",
    index=False
)

for i, path in enumerate(top_paths, start=1):

    print(f"\nDECISION PATH {i}")
    print("Conditions:", path["Conditions"])
    print("Prediction:", path["Prediction"])
    print("Training samples:", path["Samples"])

print("\nThree decision paths saved successfully.")


# ================================================================
# [11/11] SAVING FINAL MODEL AND EVALUATION METRICS
# ================================================================

import joblib
import json

print("\n[11/11] Saving final model and evaluation metrics...")

# Save trained decision tree model
joblib.dump(
    dt_model,
    OUTPUT_DIR / "Decision_Tree_Model.joblib"
)

# Save model evaluation metrics
final_metrics = {
    "Model": "Decision Tree Classifier",
    "Training_Records": int(len(X_train)),
    "Testing_Records": int(len(X_test)),
    "Accuracy": float(accuracy_score(y_test, y_pred)),
    "Precision": float(precision_score(y_test, y_pred)),
    "Recall": float(recall_score(y_test, y_pred)),
    "F1_Score": float(f1_score(y_test, y_pred)),
    "ROC_AUC": float(roc_auc),
    "Tree_Depth": int(dt_model.get_depth()),
    "Number_of_Leaves": int(dt_model.get_n_leaves()),
    "Number_of_Features": int(X_train.shape[1]),
    "Max_Depth": 12,
    "Min_Samples_Split": 200,
    "Min_Samples_Leaf": 100
}

with open(
    OUTPUT_DIR / "Decision_Tree_Metrics.json",
    "w"
) as file:
    json.dump(final_metrics, file, indent=4)

# Save feature importance data
importance_df.to_csv(
    OUTPUT_DIR / "Decision_Tree_Feature_Importance.csv",
    index=False
)

print("Model saved successfully.")
print("Evaluation metrics saved successfully.")
print("Feature importance data saved successfully.")


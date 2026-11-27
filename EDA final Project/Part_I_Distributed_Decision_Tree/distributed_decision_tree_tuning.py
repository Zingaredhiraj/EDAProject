
import os
from pathlib import Path

import pandas as pd
import psycopg2

from sklearn.model_selection import (
    train_test_split,
    RandomizedSearchCV,
    StratifiedKFold,
)
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "tuning_outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

RANDOM_STATE = 42

print("[1/5] Connecting to Citus PostgreSQL...")

password = os.environ.get("CITUS_DB_PASSWORD")
if not password:
    raise RuntimeError(
        "Set CITUS_DB_PASSWORD in PowerShell first."
    )

conn = psycopg2.connect(
    host="localhost",
    port=5435,
    dbname="medicare_distributed_dw",
    user="postgres",
    password=password,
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
FROM dw.fact_medicare f
LEFT JOIN dw.dim_drg d
    ON f.drg_key = d.drg_key
LEFT JOIN dw.dim_geography g
    ON f.geography_key = g.geography_key
LEFT JOIN dw.dim_year y
    ON f.year_key = y.year_key
ORDER BY f.fact_key
"""

try:
    with conn.cursor() as cursor:
        cursor.execute(query)
        rows = cursor.fetchall()
        columns = [
            col[0] for col in cursor.description
        ]
finally:
    conn.close()

df = pd.DataFrame(rows, columns=columns)

print("Extracted records:", len(df))

numeric_features = [
    "total_discharges",
    "reporting_year",
]

categorical_features = [
    "drg_code",
    "state_abbreviation",
    "provider_volume_band",
]

features = numeric_features + categorical_features

df["payment_band"] = (
    df["payment_band"]
    .astype("string")
    .str.strip()
)

df = df[
    df["payment_band"].isin(
        ["Low", "Medium", "High"]
    )
].copy()

for col in numeric_features:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce",
    )

for col in categorical_features:
    df[col] = (
        df[col]
        .astype("string")
        .fillna("Unknown")
        .str.strip()
        .replace("", "Unknown")
        .astype(str)
    )

X = df[features]
y = df["payment_band"].astype(str)

print("[2/5] Preparing training and testing data...")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=RANDOM_STATE,
    stratify=y,
)

preprocessor = ColumnTransformer(
    transformers=[
        (
            "numeric",
            SimpleImputer(strategy="median"),
            numeric_features,
        ),
        (
            "categorical",
            Pipeline([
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
            ]),
            categorical_features,
        ),
    ]
)

pipeline = Pipeline([
    ("preprocessor", preprocessor),
    (
        "classifier",
        DecisionTreeClassifier(
            random_state=RANDOM_STATE
        ),
    ),
])

parameters = {
    "classifier__max_depth": [
        8, 12, 16, 20, 30, None
    ],
    "classifier__min_samples_split": [
        2, 10, 20, 50, 100
    ],
    "classifier__min_samples_leaf": [
        1, 5, 10, 20, 50
    ],
    "classifier__criterion": [
        "gini", "entropy"
    ],
    "classifier__class_weight": [
        None, "balanced"
    ],
}

print("[3/5] Running hyperparameter tuning...")
print("This may take several minutes.")

cv = StratifiedKFold(
    n_splits=3,
    shuffle=True,
    random_state=RANDOM_STATE,
)

search = RandomizedSearchCV(
    estimator=pipeline,
    param_distributions=parameters,
    n_iter=20,
    scoring="accuracy",
    cv=cv,
    n_jobs=-1,
    random_state=RANDOM_STATE,
    verbose=1,
    refit=True,
)

search.fit(X_train, y_train)

print("\nBEST PARAMETERS:")
print(search.best_params_)

print("\nBEST CROSS-VALIDATION ACCURACY:")
print(round(search.best_score_ * 100, 2), "%")

print("[4/5] Evaluating on untouched test set...")

best_model = search.best_estimator_
predictions = best_model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)
balanced_acc = balanced_accuracy_score(
    y_test, predictions
)
macro_f1 = f1_score(
    y_test,
    predictions,
    average="macro",
    zero_division=0,
)

print("\nFINAL TEST RESULTS")
print("Testing Accuracy:", round(accuracy * 100, 2), "%")
print(
    "Balanced Accuracy:",
    round(balanced_acc * 100, 2), "%"
)
print("Macro F1:", round(macro_f1, 4))

report = classification_report(
    y_test,
    predictions,
    zero_division=0,
)

print("\nCLASSIFICATION REPORT")
print(report)

results = pd.DataFrame(search.cv_results_)
results.to_csv(
    OUTPUT_DIR / "hyperparameter_search_results.csv",
    index=False,
)

pd.DataFrame({
    "fact_key": df.loc[X_test.index, "fact_key"].values,
    "actual": y_test.values,
    "predicted": predictions,
}).to_csv(
    OUTPUT_DIR / "tuned_predictions.csv",
    index=False,
)

summary = f"""
DISTRIBUTED DECISION TREE - HYPERPARAMETER TUNING
=================================================

Records: {len(df)}
Training: {len(X_train)}
Testing: {len(X_test)}

Best Parameters:
{search.best_params_}

Cross-Validation Accuracy:
{search.best_score_:.4f}

Final Testing Accuracy:
{accuracy:.4f}

Balanced Accuracy:
{balanced_acc:.4f}

Macro F1:
{macro_f1:.4f}

Classification Report:
{report}
"""

(OUTPUT_DIR / "tuning_summary.txt").write_text(
    summary,
    encoding="utf-8",
)

print("[5/5] Results saved successfully.")
print("Output folder:", OUTPUT_DIR)

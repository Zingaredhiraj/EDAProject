
import os
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


# ==========================================================
# PART G - DISTRIBUTED MEDICARE REGRESSION ANALYSIS
# Source: Citus PostgreSQL Distributed Data Warehouse
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

RANDOM_STATE = 42

# ----------------------------------------------------------
# 1. CONNECT TO CITUS
# ----------------------------------------------------------

print("\n[1/7] Connecting to Citus PostgreSQL...")

password = os.environ.get("CITUS_DB_PASSWORD")

if not password:
    raise RuntimeError(
        "CITUS_DB_PASSWORD is missing. "
        "Set it in PowerShell before running this script."
    )

connection = psycopg2.connect(
    host="localhost",
    port=5435,
    dbname="medicare_distributed_dw",
    user="postgres",
    password=password,
    sslmode="disable"
)

# ----------------------------------------------------------
# 2. EXTRACT DATA FROM THE DISTRIBUTED WAREHOUSE
# ----------------------------------------------------------

print("[2/7] Extracting Medicare regression dataset...")

query = """
SELECT
    f.fact_key,
    f.total_discharges,
    f.avg_total_payment,
    f.provider_volume_band,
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

with connection.cursor() as cursor:
    cursor.execute(query)
    columns = [desc[0] for desc in cursor.description]
    records = cursor.fetchall()

connection.close()

df = pd.DataFrame.from_records(records, columns=columns)

print("Extracted records:", len(df))

if len(df) != 100000:
    print("WARNING: Extracted row count differs from 100,000.")
    print("Check dimension joins for duplicate or missing records.")

# ----------------------------------------------------------
# 3. DATA PREPARATION
# ----------------------------------------------------------

print("[3/7] Preparing regression features...")

df["avg_total_payment"] = pd.to_numeric(
    df["avg_total_payment"], errors="coerce"
)

df["total_discharges"] = pd.to_numeric(
    df["total_discharges"], errors="coerce"
)

df["reporting_year"] = pd.to_numeric(
    df["reporting_year"], errors="coerce"
)

df = df.replace([np.inf, -np.inf], np.nan)

df = df.dropna(subset=["avg_total_payment"])

categorical_features = [
    "drg_code",
    "state_abbreviation",
    "provider_volume_band"
]

numeric_features = [
    "total_discharges",
    "reporting_year"
]

for column in categorical_features:
    df[column] = df[column].fillna("Unknown").astype(str)

X_simple = df[["total_discharges"]]

X_multiple = df[
    numeric_features + categorical_features
]

y = df["avg_total_payment"]

# Same train/test rows for both models
train_idx, test_idx = train_test_split(
    np.arange(len(df)),
    test_size=0.20,
    random_state=RANDOM_STATE
)

y_train = y.iloc[train_idx]
y_test = y.iloc[test_idx]

# ----------------------------------------------------------
# 4. SIMPLE LINEAR REGRESSION
# ----------------------------------------------------------

print("[4/7] Training Simple Linear Regression...")

simple_model = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("regression", LinearRegression())
])

simple_model.fit(
    X_simple.iloc[train_idx],
    y_train
)

simple_predictions = simple_model.predict(
    X_simple.iloc[test_idx]
)

# ----------------------------------------------------------
# 5. MULTIPLE LINEAR REGRESSION
# ----------------------------------------------------------

print("[5/7] Training Multiple Linear Regression...")

numeric_transformer = Pipeline([
    ("imputer", SimpleImputer(strategy="median"))
])

categorical_transformer = OneHotEncoder(
    handle_unknown="ignore",
    sparse_output=True
)

preprocessor = ColumnTransformer([
    ("numeric", numeric_transformer, numeric_features),
    ("categorical", categorical_transformer, categorical_features)
])

multiple_model = Pipeline([
    ("preprocessing", preprocessor),
    ("regression", LinearRegression())
])

multiple_model.fit(
    X_multiple.iloc[train_idx],
    y_train
)

multiple_predictions = multiple_model.predict(
    X_multiple.iloc[test_idx]
)

# ----------------------------------------------------------
# 6. MODEL EVALUATION
# ----------------------------------------------------------

print("[6/7] Evaluating regression models...")

def evaluate_model(name, actual, predicted):
    mse = mean_squared_error(actual, predicted)

    return {
        "Model": name,
        "MAE": mean_absolute_error(actual, predicted),
        "MSE": mse,
        "RMSE": np.sqrt(mse),
        "R2": r2_score(actual, predicted)
    }


results = pd.DataFrame([
    evaluate_model(
        "Simple Linear Regression",
        y_test,
        simple_predictions
    ),
    evaluate_model(
        "Multiple Linear Regression",
        y_test,
        multiple_predictions
    )
])

print("\nREGRESSION MODEL COMPARISON")
print(results.to_string(index=False))

results.to_csv(
    OUTPUT_DIR / "regression_model_comparison.csv",
    index=False
)

# Save individual predictions
predictions_df = pd.DataFrame({
    "fact_key": df["fact_key"].iloc[test_idx].to_numpy(),
    "actual_payment": y_test.to_numpy(),
    "simple_prediction": simple_predictions,
    "multiple_prediction": multiple_predictions
})

predictions_df["simple_residual"] = (
    predictions_df["actual_payment"]
    - predictions_df["simple_prediction"]
)

predictions_df["multiple_residual"] = (
    predictions_df["actual_payment"]
    - predictions_df["multiple_prediction"]
)

predictions_df.to_csv(
    OUTPUT_DIR / "regression_predictions.csv",
    index=False
)

# Save regression coefficients
simple_regression = simple_model.named_steps["regression"]

simple_coefficients = pd.DataFrame({
    "Feature": ["Intercept", "total_discharges"],
    "Coefficient": [
        simple_regression.intercept_,
        simple_regression.coef_[0]
    ]
})

simple_coefficients.to_csv(
    OUTPUT_DIR / "simple_regression_coefficients.csv",
    index=False
)

feature_names = (
    multiple_model.named_steps["preprocessing"]
    .get_feature_names_out()
)

multiple_regression = multiple_model.named_steps["regression"]

multiple_coefficients = pd.DataFrame({
    "Feature": feature_names,
    "Coefficient": multiple_regression.coef_
})

multiple_coefficients.to_csv(
    OUTPUT_DIR / "multiple_regression_coefficients.csv",
    index=False
)

# ----------------------------------------------------------
# 7. VISUALIZATIONS
# ----------------------------------------------------------

print("[7/7] Generating regression charts...")

def actual_vs_predicted(actual, predicted, title, filename):
    plt.figure(figsize=(8, 6))

    plt.scatter(
        actual,
        predicted,
        alpha=0.25,
        s=8
    )

    limits = [
        min(actual.min(), predicted.min()),
        max(actual.max(), predicted.max())
    ]

    plt.plot(limits, limits, "r--", linewidth=2)

    plt.xlabel("Actual Average Total Payment ($)")
    plt.ylabel("Predicted Average Total Payment ($)")
    plt.title(title)
    plt.tight_layout()

    plt.savefig(OUTPUT_DIR / filename, dpi=200)
    plt.close()


def residual_plot(predicted, actual, title, filename):
    residuals = actual - predicted

    plt.figure(figsize=(8, 6))

    plt.scatter(
        predicted,
        residuals,
        alpha=0.25,
        s=8
    )

    plt.axhline(0, color="red", linestyle="--")

    plt.xlabel("Predicted Average Total Payment ($)")
    plt.ylabel("Residual ($)")
    plt.title(title)
    plt.tight_layout()

    plt.savefig(OUTPUT_DIR / filename, dpi=200)
    plt.close()


actual_vs_predicted(
    y_test,
    simple_predictions,
    "Simple Regression: Actual vs Predicted",
    "simple_actual_vs_predicted.png"
)

actual_vs_predicted(
    y_test,
    multiple_predictions,
    "Multiple Regression: Actual vs Predicted",
    "multiple_actual_vs_predicted.png"
)

residual_plot(
    simple_predictions,
    y_test,
    "Simple Regression: Residual Plot",
    "simple_residual_plot.png"
)

residual_plot(
    multiple_predictions,
    y_test,
    "Multiple Regression: Residual Plot",
    "multiple_residual_plot.png"
)

# Model comparison chart
plt.figure(figsize=(8, 5))

plt.bar(
    results["Model"],
    results["RMSE"]
)

plt.ylabel("RMSE ($)")
plt.title("Regression Model RMSE Comparison")
plt.xticks(rotation=10)
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "regression_rmse_comparison.png",
    dpi=200
)

plt.close()

# Save a short run summary
with open(
    OUTPUT_DIR / "regression_summary.txt",
    "w",
    encoding="utf-8"
) as report:
    report.write("PART G - DISTRIBUTED REGRESSION ANALYSIS\n")
    report.write("=" * 50 + "\n\n")
    report.write(f"Dataset rows: {len(df)}\n")
    report.write(f"Training rows: {len(train_idx)}\n")
    report.write(f"Testing rows: {len(test_idx)}\n")
    report.write("Target: avg_total_payment\n")
    report.write("Train/test split: 80/20\n")
    report.write("Random state: 42\n\n")
    report.write(results.to_string(index=False))
    report.write("\n\n")
    report.write(
        "Note: Random row splitting may place records "
        "from the same provider in both sets. "
        "Results represent held-out records, not "
        "necessarily unseen providers.\n"
    )

print("\nSUCCESS: Distributed Regression Analysis completed!")
print("Output folder:", OUTPUT_DIR)

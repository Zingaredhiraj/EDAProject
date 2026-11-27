
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.linear_model import LinearRegression
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# -------------------------------------------------
# 1. LOAD DATA
# -------------------------------------------------

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE, "regression_dataset.csv")
OUTPUT = os.path.join(BASE, "results")

os.makedirs(OUTPUT, exist_ok=True)

df = pd.read_csv(DATA_PATH)

df = df.replace([np.inf, -np.inf], np.nan)
df = df.dropna()

print("Dataset shape:", df.shape)
print("\nYear distribution:")
print(df["reporting_year"].value_counts().sort_index())

# -------------------------------------------------
# 2. CHRONOLOGICAL TRAIN / TEST SPLIT
# Train: 2022 and 2023
# Test: 2024
# -------------------------------------------------

train = df[df["reporting_year"] < 2024].copy()
test = df[df["reporting_year"] == 2024].copy()

if train.empty or test.empty:
    raise ValueError("Training or testing data is empty.")

y_train = train["target_payment"]
y_test = test["target_payment"]

print("\nTraining records:", len(train))
print("Testing records:", len(test))

# -------------------------------------------------
# 3. EVALUATION FUNCTION
# -------------------------------------------------

def evaluate(name, actual, predicted):
    mse = mean_squared_error(actual, predicted)

    return {
        "Model": name,
        "MAE": mean_absolute_error(actual, predicted),
        "MSE": mse,
        "RMSE": np.sqrt(mse),
        "R2": r2_score(actual, predicted)
    }

results = []

# -------------------------------------------------
# 4. SIMPLE LINEAR REGRESSION
# Predictor: total_discharges
# -------------------------------------------------

simple_model = LinearRegression()

simple_model.fit(
    train[["total_discharges"]],
    y_train
)

simple_predictions = simple_model.predict(
    test[["total_discharges"]]
)

results.append(
    evaluate("Simple Linear Regression",
             y_test, simple_predictions)
)

print("\nSIMPLE LINEAR REGRESSION")
print("Intercept:", simple_model.intercept_)
print("Coefficient:", simple_model.coef_[0])
print(
    "Equation: Payment =",
    simple_model.intercept_,
    "+",
    simple_model.coef_[0],
    "* Total Discharges"
)

# -------------------------------------------------
# 5. MULTIPLE LINEAR REGRESSION
# -------------------------------------------------

numeric_features = [
    "total_discharges",
    "reporting_year"
]

categorical_features = [
    "state_region_group",
    "provider_volume_band",
    "discharge_volume_band"
]

X_train = train[numeric_features + categorical_features]
X_test = test[numeric_features + categorical_features]

preprocessor = ColumnTransformer(
    transformers=[
        ("numeric", "passthrough", numeric_features),
        ("categorical",
         OneHotEncoder(handle_unknown="ignore"),
         categorical_features)
    ]
)

multiple_model = Pipeline([
    ("preprocessor", preprocessor),
    ("regression", LinearRegression())
])

multiple_model.fit(X_train, y_train)

multiple_predictions = multiple_model.predict(X_test)

results.append(
    evaluate("Multiple Linear Regression",
             y_test, multiple_predictions)
)

# -------------------------------------------------
# 6. MODEL COMPARISON
# -------------------------------------------------

results_df = pd.DataFrame(results)

print("\nMODEL PERFORMANCE COMPARISON")
print(results_df.to_string(index=False))

results_df.to_csv(
    os.path.join(OUTPUT, "regression_metrics.csv"),
    index=False
)

# -------------------------------------------------
# 7. SAVE PREDICTIONS
# -------------------------------------------------

predictions_df = pd.DataFrame({
    "Actual_Payment": y_test.values,
    "Simple_Predicted": simple_predictions,
    "Multiple_Predicted": multiple_predictions
})

predictions_df.to_csv(
    os.path.join(OUTPUT, "regression_predictions.csv"),
    index=False
)

# -------------------------------------------------
# 8. SAVE MULTIPLE REGRESSION COEFFICIENTS
# -------------------------------------------------

feature_names = (
    multiple_model
    .named_steps["preprocessor"]
    .get_feature_names_out()
)

coefficients = (
    multiple_model
    .named_steps["regression"]
    .coef_
)

coef_df = pd.DataFrame({
    "Feature": feature_names,
    "Coefficient": coefficients
})

coef_df.to_csv(
    os.path.join(OUTPUT, "regression_coefficients.csv"),
    index=False
)

# -------------------------------------------------
# 9. REGRESSION PLOT
# -------------------------------------------------

sample_size = min(3000, len(test))
sample = test.sample(
    sample_size,
    random_state=42
)

sample_predictions = simple_model.predict(
    sample[["total_discharges"]]
)

plt.figure(figsize=(9, 6))
plt.scatter(
    sample["total_discharges"],
    sample["target_payment"],
    alpha=0.35,
    label="Actual observations"
)

order = np.argsort(sample["total_discharges"].values)

plt.plot(
    sample["total_discharges"].values[order],
    sample_predictions[order],
    label="Regression line"
)

plt.xlabel("Total Discharges")
plt.ylabel("Average Total Payment")
plt.title("Simple Linear Regression")
plt.legend()
plt.tight_layout()
plt.savefig(
    os.path.join(OUTPUT, "simple_regression.png"),
    dpi=150
)
plt.close()

# -------------------------------------------------
# 10. ACTUAL VS PREDICTED PLOT
# -------------------------------------------------

plt.figure(figsize=(8, 6))
plt.scatter(
    y_test,
    multiple_predictions,
    alpha=0.35
)

limits = [
    min(y_test.min(), multiple_predictions.min()),
    max(y_test.max(), multiple_predictions.max())
]

plt.plot(limits, limits, linestyle="--")
plt.xlabel("Actual Payment")
plt.ylabel("Predicted Payment")
plt.title("Multiple Regression: Actual vs Predicted")
plt.tight_layout()
plt.savefig(
    os.path.join(OUTPUT, "actual_vs_predicted.png"),
    dpi=150
)
plt.close()

# -------------------------------------------------
# 11. RESIDUAL PLOT
# -------------------------------------------------

residuals = y_test.values - multiple_predictions

plt.figure(figsize=(8, 6))
plt.scatter(
    multiple_predictions,
    residuals,
    alpha=0.35
)
plt.axhline(0, linestyle="--")
plt.xlabel("Predicted Payment")
plt.ylabel("Residual")
plt.title("Multiple Regression Residual Analysis")
plt.tight_layout()
plt.savefig(
    os.path.join(OUTPUT, "residual_plot.png"),
    dpi=150
)
plt.close()

# -------------------------------------------------
# 12. FINAL SUMMARY
# -------------------------------------------------

print("\nPART G REGRESSION COMPLETED")
print("Training period: 2022-2023")
print("Testing period: 2024")
print("Output folder:", OUTPUT)
print("Generated metrics, predictions, coefficients and plots.")

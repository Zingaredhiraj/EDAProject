import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from sklearn.linear_model import LinearRegression
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

# Project paths
DATA_FILE = "PartG_Regression_Data.csv"
OUTPUT_DIR = "PartG_Improved_Results"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load dataset
df = pd.read_csv(DATA_FILE, encoding="utf-8-sig")

# Clean and validate
df = df.dropna(subset=[
    "Total_Discharges",
    "DRG_Code",
    "State",
    "Reporting_Year",
    "Provider_Volume_Band",
    "Average_Total_Payment"
])

df = df[df["Average_Total_Payment"] > 0].copy()

df["Total_Discharges"] = pd.to_numeric(
    df["Total_Discharges"]
)
df["Average_Total_Payment"] = pd.to_numeric(
    df["Average_Total_Payment"]
)

# Chronological train-test split
train = df[df["Reporting_Year"] < 2024].copy()
test = df[df["Reporting_Year"] == 2024].copy()

if train.empty or test.empty:
    raise ValueError("Training or testing dataset is empty.")

y_train = train["Average_Total_Payment"]
y_test = test["Average_Total_Payment"]

# Evaluation function
def evaluate_model(name, actual, predicted):
    mse = mean_squared_error(actual, predicted)

    return {
        "Model": name,
        "MAE": mean_absolute_error(actual, predicted),
        "MSE": mse,
        "RMSE": np.sqrt(mse),
        "R2": r2_score(actual, predicted)
    }

results = []
predictions = {}

# MODEL 1: Simple Linear Regression
X_train_simple = train[["Total_Discharges"]]
X_test_simple = test[["Total_Discharges"]]

simple_model = LinearRegression()
simple_model.fit(X_train_simple, y_train)

simple_pred = simple_model.predict(X_test_simple)

results.append(
    evaluate_model("Simple Linear Regression",
                   y_test, simple_pred)
)

predictions["Simple"] = simple_pred

# MODEL 2: Improved Multiple Linear Regression

numeric_features = [
    "Total_Discharges",
    "Reporting_Year"
]

categorical_features = [
    "DRG_Code",
    "State",
    "Provider_Volume_Band"
]

preprocessor = ColumnTransformer(
    transformers=[
        (
            "categorical",
            OneHotEncoder(
                handle_unknown="ignore",
                drop="first"
            ),
            categorical_features
        ),
        (
            "numeric",
            "passthrough",
            numeric_features
        )
    ]
)

multiple_model = Pipeline([
    ("preprocessor", preprocessor),
    ("regression", LinearRegression())
])

X_train_multiple = train[
    numeric_features + categorical_features
]

X_test_multiple = test[
    numeric_features + categorical_features
]

multiple_model.fit(X_train_multiple, y_train)

multiple_pred = multiple_model.predict(X_test_multiple)

results.append(
    evaluate_model("Multiple Linear Regression",
                   y_test, multiple_pred)
)

predictions["Multiple"] = multiple_pred

# Save evaluation metrics
metrics_df = pd.DataFrame(results)
metrics_df.to_csv(
    f"{OUTPUT_DIR}/Regression_Metrics.csv",
    index=False
)

print("\nREGRESSION MODEL PERFORMANCE")
print(metrics_df.round(4).to_string(index=False))

# Save actual vs predicted values
prediction_df = pd.DataFrame({
    "Actual_Payment": y_test.values,
    "Simple_Predicted": simple_pred,
    "Multiple_Predicted": multiple_pred,
    "Reporting_Year": test["Reporting_Year"].values
})

prediction_df.to_csv(
    f"{OUTPUT_DIR}/Regression_Predictions.csv",
    index=False
)

# Save simple regression coefficients
simple_coefficients = pd.DataFrame({
    "Variable": ["Total_Discharges"],
    "Coefficient": [simple_model.coef_[0]]
})

simple_coefficients.to_csv(
    f"{OUTPUT_DIR}/Simple_Regression_Coefficients.csv",
    index=False
)

# Save multiple regression coefficients
feature_names = (
    multiple_model.named_steps["preprocessor"]
    .get_feature_names_out()
)

coefficients = pd.DataFrame({
    "Feature": feature_names,
    "Coefficient": multiple_model
        .named_steps["regression"].coef_
})

coefficients.to_csv(
    f"{OUTPUT_DIR}/Multiple_Regression_Coefficients.csv",
    index=False
)

# Visualization 1: Actual vs Predicted
plt.figure(figsize=(9, 6))
plt.scatter(y_test, multiple_pred, alpha=0.35)

minimum = min(y_test.min(), multiple_pred.min())
maximum = max(y_test.max(), multiple_pred.max())

plt.plot([minimum, maximum], [minimum, maximum],
         linestyle="--")

plt.xlabel("Actual Average Total Payment")
plt.ylabel("Predicted Average Total Payment")
plt.title("Multiple Linear Regression: Actual vs Predicted")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/Actual_vs_Predicted.png", dpi=300)
plt.close()

# Visualization 2: Residual Plot
residuals = y_test.values - multiple_pred

plt.figure(figsize=(9, 6))
plt.scatter(multiple_pred, residuals, alpha=0.35)
plt.axhline(y=0, linestyle="--")
plt.xlabel("Predicted Average Total Payment")
plt.ylabel("Residuals")
plt.title("Multiple Linear Regression: Residual Plot")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/Residual_Plot.png", dpi=300)
plt.close()

# Visualization 3: Model Comparison
plt.figure(figsize=(8, 5))
plt.bar(metrics_df["Model"], metrics_df["RMSE"])
plt.ylabel("RMSE")
plt.title("Regression Model Comparison")
plt.xticks(rotation=10)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/Model_Comparison.png", dpi=300)
plt.close()

print("\nDATASET SUMMARY")
print("Total records:", len(df))
print("Training records:", len(train))
print("Testing records:", len(test))

print("\nFILES SAVED IN:", OUTPUT_DIR)
print("1. Regression_Metrics.csv")
print("2. Regression_Predictions.csv")
print("3. Simple_Regression_Coefficients.csv")
print("4. Multiple_Regression_Coefficients.csv")
print("5. Actual_vs_Predicted.png")
print("6. Residual_Plot.png")
print("7. Model_Comparison.png")

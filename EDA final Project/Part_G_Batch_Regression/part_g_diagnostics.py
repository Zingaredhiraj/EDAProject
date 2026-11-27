
import os
import numpy as np
import pandas as pd
from scipy.stats import skew
from statsmodels.stats.outliers_influence import variance_inflation_factor
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression

base = os.path.dirname(os.path.abspath(__file__))
df = pd.read_csv(os.path.join(base, "regression_dataset.csv"))
df = df.replace([np.inf, -np.inf], np.nan).dropna()

train = df[df.reporting_year < 2024].copy()
test = df[df.reporting_year == 2024].copy()

numeric = ["total_discharges", "reporting_year"]
categorical = [
    "state_region_group",
    "provider_volume_band",
    "discharge_volume_band"
]
features = numeric + categorical

prep = ColumnTransformer([
    ("num", "passthrough", numeric),
    ("cat", OneHotEncoder(drop="first", handle_unknown="ignore"),
     categorical)
])

model = Pipeline([
    ("prep", prep),
    ("reg", LinearRegression())
])

model.fit(train[features], train.target_payment)
pred = model.predict(test[features])

residual = test.target_payment.to_numpy() - pred

# Residual diagnostics
diagnostics = pd.DataFrame([{
    "Residual_Mean": residual.mean(),
    "Residual_Std": residual.std(),
    "Residual_Skewness": skew(residual),
    "Residual_Min": residual.min(),
    "Residual_Max": residual.max(),
    "Outliers_Above_3SD": int(
        (np.abs(residual - residual.mean()) >
         3 * residual.std()).sum()
    )
}])

diagnostics.to_csv(
    os.path.join(base, "results", "residual_diagnostics.csv"),
    index=False
)

# VIF on numeric predictors
vif_data = train[numeric].astype(float)
vif = pd.DataFrame({
    "Feature": numeric,
    "VIF": [
        variance_inflation_factor(vif_data.values, i)
        for i in range(vif_data.shape[1])
    ]
})

vif.to_csv(
    os.path.join(base, "results", "numeric_vif.csv"),
    index=False
)

print("\nRESIDUAL DIAGNOSTICS")
print(diagnostics.to_string(index=False))

print("\nNUMERIC PREDICTOR VIF")
print(vif.to_string(index=False))

print("\nDiagnostics saved successfully.")

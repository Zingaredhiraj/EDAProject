
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import skew, kurtosis

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = r"C:\Users\kshir\OneDrive\Desktop\EDA final Project"

INPUT_CSV = os.path.join(
    BASE_DIR,
    "reports",
    "data_quality",
    "final_audit",
    "curated",
    "medimetrics_curated.csv"
)

OUTPUT_DIR = os.path.join(BASE_DIR, "reports", "eda")
CHARTS_DIR = os.path.join(OUTPUT_DIR, "charts")

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(CHARTS_DIR, exist_ok=True)

print("Loading curated dataset...")

if not os.path.exists(INPUT_CSV):
    raise FileNotFoundError(f"Input file not found: {INPUT_CSV}")

df = pd.read_csv(INPUT_CSV)

print(f"Loaded {len(df)} rows and {len(df.columns)} columns.")

if df.empty:
    raise ValueError("The curated dataset is empty.")

# ============================================================
# REQUIRED COLUMN VALIDATION
# ============================================================

required_columns = [
    "ReportingYear",
    "Tot_Dschrgs",
    "Avg_Submtd_Cvrd_Chrg",
    "Avg_Tot_Pymt_Amt",
    "Avg_Mdcr_Pymt_Amt",
    "ChargeToPaymentRatio",
    "Rndrng_Prvdr_CCN",
    "Rndrng_Prvdr_State_Abrvtn",
    "StateRegionGroup",
    "DischargeVolumeBand",
    "PaymentBand",
    "ChargeBand",
    "ProviderVolumeBand",
    "HighPaymentFlag"
]

missing_required = [
    col for col in required_columns if col not in df.columns
]

if missing_required:
    raise ValueError(
        f"Required columns missing from curated dataset: {missing_required}"
    )

# ============================================================
# 1. NUMERICAL ANALYSIS
# ============================================================

# Only meaningful continuous measures are analyzed numerically.
# Identifier and classification columns are excluded.

numeric_cols = [
    "Tot_Dschrgs",
    "Avg_Submtd_Cvrd_Chrg",
    "Avg_Tot_Pymt_Amt",
    "Avg_Mdcr_Pymt_Amt",
    "ChargeToPaymentRatio"
]

num_summary = []

for col in numeric_cols:

    series = pd.to_numeric(df[col], errors="coerce").dropna()

    if series.empty:
        print(f"Skipping {col}: no valid numerical observations.")
        continue

    q1 = series.quantile(0.25)
    q2 = series.quantile(0.50)
    q3 = series.quantile(0.75)
    iqr = q3 - q1

    num_summary.append({
        "Column": col,
        "Count": len(series),
        "MissingValues": int(df[col].isna().sum()),
        "Mean": series.mean(),
        "Median": series.median(),
        "Min": series.min(),
        "Max": series.max(),
        "Variance": series.var(),
        "StdDev": series.std(),
        "Q1": q1,
        "Q2": q2,
        "Q3": q3,
        "IQR": iqr,
        "Skewness": skew(series) if len(series) > 2 else np.nan,
        "Kurtosis": kurtosis(series) if len(series) > 3 else np.nan
    })

    # Histogram
    plt.figure(figsize=(8, 5))
    sns.histplot(series, kde=True, bins=30)
    plt.title(f"Histogram of {col}")
    plt.xlabel(col)
    plt.ylabel("Frequency")
    plt.tight_layout()
    plt.savefig(
        os.path.join(CHARTS_DIR, f"hist_{col}.png"),
        dpi=300
    )
    plt.close()

    # Boxplot
    plt.figure(figsize=(8, 4))
    sns.boxplot(x=series)
    plt.title(f"Boxplot of {col}")
    plt.xlabel(col)
    plt.tight_layout()
    plt.savefig(
        os.path.join(CHARTS_DIR, f"box_{col}.png"),
        dpi=300
    )
    plt.close()

num_summary_df = pd.DataFrame(num_summary)

num_summary_path = os.path.join(
    OUTPUT_DIR, "numerical_summary.csv"
)

num_summary_df.to_csv(num_summary_path, index=False)

print("Numerical summary completed.")

# ============================================================
# 2. CATEGORICAL ANALYSIS
# ============================================================

# Codes and identifiers are treated as categorical variables,
# not continuous numerical measurements.

cat_fields = [
    "ReportingYear",
    "Rndrng_Prvdr_State_Abrvtn",
    "Rndrng_Prvdr_State_FIPS",
    "Rndrng_Prvdr_Zip5",
    "Rndrng_Prvdr_RUCA",
    "StateRegionGroup",
    "DRG_Cd",
    "DRG_Desc",
    "DischargeVolumeBand",
    "PaymentBand",
    "ChargeBand",
    "ProviderVolumeBand",
    "HighPaymentFlag"
]

cat_freq = []

for col in cat_fields:

    if col not in df.columns:
        print(f"Categorical column unavailable: {col}")
        continue

    freq = df[col].value_counts(dropna=False)
    percentages = (freq / len(df)) * 100

    temp = pd.DataFrame({
        "Column": col,
        "Category": freq.index.astype(str),
        "Count": freq.values,
        "Percentage": percentages.values
    })

    cat_freq.append(temp)

if cat_freq:
    cat_freq_df = pd.concat(cat_freq, ignore_index=True)
else:
    cat_freq_df = pd.DataFrame(
        columns=["Column", "Category", "Count", "Percentage"]
    )

cat_freq_path = os.path.join(
    OUTPUT_DIR, "categorical_frequency.csv"
)

cat_freq_df.to_csv(cat_freq_path, index=False)

print("Categorical frequency analysis completed.")

# ============================================================
# 2.1 CATEGORICAL CROSS-TABULATION
# ============================================================

# Values represent percentages of the entire dataset,
# not percentages within each row.

cross_tab_path = os.path.join(
    OUTPUT_DIR, "categorical_cross_tabs.csv"
)

if {"DischargeVolumeBand", "PaymentBand"}.issubset(df.columns):

    cross = pd.crosstab(
        df["DischargeVolumeBand"],
        df["PaymentBand"],
        normalize="all"
    ) * 100

    cross.index.name = "DischargeVolumeBand"
    cross.columns.name = "PaymentBand"

    cross.to_csv(cross_tab_path)

    print("Categorical cross-tabulation completed.")

else:
    pd.DataFrame().to_csv(cross_tab_path)
    print("Cross-tabulation fields unavailable.")

# ============================================================
# 3. TEMPORAL ANALYSIS
# ============================================================

# ReportingYear is the available temporal dimension.
# No monthly or quarterly trend is assumed.

yearly = df.groupby("ReportingYear").agg(
    TotalDischarges=("Tot_Dschrgs", "sum"),
    Avg_SubmittedCoveredCharges=("Avg_Submtd_Cvrd_Chrg", "mean"),
    Avg_TotalPayment=("Avg_Tot_Pymt_Amt", "mean"),
    Avg_MedicarePayment=("Avg_Mdcr_Pymt_Amt", "mean")
).reset_index()

yearly = yearly.sort_values("ReportingYear")

yearly_path = os.path.join(
    OUTPUT_DIR, "yearly_trends.csv"
)

yearly.to_csv(yearly_path, index=False)

print("Yearly trend analysis completed.")

# ============================================================
# 4. GEOGRAPHIC ANALYSIS
# ============================================================

# State-level discharge analysis

state_agg = (
    df.groupby("Rndrng_Prvdr_State_Abrvtn")["Tot_Dschrgs"]
    .sum()
    .reset_index(name="TotalDischarges")
    .sort_values("TotalDischarges", ascending=False)
)

state_path = os.path.join(
    OUTPUT_DIR, "state_analysis.csv"
)

state_agg.to_csv(state_path, index=False)

# Region-level discharge analysis

region_agg = (
    df.groupby("StateRegionGroup")["Tot_Dschrgs"]
    .sum()
    .reset_index(name="TotalDischarges")
    .sort_values("TotalDischarges", ascending=False)
)

region_path = os.path.join(
    OUTPUT_DIR, "region_analysis.csv"
)

region_agg.to_csv(region_path, index=False)

print("Geographic analysis completed.")

# ============================================================
# 5. PROVIDER ANALYSIS
# ============================================================

# Provider-year grain: one CCN in one reporting year.
# The same CCN may appear in multiple years.

provider_grp = (
    df.groupby(["Rndrng_Prvdr_CCN", "ReportingYear"])["Tot_Dschrgs"]
    .sum()
    .reset_index(name="ProviderDischarges")
)

provider_top10 = (
    provider_grp.nlargest(10, "ProviderDischarges")
    .assign(Rank="Top10")
)

provider_bottom10 = (
    provider_grp.nsmallest(10, "ProviderDischarges")
    .assign(Rank="Bottom10")
)

provider_analysis = pd.concat(
    [provider_top10, provider_bottom10],
    ignore_index=True
)

provider_path = os.path.join(
    OUTPUT_DIR, "provider_analysis.csv"
)

provider_analysis.to_csv(provider_path, index=False)

# Unique provider analysis across all reporting years.
# This avoids treating repeated provider-year records as
# separate hospitals.

unique_provider_grp = (
    df.groupby("Rndrng_Prvdr_CCN")["Tot_Dschrgs"]
    .sum()
    .reset_index(name="TotalProviderDischarges")
)

unique_provider_top10 = (
    unique_provider_grp
    .nlargest(10, "TotalProviderDischarges")
)

unique_provider_path = os.path.join(
    OUTPUT_DIR, "unique_provider_analysis.csv"
)

unique_provider_top10.to_csv(
    unique_provider_path,
    index=False
)

print("Provider analysis completed.")

# ============================================================
# 6. OUTCOME / PERFORMANCE ANALYSIS
# ============================================================

performance = {
    "TotalRows": len(df),
    "TotalDischarges": df["Tot_Dschrgs"].sum(),
    "Avg_SubmittedCoveredCharges": df["Avg_Submtd_Cvrd_Chrg"].mean(),
    "Avg_TotalPayment": df["Avg_Tot_Pymt_Amt"].mean(),
    "Avg_MedicarePayment": df["Avg_Mdcr_Pymt_Amt"].mean(),
    "Avg_ChargeToPaymentRatio": df["ChargeToPaymentRatio"].mean(),
    "UniqueProviders": df["Rndrng_Prvdr_CCN"].nunique(),
    "ReportingYears": df["ReportingYear"].nunique()
}

perf_df = pd.DataFrame([performance])

perf_path = os.path.join(
    OUTPUT_DIR, "performance_analysis.csv"
)

perf_df.to_csv(perf_path, index=False)

print("Performance analysis completed.")

# ============================================================
# 7. EDA FINDINGS SUMMARY
# ============================================================

findings = []

findings.append("MEDICARE INPATIENT HOSPITAL DATA - EDA FINDINGS")
findings.append("=" * 60)

findings.append(f"Total records analyzed: {len(df)}")
findings.append(f"Total columns available: {len(df.columns)}")
findings.append(
    f"Unique providers (CCN): {df['Rndrng_Prvdr_CCN'].nunique()}"
)

findings.append(
    f"Numerical measures analyzed: {', '.join(numeric_cols)}"
)

available_cat_fields = [
    col for col in cat_fields if col in df.columns
]

findings.append(
    f"Categorical fields analyzed: {', '.join(available_cat_fields)}"
)

years = sorted(df["ReportingYear"].dropna().unique().tolist())

findings.append(f"Reporting years present: {years}")

findings.append(
    "Temporal analysis is performed at reporting-year level. "
    "Monthly and quarterly trends are not calculated because "
    "no corresponding date fields are available."
)

if not state_agg.empty:
    top_states = state_agg.head(3)[
        "Rndrng_Prvdr_State_Abrvtn"
    ].astype(str).tolist()

    findings.append(
        f"Top 3 states by total discharges: {top_states}"
    )

if not region_agg.empty:
    top_regions = region_agg.head(3)[
        "StateRegionGroup"
    ].astype(str).tolist()

    findings.append(
        f"Regions ranked by total discharges: {top_regions}"
    )

if not unique_provider_top10.empty:
    top_providers = unique_provider_top10.head(3)[
        "Rndrng_Prvdr_CCN"
    ].astype(str).tolist()

    findings.append(
        f"Top 3 unique providers by total discharges: {top_providers}"
    )

findings.append(
    "Provider-year rankings and unique-provider rankings "
    "are reported separately."
)

findings.append(
    "Categorical cross-tab percentages represent percentages "
    "of all records in the dataset."
)

findings_path = os.path.join(
    OUTPUT_DIR, "eda_findings.txt"
)

with open(findings_path, "w", encoding="utf-8") as file:
    file.write("\n".join(findings))

print("EDA findings summary completed.")

# ============================================================
# COMPLETION
# ============================================================

print("\nEDA COMPLETED SUCCESSFULLY")

print(f"Output directory: {OUTPUT_DIR}")
print(f"Charts directory: {CHARTS_DIR}")
print(f"Numerical measures analyzed: {len(num_summary_df)}")
print(f"Categorical fields analyzed: {len(available_cat_fields)}")
print(f"Reporting years analyzed: {len(years)}")

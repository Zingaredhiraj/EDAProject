
import pandas as pd

# Load dataset
df = pd.read_csv("medimetrics_100k.csv")

print("=" * 65)
print("       MEDIMETRICS - STATISTICAL PROFILING")
print("=" * 65)

# Select numerical columns
numerical_columns = [
    "Tot_Dschrgs",
    "Avg_Submtd_Cvrd_Chrg",
    "Avg_Tot_Pymt_Amt",
    "Avg_Mdcr_Pymt_Amt"
]

# 1. Descriptive Statistics
print("\n1. DESCRIPTIVE STATISTICS")

print(
    df[numerical_columns]
    .describe()
    .round(2)
    .to_string()
)

# 2. Unique Hospitals
print("\n2. UNIQUE HOSPITALS")
print(df["Rndrng_Prvdr_CCN"].nunique())

# 3. Unique DRG Codes
print("\n3. UNIQUE DRG CODES")
print(df["DRG_Cd"].nunique())

# 4. Unique States
print("\n4. UNIQUE STATES")
print(df["Rndrng_Prvdr_State_Abrvtn"].nunique())

# 5. Display Unique State Abbreviations
print("\n5. UNIQUE STATE ABBREVIATIONS")
print(
    sorted(
        df["Rndrng_Prvdr_State_Abrvtn"]
        .dropna()
        .unique()
    )
)

# 6. Unique Reporting Years
print("\n6. UNIQUE REPORTING YEARS")
print(sorted(df["ReportingYear"].unique()))

print("\n" + "=" * 65)
print("       STATISTICAL PROFILING COMPLETED")
print("=" * 65)

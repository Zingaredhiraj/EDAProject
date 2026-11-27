
import pandas as pd
import os

# Dataset path
file_path = "medimetrics_100k.csv"

print("=" * 60)
print("          MEDIMETRICS - DATASET PROFILING")
print("=" * 60)

# Check whether file exists
if not os.path.exists(file_path):
    print("Dataset file not found!")
else:
    # Load dataset
    df = pd.read_csv(file_path)

    # 1. Dataset dimensions
    print("\n1. DATASET DIMENSIONS")
    print("Total Rows:", df.shape[0])
    print("Total Columns:", df.shape[1])

    # 2. Column names
    print("\n2. COLUMN NAMES")
    for i, column in enumerate(df.columns, start=1):
        print(i, column)

    # 3. Data types
    print("\n3. DATA TYPES")
    print(df.dtypes)

    # 4. Missing values
    print("\n4. MISSING VALUES")
    print(df.isnull().sum())

    # 5. Duplicate records
    print("\n5. DUPLICATE RECORDS")
    print("Duplicates:", df.duplicated().sum())

    # 6. Year-wise distribution
    print("\n6. REPORTING YEAR DISTRIBUTION")
    print(df["ReportingYear"].value_counts().sort_index())

    print("\n" + "=" * 60)
    print("       DATASET PROFILING COMPLETED")
    print("=" * 60)

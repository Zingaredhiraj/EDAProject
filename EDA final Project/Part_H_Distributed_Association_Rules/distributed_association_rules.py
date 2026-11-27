
import os
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import psycopg2
from mlxtend.frequent_patterns import apriori, association_rules


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

MIN_SUPPORT = 0.03
MIN_CONFIDENCE = 0.50
MIN_LIFT = 1.0

COLUMNS = [
    "discharge_volume_band",
    "payment_band",
    "charge_band",
    "provider_volume_band",
]


# --------------------------------------------------
# 2. EXTRACT DATA FROM CITUS
# --------------------------------------------------

print("[1/7] Connecting to Citus Distributed DW...")

password = os.environ.get("CITUS_DB_PASSWORD")
if not password:
    raise RuntimeError(
        "Set CITUS_DB_PASSWORD before running the script."
    )

connection = psycopg2.connect(
    host="localhost",
    port=5435,
    dbname="medicare_distributed_dw",
    user="postgres",
    password=password,
    sslmode="disable",
)

query = """
SELECT
    discharge_volume_band,
    payment_band,
    charge_band,
    provider_volume_band
FROM dw.fact_medicare
ORDER BY fact_key
"""

try:
    with connection.cursor() as cursor:
        cursor.execute(query)
        records = cursor.fetchall()
finally:
    connection.close()

df = pd.DataFrame(records, columns=COLUMNS)

print("Extracted records:", len(df))

if df.empty:
    raise ValueError("No Medicare records were extracted.")


# --------------------------------------------------
# 3. PREPARE TRANSACTIONS
# --------------------------------------------------

print("[2/7] Preparing categorical transactions...")

for column in COLUMNS:
    df[column] = (
        df[column]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )

    df[column] = column + "=" + df[column]

transactions = pd.get_dummies(
    df,
    prefix="",
    prefix_sep="",
    dtype=bool,
)

print("Transaction matrix:", transactions.shape)


# --------------------------------------------------
# 4. APRIORI FREQUENT ITEMSETS
# --------------------------------------------------

print("[3/7] Running Apriori algorithm...")

frequent_itemsets = apriori(
    transactions,
    min_support=MIN_SUPPORT,
    use_colnames=True,
    max_len=4,
    low_memory=True,
)

frequent_itemsets["length"] = (
    frequent_itemsets["itemsets"].apply(len)
)

frequent_itemsets = frequent_itemsets.sort_values(
    ["support", "length"],
    ascending=[False, False],
).reset_index(drop=True)

frequent_output = frequent_itemsets.copy()

frequent_output["itemsets"] = frequent_output[
    "itemsets"
].apply(lambda x: " AND ".join(sorted(x)))

frequent_output.to_csv(
    OUTPUT_DIR / "frequent_itemsets.csv",
    index=False,
)

print("Frequent itemsets:", len(frequent_itemsets))


# --------------------------------------------------
# 5. GENERATE ASSOCIATION RULES
# --------------------------------------------------

print("[4/7] Generating association rules...")

if frequent_itemsets.empty:
    rules = pd.DataFrame()
else:
    rules = association_rules(
        frequent_itemsets,
        metric="confidence",
        min_threshold=MIN_CONFIDENCE,
        num_itemsets=len(df),
    )

if not rules.empty:
    rules = rules[rules["lift"] > MIN_LIFT].copy()

    rules = rules.sort_values(
        ["lift", "confidence", "support"],
        ascending=False,
    ).reset_index(drop=True)

    rules["antecedents"] = rules[
        "antecedents"
    ].apply(lambda x: " AND ".join(sorted(x)))

    rules["consequents"] = rules[
        "consequents"
    ].apply(lambda x: " AND ".join(sorted(x)))

    output_columns = [
        "antecedents",
        "consequents",
        "support",
        "confidence",
        "lift",
        "leverage",
        "conviction",
    ]

    rules_output = rules[output_columns].copy()
else:
    rules_output = pd.DataFrame(
        columns=[
            "antecedents",
            "consequents",
            "support",
            "confidence",
            "lift",
            "leverage",
            "conviction",
        ]
    )

rules_output.to_csv(
    OUTPUT_DIR / "association_rules.csv",
    index=False,
)

print("Strong association rules:", len(rules_output))


# --------------------------------------------------
# 6. SAVE TOP RULES
# --------------------------------------------------

print("[5/7] Saving top association rules...")

top_rules = rules_output.head(20).copy()

top_rules.to_csv(
    OUTPUT_DIR / "top_20_association_rules.csv",
    index=False,
)


# --------------------------------------------------
# 7. GENERATE CHARTS
# --------------------------------------------------

print("[6/7] Generating visualizations...")

# Chart 1: Top frequent itemsets
top_itemsets = frequent_output.head(15).iloc[::-1]

plt.figure(figsize=(12, 8))

plt.barh(
    top_itemsets["itemsets"],
    top_itemsets["support"],
)

plt.xlabel("Support")
plt.ylabel("Itemset")
plt.title("Top 15 Frequent Medicare Itemsets")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "top_frequent_itemsets.png",
    dpi=200,
    bbox_inches="tight",
)

plt.close()


# Chart 2: Support vs Confidence
plt.figure(figsize=(10, 6))

if not rules_output.empty:
    scatter = plt.scatter(
        rules_output["support"],
        rules_output["confidence"],
        c=rules_output["lift"],
        cmap="viridis",
        alpha=0.7,
    )

    plt.colorbar(scatter, label="Lift")
else:
    plt.text(
        0.5,
        0.5,
        "No rules meet the selected thresholds",
        ha="center",
        va="center",
        transform=plt.gca().transAxes,
    )

plt.xlabel("Support")
plt.ylabel("Confidence")
plt.title("Association Rules: Support vs Confidence")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "support_confidence_lift.png",
    dpi=200,
)

plt.close()


# Chart 3: Top rules by lift
plt.figure(figsize=(12, 8))

if not top_rules.empty:
    chart_rules = top_rules.head(10).copy()

    chart_rules["rule"] = (
        chart_rules["antecedents"]
        + " -> "
        + chart_rules["consequents"]
    )

    chart_rules = chart_rules.iloc[::-1]

    plt.barh(
        chart_rules["rule"],
        chart_rules["lift"],
    )
else:
    plt.text(
        0.5,
        0.5,
        "No strong rules found",
        ha="center",
        va="center",
        transform=plt.gca().transAxes,
    )

plt.xlabel("Lift")
plt.title("Top 10 Medicare Association Rules by Lift")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "top_rules_by_lift.png",
    dpi=200,
    bbox_inches="tight",
)

plt.close()


# --------------------------------------------------
# 8. SUMMARY REPORT
# --------------------------------------------------

print("[7/7] Writing analysis summary...")

summary = f"""
PART H - DISTRIBUTED ASSOCIATION RULE MINING
============================================

Database: medicare_distributed_dw
Architecture: Citus PostgreSQL Distributed DW

Total transactions: {len(df)}
Transaction attributes: {len(COLUMNS)}
Unique transaction items: {transactions.shape[1]}

Algorithm: Apriori
Minimum support: {MIN_SUPPORT}
Minimum confidence: {MIN_CONFIDENCE}
Minimum lift: Greater than {MIN_LIFT}

Frequent itemsets: {len(frequent_itemsets)}
Strong association rules: {len(rules_output)}

Output files:
1. frequent_itemsets.csv
2. association_rules.csv
3. top_20_association_rules.csv
4. top_frequent_itemsets.png
5. support_confidence_lift.png
6. top_rules_by_lift.png
7. association_summary.txt
"""

(OUTPUT_DIR / "association_summary.txt").write_text(
    summary,
    encoding="utf-8",
)

print("\nASSOCIATION RULE MINING SUMMARY")
print(summary)

if not rules_output.empty:
    print("\nTOP 10 ASSOCIATION RULES")
    print(
        rules_output[
            [
                "antecedents",
                "consequents",
                "support",
                "confidence",
                "lift",
            ]
        ].head(10).to_string(index=False)
    )

print("\nSUCCESS: Distributed Association Rule Mining completed!")
print("Output folder:", OUTPUT_DIR)

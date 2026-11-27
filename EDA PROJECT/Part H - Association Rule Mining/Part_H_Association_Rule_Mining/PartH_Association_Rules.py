import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from mlxtend.preprocessing import TransactionEncoder
from mlxtend.frequent_patterns import apriori, association_rules

# --------------------------------------------------
# 1. PATHS AND CONFIGURATION
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

INPUT_FILE = os.path.join(BASE_DIR, "PartH_Transactions.csv")
OUTPUT_DIR = os.path.join(BASE_DIR, "PartH_Results")

os.makedirs(OUTPUT_DIR, exist_ok=True)

MIN_SUPPORT = 0.02
MIN_CONFIDENCE = 0.50
MIN_LIFT = 1.00

# --------------------------------------------------
# 2. LOAD TRANSACTION DATA
# --------------------------------------------------

print("\nPART H - ASSOCIATION RULE MINING")
print("=" * 55)

df = pd.read_csv(INPUT_FILE, encoding="utf-8-sig")

columns = [
    "PaymentBand",
    "ProviderVolumeBand",
    "DischargeVolumeBand",
    "StateRegionGroup"
]

df = df[columns].fillna("Unknown").astype(str)

print("\nDataset Information")
print("-" * 55)
print("Total transactions:", len(df))
print("Transaction attributes:", len(columns))

# --------------------------------------------------
# 3. CONVERT RECORDS INTO TRANSACTION ITEMS
# --------------------------------------------------

transactions = []

for _, row in df.iterrows():
    transaction = [
        "PAYMENT:" + row["PaymentBand"],
        "PROVIDER:" + row["ProviderVolumeBand"],
        "DISCHARGE:" + row["DischargeVolumeBand"],
        "REGION:" + row["StateRegionGroup"]
    ]
    transactions.append(transaction)

# One-hot encode transactions
encoder = TransactionEncoder()
encoded_array = encoder.fit(transactions).transform(transactions)

basket = pd.DataFrame(
    encoded_array,
    columns=encoder.columns_
)

print("\nTransaction Encoding")
print("-" * 55)
print("Unique items:", len(encoder.columns_))
print("Encoded matrix shape:", basket.shape)

# --------------------------------------------------
# 4. APPLY APRIORI ALGORITHM
# --------------------------------------------------

print("\nRunning Apriori Algorithm...")

frequent_itemsets = apriori(
    basket,
    min_support=MIN_SUPPORT,
    use_colnames=True
)

if frequent_itemsets.empty:
    raise ValueError(
        "No frequent itemsets found. Lower MIN_SUPPORT."
    )

frequent_itemsets["itemsets"] = frequent_itemsets[
    "itemsets"
].apply(lambda x: ", ".join(sorted(x)))

frequent_itemsets = frequent_itemsets.sort_values(
    "support",
    ascending=False
)

frequent_itemsets.to_csv(
    os.path.join(OUTPUT_DIR, "Frequent_Itemsets.csv"),
    index=False
)

print("Frequent itemsets found:", len(frequent_itemsets))

# --------------------------------------------------
# 5. GENERATE ASSOCIATION RULES
# --------------------------------------------------

print("\nGenerating Association Rules...")

rules = association_rules(
    apriori(
        basket,
        min_support=MIN_SUPPORT,
        use_colnames=True
    ),
    metric="confidence",
    min_threshold=MIN_CONFIDENCE
)

if rules.empty:
    print("No rules found at the selected thresholds.")
    rules = pd.DataFrame()
else:
    rules = rules[rules["lift"] >= MIN_LIFT].copy()

    rules["antecedents"] = rules["antecedents"].apply(
        lambda x: ", ".join(sorted(x))
    )

    rules["consequents"] = rules["consequents"].apply(
        lambda x: ", ".join(sorted(x))
    )

    rules = rules.sort_values(
        ["lift", "confidence"],
        ascending=False
    )

    rules.to_csv(
        os.path.join(OUTPUT_DIR, "Association_Rules.csv"),
        index=False
    )

print("Association rules found:", len(rules))

# --------------------------------------------------
# 6. SAVE TOP RULES
# --------------------------------------------------

if not rules.empty:
    rules.head(10).to_csv(
        os.path.join(OUTPUT_DIR, "Top_10_Association_Rules.csv"),
        index=False
    )

# --------------------------------------------------
# 7. VISUALIZATION 1 - TOP FREQUENT ITEMSETS
# --------------------------------------------------

top_items = frequent_itemsets.head(10).copy()

plt.figure(figsize=(12, 7))
sns.barplot(
    data=top_items,
    x="support",
    y="itemsets"
)
plt.title("Top 10 Frequent Itemsets")
plt.xlabel("Support")
plt.ylabel("Frequent Itemsets")
plt.tight_layout()

plt.savefig(
    os.path.join(OUTPUT_DIR, "Top_Frequent_Itemsets.png"),
    dpi=300
)
plt.close()

# --------------------------------------------------
# 8. VISUALIZATION 2 - SUPPORT VS CONFIDENCE
# --------------------------------------------------

if not rules.empty:
    plt.figure(figsize=(10, 7))
    sns.scatterplot(
        data=rules,
        x="support",
        y="confidence",
        size="lift",
        hue="lift",
        sizes=(50, 300)
    )
    plt.title("Association Rules: Support vs Confidence")
    plt.tight_layout()

    plt.savefig(
        os.path.join(OUTPUT_DIR, "Support_vs_Confidence.png"),
        dpi=300
    )
    plt.close()

# --------------------------------------------------
# 9. VISUALIZATION 3 - TOP RULES BY LIFT
# --------------------------------------------------

if not rules.empty:
    top_rules = rules.head(10).copy()

    top_rules["Rule"] = (
        top_rules["antecedents"]
        + " -> "
        + top_rules["consequents"]
    )

    plt.figure(figsize=(13, 8))
    sns.barplot(
        data=top_rules,
        x="lift",
        y="Rule"
    )
    plt.title("Top 10 Association Rules by Lift")
    plt.xlabel("Lift")
    plt.ylabel("Association Rules")
    plt.tight_layout()

    plt.savefig(
        os.path.join(OUTPUT_DIR, "Top_Association_Rules_by_Lift.png"),
        dpi=300
    )
    plt.close()

# --------------------------------------------------
# 10. SAVE SUMMARY
# --------------------------------------------------

with open(
    os.path.join(OUTPUT_DIR, "PartH_Summary.txt"),
    "w",
    encoding="utf-8"
) as file:

    file.write("PART H - ASSOCIATION RULE MINING\n")
    file.write("=" * 50 + "\n\n")

    file.write(f"Total transactions: {len(df)}\n")
    file.write(f"Transaction attributes: {len(columns)}\n")
    file.write(f"Unique items: {len(encoder.columns_)}\n")
    file.write(f"Minimum support: {MIN_SUPPORT}\n")
    file.write(f"Minimum confidence: {MIN_CONFIDENCE}\n")
    file.write(f"Minimum lift: {MIN_LIFT}\n")
    file.write(
        f"Frequent itemsets: {len(frequent_itemsets)}\n"
    )
    file.write(f"Association rules: {len(rules)}\n")

print("\n" + "=" * 55)
print("PART H ANALYSIS COMPLETED")
print("=" * 55)

print("Frequent itemsets:", len(frequent_itemsets))
print("Association rules:", len(rules))
print("Output folder:", OUTPUT_DIR)

if not rules.empty:
    print("\nTOP 10 ASSOCIATION RULES")
    print(
        rules[
            ["antecedents", "consequents",
             "support", "confidence", "lift"]
        ].head(10).to_string(index=False)
    )

print("\nAll results saved successfully.")

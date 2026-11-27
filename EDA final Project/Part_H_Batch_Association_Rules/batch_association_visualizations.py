
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)

RULES_FILE = RESULTS_DIR / "apriori_association_rules.csv"
ITEMSETS_FILE = RESULTS_DIR / "apriori_frequent_itemsets.csv"

print("PART H - BATCH ASSOCIATION RULE VISUALIZATIONS")

rules = pd.read_csv(RULES_FILE)
itemsets = pd.read_csv(ITEMSETS_FILE)

# Normalize column names for compatibility.
rules.columns = rules.columns.str.strip().str.lower()
itemsets.columns = itemsets.columns.str.strip().str.lower()

required_rule_columns = [
    "support", "confidence", "lift"
]

for column in required_rule_columns:
    if column not in rules.columns:
        raise ValueError(
            f"Missing column in rules CSV: {column}. "
            f"Available columns: {list(rules.columns)}"
        )

if "support" not in itemsets.columns:
    raise ValueError(
        "Missing support column in frequent itemsets CSV."
    )

if "itemsets" not in itemsets.columns:
    raise ValueError(
        "Missing itemsets column in frequent itemsets CSV."
    )

if rules.empty or itemsets.empty:
    raise ValueError(
        "Association rules or frequent itemsets CSV is empty."
    )

for column in required_rule_columns:
    rules[column] = pd.to_numeric(
        rules[column], errors="raise"
    )

itemsets["support"] = pd.to_numeric(
    itemsets["support"], errors="raise"
)

print(f"Loaded {len(rules)} Apriori rules.")
print(f"Loaded {len(itemsets)} frequent itemsets.")

# ------------------------------------------------------------
# CHART 1 - SUPPORT, CONFIDENCE AND LIFT
# ------------------------------------------------------------

print("[1/3] Creating support-confidence-lift chart...")

fig, ax = plt.subplots(figsize=(11, 7))

scatter = ax.scatter(
    rules["support"],
    rules["confidence"],
    c=rules["lift"],
    cmap="viridis",
    s=65,
    alpha=0.75,
    edgecolors="none",
)

fig.colorbar(
    scatter, ax=ax, label="Lift"
)

ax.set_title(
    "Batch Association Rules - Support vs Confidence"
)
ax.set_xlabel("Support")
ax.set_ylabel("Confidence")
ax.grid(alpha=0.25)

fig.tight_layout()
fig.savefig(
    RESULTS_DIR / "support_confidence_lift.png",
    dpi=200,
    bbox_inches="tight",
)
plt.close(fig)

# ------------------------------------------------------------
# CHART 2 - TOP FREQUENT ITEMSETS
# ------------------------------------------------------------

print("[2/3] Creating frequent itemsets chart...")

top_itemsets = (
    itemsets.sort_values("support", ascending=False)
    .head(15)
    .copy()
)

top_itemsets["label"] = (
    top_itemsets["itemsets"]
    .astype(str)
    .str.slice(0, 75)
)

top_itemsets = top_itemsets.iloc[::-1]

fig, ax = plt.subplots(figsize=(13, 9))

ax.barh(
    top_itemsets["label"],
    top_itemsets["support"],
    color="steelblue",
)

ax.set_title(
    "Batch Apriori - Top 15 Frequent Itemsets"
)
ax.set_xlabel("Support")
ax.set_ylabel("Itemsets")

fig.tight_layout()
fig.savefig(
    RESULTS_DIR / "top_frequent_itemsets.png",
    dpi=200,
    bbox_inches="tight",
)
plt.close(fig)

# ------------------------------------------------------------
# CHART 3 - TOP ASSOCIATION RULES BY LIFT
# ------------------------------------------------------------

print("[3/3] Creating top rules by lift chart...")

top_rules = (
    rules.sort_values("lift", ascending=False)
    .head(15)
    .copy()
)

if (
    "antecedents" in top_rules.columns
    and "consequents" in top_rules.columns
):
    top_rules["label"] = (
        top_rules["antecedents"].astype(str)
        + " -> "
        + top_rules["consequents"].astype(str)
    )
else:
    top_rules["label"] = [
        f"Rule {index + 1}"
        for index in range(len(top_rules))
    ]

top_rules["label"] = (
    top_rules["label"].str.slice(0, 100)
)

top_rules = top_rules.iloc[::-1]

fig, ax = plt.subplots(figsize=(14, 10))

ax.barh(
    top_rules["label"],
    top_rules["lift"],
    color="seagreen",
)

ax.set_title(
    "Batch Apriori - Top 15 Association Rules by Lift"
)
ax.set_xlabel("Lift")
ax.set_ylabel("Association Rules")

fig.tight_layout()
fig.savefig(
    RESULTS_DIR / "top_rules_by_lift.png",
    dpi=200,
    bbox_inches="tight",
)
plt.close(fig)

print("\nSUCCESS: Three Batch charts generated!")
print("Charts saved in:", RESULTS_DIR)

for filename in [
    "support_confidence_lift.png",
    "top_frequent_itemsets.png",
    "top_rules_by_lift.png",
]:
    print("-", filename)

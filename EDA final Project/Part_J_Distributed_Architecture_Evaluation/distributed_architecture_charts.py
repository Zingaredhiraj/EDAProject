
# ============================================================
# PART J - DISTRIBUTED ARCHITECTURE EVALUATION
# CITUS POSTGRESQL - PERFORMANCE VISUALIZATIONS
# ============================================================

from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


# ============================================================
# 1. FOLDER CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "outputs"
CHART_DIR = BASE_DIR / "charts"

CHART_DIR.mkdir(parents=True, exist_ok=True)

benchmark_file = (
    OUTPUT_DIR / "distributed_query_types_benchmark.csv"
)

if not benchmark_file.exists():
    raise FileNotFoundError(
        f"Benchmark file not found: {benchmark_file}"
    )


# ============================================================
# 2. LOAD BENCHMARK RESULTS
# ============================================================

print("[1/5] Loading benchmark data...")

df = pd.read_csv(benchmark_file)

required_columns = [
    "Query_Type",
    "Run",
    "Execution_Time_ms",
]

for column in required_columns:
    if column not in df.columns:
        raise ValueError(
            f"Missing required column: {column}"
        )

df["Execution_Time_ms"] = pd.to_numeric(
    df["Execution_Time_ms"],
    errors="raise",
)

summary = (
    df.groupby("Query_Type")["Execution_Time_ms"]
    .agg(["mean", "min", "max", "std", "count"])
    .reset_index()
)

summary.columns = [
    "Query_Type",
    "Average_ms",
    "Minimum_ms",
    "Maximum_ms",
    "Std_Dev_ms",
    "Runs",
]

summary.to_csv(
    OUTPUT_DIR / "query_performance_summary.csv",
    index=False,
)

print(summary.to_string(index=False))


# ============================================================
# 3. CHART 1 - QUERY PERFORMANCE COMPARISON
# ============================================================

print("\n[2/5] Generating query performance chart...")

order = ["COUNT", "AGGREGATION", "JOIN"]

plot_data = (
    summary.set_index("Query_Type")
    .reindex(order)
)

fig, ax = plt.subplots(figsize=(10, 6))

bars = ax.bar(
    plot_data.index,
    plot_data["Average_ms"],
    color=["#2E86C1", "#E67E22", "#27AE60"],
)

for bar in bars:
    height = bar.get_height()

    ax.text(
        bar.get_x() + bar.get_width() / 2,
        height + 0.08,
        f"{height:.3f} ms",
        ha="center",
        fontsize=11,
    )

ax.set_title(
    "Citus Distributed Query Performance Comparison"
)

ax.set_xlabel("Query Type")
ax.set_ylabel("Average Execution Time (ms)")

ax.set_ylim(
    0,
    plot_data["Average_ms"].max() * 1.25,
)

plt.tight_layout()

plt.savefig(
    CHART_DIR / "query_performance_comparison.png",
    dpi=200,
)

plt.close()


# ============================================================
# 4. CHART 2 - SHARD DISTRIBUTION
# ============================================================

print("\n[3/5] Generating shard distribution chart...")

# Verified using Citus pg_dist_shard,
# pg_dist_placement, and pg_dist_node.

shard_data = pd.DataFrame(
    {
        "Worker": [
            "Worker 1",
            "Worker 2",
        ],
        "Medicare Fact": [
            16,
            16,
        ],
        "Spark Summary": [
            16,
            16,
        ],
    }
)

shard_data.to_csv(
    OUTPUT_DIR / "shard_distribution.csv",
    index=False,
)

ax = shard_data.set_index("Worker").plot(
    kind="bar",
    figsize=(10, 6),
    color=["#3498DB", "#F39C12"],
)

ax.set_title(
    "Citus Shard Distribution Across Workers"
)

ax.set_xlabel("Worker Node")
ax.set_ylabel("Shard Placements")

ax.set_ylim(0, 20)

ax.legend(title="Distributed Table")

plt.xticks(rotation=0)

for container in ax.containers:
    ax.bar_label(container)

plt.tight_layout()

plt.savefig(
    CHART_DIR / "shard_distribution.png",
    dpi=200,
)

plt.close()


# ============================================================
# 5. CHART 3 - QUERY EXECUTION VARIABILITY
# ============================================================

print("\n[4/5] Generating execution variability chart...")

pivot = df.pivot_table(
    index="Run",
    columns="Query_Type",
    values="Execution_Time_ms",
    aggfunc="mean",
)

pivot = pivot.reindex(
    columns=order
)

ax = pivot.plot(
    kind="line",
    marker="o",
    linewidth=2,
    figsize=(11, 6),
)

ax.set_title(
    "Distributed Query Execution Time Across Five Runs"
)

ax.set_xlabel("Benchmark Run")
ax.set_ylabel("Execution Time (ms)")

ax.set_xticks(sorted(df["Run"].unique()))

ax.grid(alpha=0.3)

ax.legend(title="Query Type")

plt.tight_layout()

plt.savefig(
    CHART_DIR / "query_execution_variability.png",
    dpi=200,
)

plt.close()


# ============================================================
# 6. SAVE ARCHITECTURE SUMMARY
# ============================================================

print("\n[5/5] Saving architecture evaluation summary...")

summary_text = f"""
PART J - DISTRIBUTED ARCHITECTURE EVALUATION
============================================

Platform:
Citus PostgreSQL Distributed Data Warehouse

Cluster:
1 Coordinator
2 Active Worker Nodes

Medicare Records:
100000

Distributed Tables:
dw.fact_medicare - 32 shards
dw.spark_provider_year_summary - 32 shards

Reference Tables:
dw.dim_drg
dw.dim_geography
dw.dim_provider
dw.dim_year

Shard Distribution:
Worker 1 - 16 fact shards and 16 summary shards
Worker 2 - 16 fact shards and 16 summary shards

QUERY PERFORMANCE
-----------------
{summary.to_string(index=False)}

BENCHMARK METHOD
----------------
Five executions of each query type.

Execution time was extracted from
PostgreSQL EXPLAIN ANALYZE output.

The benchmark measures database-side
execution time for the tested queries.

It does not include Docker command
startup overhead or establish a
single-node performance comparison.

GENERATED CHARTS
----------------
1. query_performance_comparison.png
2. shard_distribution.png
3. query_execution_variability.png
"""

(
    OUTPUT_DIR / "architecture_evaluation_summary.txt"
).write_text(
    summary_text,
    encoding="utf-8",
)

print("\n" + "=" * 60)
print("SUCCESS: PART J CHARTS GENERATED!")
print("=" * 60)

print("\nCharts saved in:")
print(CHART_DIR)

print("\nGenerated files:")
for file in sorted(CHART_DIR.glob("*.png")):
    print("-", file.name)

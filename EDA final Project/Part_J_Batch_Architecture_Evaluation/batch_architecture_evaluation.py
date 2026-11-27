
from pathlib import Path
import csv
import json
import os
import subprocess
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
OUTPUT = BASE / "outputs"
CHARTS = BASE / "charts"
SQL_DIR = BASE / "sql"

for folder in [OUTPUT, CHARTS, SQL_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

PSQL = Path(
    r"C:\Program Files\PostgreSQL\18\bin\psql.exe"
)

if not PSQL.exists():
    raise FileNotFoundError(
        f"PostgreSQL client not found: {PSQL}"
    )

DB = "medicare_hospital_dw"
HOST = "localhost"
PORT = "5432"
USER = "postgres"

RUNS = 5

QUERIES = {
    "COUNT": """
        SELECT COUNT(*)
        FROM dw.fact_medicare
    """,

    "AGGREGATION": """
        SELECT
            y.reporting_year,
            SUM(f.total_discharges) AS total_discharges
        FROM dw.fact_medicare f
        JOIN dw.dim_year y
            ON f.year_key = y.year_key
        GROUP BY y.reporting_year
        ORDER BY y.reporting_year
    """,

    "JOIN": """
        SELECT
            y.reporting_year,
            COUNT(*) AS total_records,
            COUNT(DISTINCT p.provider_key) AS providers
        FROM dw.fact_medicare f
        JOIN dw.dim_year y
            ON f.year_key = y.year_key
        JOIN dw.dim_provider p
            ON f.provider_key = p.provider_key
        GROUP BY y.reporting_year
        ORDER BY y.reporting_year
    """,
}

def execute_sql(sql):
    env = os.environ.copy()
    env["PGHOST"] = HOST
    env["PGPORT"] = PORT
    env["PGUSER"] = USER
    env["PGDATABASE"] = DB

    # Password is obtained from the existing PostgreSQL
    # environment or pgpass configuration.
    # Never store passwords in this script.
    cmd = [
        str(PSQL),
        "-X",
        "-w",
        "-A",
        "-t",
        "-v",
        "ON_ERROR_STOP=1",
        "-c",
        sql,
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "PostgreSQL query failed:\n"
            + result.stderr.strip()
            + "\nConfigure PGPASSWORD or pgpass "
              "before running the script."
        )

    return result.stdout.strip()


def benchmark_query(name, sql):
    rows = []

    print(f"\nBenchmarking {name}...")

    # One warm-up execution, excluded from results.
    explain = (
        "EXPLAIN (ANALYZE, FORMAT JSON) "
        + sql.strip().rstrip(";")
    )

    execute_sql(explain)

    for run in range(1, RUNS + 1):
        raw = execute_sql(explain)

        plan = json.loads(raw)[0]

        execution_ms = float(
            plan["Execution Time"]
        )

        planning_ms = float(
            plan["Planning Time"]
        )

        rows.append({
            "Query_Type": name,
            "Run": run,
            "Planning_Time_ms": planning_ms,
            "Execution_Time_ms": execution_ms,
        })

        print(
            f"Run {run}: "
            f"{execution_ms:.3f} ms"
        )

    return rows


def save_csv(filename, rows):
    if not rows:
        return

    with open(
        OUTPUT / filename,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)


print("=" * 65)
print("PART J - BATCH ARCHITECTURE EVALUATION")
print("=" * 65)

print("\nDatabase:", DB)
print("Server:", HOST, PORT)

# Verify the database identity and fact table.
identity = execute_sql("""
    SELECT
        current_database(),
        inet_server_port(),
        COUNT(*)
    FROM dw.fact_medicare
    GROUP BY 1, 2
""")

print("\nDatabase verification:")
print(identity)

if not identity.startswith(
    "medicare_hospital_dw|5432|100000"
):
    raise RuntimeError(
        "Unexpected database, port, or fact row count."
    )

# Save benchmark SQL for reproducibility.
sql_document = "\n\n".join(
    f"-- {name}\n{query.strip()};"
    for name, query in QUERIES.items()
)

(SQL_DIR / "batch_benchmark_queries.sql").write_text(
    sql_document,
    encoding="utf-8",
)

# Benchmark all query types.
all_rows = []

for name, sql in QUERIES.items():
    all_rows.extend(
        benchmark_query(name, sql)
    )

save_csv(
    "batch_query_types_benchmark.csv",
    all_rows,
)

# Save aggregation benchmark separately.
aggregation_rows = [
    row for row in all_rows
    if row["Query_Type"] == "AGGREGATION"
]

save_csv(
    "batch_query_benchmark.csv",
    aggregation_rows,
)

# Calculate summary statistics.
summary_rows = []

for name in QUERIES:
    values = [
        row["Execution_Time_ms"]
        for row in all_rows
        if row["Query_Type"] == name
    ]

    summary_rows.append({
        "Query_Type": name,
        "Runs": len(values),
        "Average_ms": round(
            statistics.mean(values), 4
        ),
        "Minimum_ms": round(min(values), 4),
        "Maximum_ms": round(max(values), 4),
        "StdDev_ms": round(
            statistics.stdev(values), 4
        ),
    })

save_csv(
    "query_performance_summary.csv",
    summary_rows,
)

# Get actual PostgreSQL storage usage.
storage_sql = """
SELECT
    schemaname || '.' || tablename AS table_name,
    pg_total_relation_size(
        format('%I.%I', schemaname, tablename)
    ) AS total_bytes
FROM pg_tables
WHERE schemaname = 'dw'
ORDER BY total_bytes DESC
"""

storage_rows = []

for line in execute_sql(storage_sql).splitlines():
    name, size = line.split("|")

    storage_rows.append({
        "Table": name,
        "Storage_Bytes": int(size),
        "Storage_MB": round(
            int(size) / (1024 * 1024), 4
        ),
    })

save_csv(
    "batch_table_storage.csv",
    storage_rows,
)

database_bytes = int(execute_sql("""
    SELECT pg_database_size(current_database())
"""))

# -------------------------------------------------
# CHART 1 - QUERY EXECUTION VARIABILITY
# -------------------------------------------------

fig, ax = plt.subplots(figsize=(11, 6))

for name in QUERIES:
    values = [
        row["Execution_Time_ms"]
        for row in all_rows
        if row["Query_Type"] == name
    ]

    ax.plot(
        range(1, RUNS + 1),
        values,
        marker="o",
        linewidth=2,
        label=name,
    )

ax.set_title(
    "Batch PostgreSQL - Query Execution Variability"
)
ax.set_xlabel("Benchmark Run")
ax.set_ylabel("Execution Time (ms)")
ax.set_xticks(range(1, RUNS + 1))
ax.grid(alpha=0.25)
ax.legend()

fig.tight_layout()
fig.savefig(
    CHARTS / "query_execution_variability.png",
    dpi=200,
)
plt.close(fig)

# -------------------------------------------------
# CHART 2 - QUERY PERFORMANCE COMPARISON
# -------------------------------------------------

fig, ax = plt.subplots(figsize=(10, 6))

names = [
    row["Query_Type"]
    for row in summary_rows
]

averages = [
    row["Average_ms"]
    for row in summary_rows
]

bars = ax.bar(names, averages)

for bar, value in zip(bars, averages):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        f"{value:.3f} ms",
        ha="center",
        va="bottom",
    )

ax.set_title(
    "Batch PostgreSQL - Query Performance Comparison"
)
ax.set_ylabel("Average Execution Time (ms)")
ax.set_ylim(
    0,
    max(averages) * 1.25 if max(averages) else 1,
)

fig.tight_layout()
fig.savefig(
    CHARTS / "query_performance_comparison.png",
    dpi=200,
)
plt.close(fig)

# -------------------------------------------------
# CHART 3 - STORAGE ANALYSIS
# -------------------------------------------------

fig, ax = plt.subplots(figsize=(11, 6))

table_names = [
    row["Table"]
    for row in storage_rows
][::-1]

table_sizes = [
    row["Storage_MB"]
    for row in storage_rows
][::-1]

ax.barh(table_names, table_sizes)
ax.set_title(
    "Batch PostgreSQL - Data Warehouse Table Storage"
)
ax.set_xlabel("Total Relation Size (MB)")

fig.tight_layout()
fig.savefig(
    CHARTS / "storage_analysis.png",
    dpi=200,
)
plt.close(fig)

# -------------------------------------------------
# SAVE SUMMARY REPORT
# -------------------------------------------------

lines = [
    "PART J - BATCH ARCHITECTURE EVALUATION",
    "=" * 55,
    "",
    f"Database: {DB}",
    f"Server: {HOST}:{PORT}",
    "Architecture: Single-node PostgreSQL Batch Warehouse",
    "Fact Records: 100000",
    f"Database Storage: {database_bytes / 1048576:.3f} MB",
    "",
    "QUERY BENCHMARK RESULTS",
    "-" * 55,
]

for row in summary_rows:
    lines.extend([
        f"\n{row['Query_Type']}",
        f"Average: {row['Average_ms']:.4f} ms",
        f"Minimum: {row['Minimum_ms']:.4f} ms",
        f"Maximum: {row['Maximum_ms']:.4f} ms",
        f"Std Dev: {row['StdDev_ms']:.4f} ms",
    ])

lines.extend([
    "",
    "METHODOLOGY",
    "-" * 55,
    "Five measured executions per query.",
    "One warm-up execution per query.",
    "Execution time from EXPLAIN ANALYZE JSON.",
    "Planning time excluded from execution metric.",
    "Benchmarks use one local PostgreSQL server.",
    "",
    "LIMITATIONS",
    "-" * 55,
    "Results depend on hardware, indexes, cache,",
    "database configuration, and system workload.",
    "Different SQL queries cannot establish",
    "architecture speedup without matched tests.",
])

(OUTPUT / "architecture_evaluation_summary.txt").write_text(
    "\n".join(lines),
    encoding="utf-8",
)

print("\n" + "=" * 65)
print("BATCH QUERY PERFORMANCE SUMMARY")
print("=" * 65)

for row in summary_rows:
    print(
        f"{row['Query_Type']:<14} "
        f"Average={row['Average_ms']:.4f} ms "
        f"Min={row['Minimum_ms']:.4f} ms "
        f"Max={row['Maximum_ms']:.4f} ms"
    )

print(
    "\nDatabase storage:",
    f"{database_bytes / 1048576:.3f} MB"
)

print("\nCharts generated:")
for file in sorted(CHARTS.glob("*.png")):
    print("-", file.name)

print("\nSUCCESS: PART J BATCH BENCHMARK COMPLETED")

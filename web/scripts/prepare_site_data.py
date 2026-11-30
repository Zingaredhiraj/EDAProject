#!/usr/bin/env python3
"""
prepare_site_data.py
Discovers, parses, normalizes, validates, and packages all outputs from
'EDA final Project' and 'EDA PROJECT' into typed JSON for the React web app.
Uses Python standard library only.
"""

import csv
import hashlib
import json
import os
import random
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
BATCH_DIST_ROOT = ROOT / "EDA final Project"
REALTIME_ROOT = ROOT / "EDA PROJECT"
WEB_DIR = ROOT / "web"
DATA_DIR = WEB_DIR / "src" / "data"
ASSETS_CHARTS_DIR = WEB_DIR / "public" / "assets" / "charts"
ASSETS_REPORTS_DIR = WEB_DIR / "public" / "assets" / "reports"
BUILD_REPORT_PATH = WEB_DIR / "scripts" / "build_report.md"

random.seed(42)


def rel_path(p: Path) -> str:
    return str(p.relative_to(ROOT)).replace("\\", "/")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def read_csv_rows(p: Path) -> List[Dict[str, str]]:
    with open(p, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def to_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def safe_filename(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", name)


def classify_module(rp: str) -> str:
    low = rp.lower()
    if "distributed" in low or "part_d_support" in low:
        return "distributed"
    if "eda project/" in low and (
        "part e" in low
        or "part f" in low
        or "part g" in low
        or "part h" in low
        or "part i" in low
        or "part_j" in low
        or "eda project reports" in low
    ):
        return "realtime"
    if "batch" in low or "dimensional_model" in low or "etl/" in low:
        return "batch"
    return "shared"


def build_manifest() -> List[Dict[str, Any]]:
    manifest = []
    for base in [BATCH_DIST_ROOT, REALTIME_ROOT]:
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            if "__pycache__" in p.parts or p.name.startswith("."):
                continue
            rp = rel_path(p)
            ext = p.suffix.lower().lstrip(".")
            manifest.append(
                {
                    "path": rp,
                    "name": p.name,
                    "ext": ext,
                    "sizeBytes": p.stat().st_size,
                    "sha256": sha256_file(p),
                    "module": classify_module(rp),
                }
            )
    return manifest


def sample_predictions(
    csv_path: Path,
    actual_col: str,
    simple_col: str,
    multi_col: str,
    n: int = 500,
) -> List[Dict[str, float]]:
    rows = read_csv_rows(csv_path)
    if len(rows) > n:
        step = len(rows) / n
        sampled = [rows[int(i * step)] for i in range(n)]
    else:
        sampled = rows
    out = []
    for r in sampled:
        act = to_float(r.get(actual_col))
        sp = to_float(r.get(simple_col))
        mp = to_float(r.get(multi_col))
        out.append(
            {
                "actual": round(act, 2),
                "simplePred": round(sp, 2),
                "multiplePred": round(mp, 2),
                "simpleResid": round(act - sp, 2),
                "multipleResid": round(act - mp, 2),
            }
        )
    return out


def copy_chart(src: Path, module: str, caption: str) -> Optional[Dict[str, str]]:
    # Skip corrupted files (e.g., text files with .png extension)
    try:
        with open(src, "rb") as f:
            header = f.read(8)
        # PNG magic bytes: \x89PNG\r\n\x1a\n
        is_png = header[:8] == b'\x89PNG\r\n\x1a\n'
        # JPEG magic: \xff\xd8
        is_jpg = header[:2] == b'\xff\xd8'
        if not (is_png or is_jpg):
            print(f"  SKIP non-image file: {src.name}")
            return None
    except Exception:
        return None

    dest_dir = ASSETS_CHARTS_DIR / module
    dest_dir.mkdir(parents=True, exist_ok=True)
    # Normalize double extensions like .png.png → .png
    fname = safe_filename(src.name)
    if fname.endswith(".png_png"):
        fname = fname[:-4]  # remove trailing _png
    dest = dest_dir / fname
    shutil.copy2(src, dest)
    return {
        "name": src.name,
        "url": f"assets/charts/{module}/{fname}",
        "caption": caption,
        "source": rel_path(src),
        "module": module,
    }


def copy_reports(manifest: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    ASSETS_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    reports = []
    seen_paths: set = set()   # deduplicate by source path or content hash
    seen_hashes: set = set()
    seen_fnames: set = set()
    for item in manifest:
        if item["ext"] in ("pdf", "docx", "pbix"):
            if item["path"] in seen_paths or item["sha256"] in seen_hashes:
                continue          # skip exact same file or identical content from both folder roots
            seen_paths.add(item["path"])
            seen_hashes.add(item["sha256"])
            src = ROOT / item["path"]
            fname = safe_filename(f"{item['module']}_{src.name}")
            if fname in seen_fnames:
                fname = safe_filename(f"{item['sha256'][:6]}_{src.name}")
            seen_fnames.add(fname)
            dest = ASSETS_REPORTS_DIR / fname
            shutil.copy2(src, dest)
            reports.append(
                {
                    "name": src.name,
                    "ext": item["ext"],
                    "module": item["module"],
                    "sizeBytes": item["sizeBytes"],
                    "url": f"assets/reports/{fname}",
                    "source": item["path"],
                }
            )
    return reports


def parse_findings(md_path: Path) -> List[Dict[str, Any]]:
    text = md_path.read_text(encoding="utf-8")
    blocks = re.split(r"\n### (Finding \d+ — .+)\n", text)
    findings = []
    for i in range(1, len(blocks), 2):
        title = blocks[i].strip()
        body = blocks[i + 1]
        bq = re.search(r"\*\*Business Question:\*\*\s*(.+)", body)
        interp = re.search(r"\*\*Interpretation:\*\*\s*(.+)", body)
        rec = re.search(r"\*\*Recommendation:\*\*\s*(.+)", body)

        # Parse markdown table
        table_lines = [
            ln.strip()
            for ln in body.splitlines()
            if ln.strip().startswith("|") and ln.strip().endswith("|")
        ]
        headers: List[str] = []
        rows: List[List[str]] = []
        if len(table_lines) >= 3:
            headers = [c.strip() for c in table_lines[0].strip("|").split("|")]
            for ln in table_lines[2:]:
                cells = [
                    re.sub(r"\*\*", "", c.strip())
                    for c in ln.strip("|").split("|")
                ]
                rows.append(cells)

        findings.append(
            {
                "id": f"finding-{(i + 1) // 2}",
                "title": title,
                "businessQuestion": bq.group(1).strip() if bq else "",
                "interpretation": interp.group(1).strip() if interp else "",
                "recommendation": rec.group(1).strip() if rec else "",
                "table": {"headers": headers, "rows": rows},
                "source": rel_path(md_path),
            }
        )
    return findings


def parse_classification_report_from_txt(txt: str) -> List[Dict[str, Any]]:
    classes = []
    for label in ["Low", "Medium", "High"]:
        m = re.search(
            rf"^\s*{label}\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+(\d+)",
            txt,
            re.MULTILINE,
        )
        if m:
            classes.append(
                {
                    "band": label,
                    "precision": float(m.group(1)),
                    "recall": float(m.group(2)),
                    "f1": float(m.group(3)),
                    "support": int(m.group(4)),
                }
            )
    return classes


def build_batch_module() -> Dict[str, Any]:
    reg_dir = BATCH_DIST_ROOT / "Part_G_Batch_Regression" / "results"
    reg_metrics_rows = read_csv_rows(reg_dir / "regression_metrics.csv")
    reg_models = [
        {
            "name": r["Model"],
            "mae": round(to_float(r["MAE"]), 2),
            "mse": round(to_float(r["MSE"]), 2),
            "rmse": round(to_float(r["RMSE"]), 2),
            "r2": round(to_float(r["R2"]), 6),
            "notes": (
                "Excluded DRG codes (region, year, volume bands only)"
                if "Multiple" in r["Model"]
                else "Single predictor: total_discharges"
            ),
            "source": rel_path(reg_dir / "regression_metrics.csv"),
        }
        for r in reg_metrics_rows
    ]
    coeffs = [
        {
            "feature": r["Feature"],
            "coefficient": round(to_float(r["Coefficient"]), 4),
            "source": rel_path(reg_dir / "regression_coefficients.csv"),
        }
        for r in read_csv_rows(reg_dir / "regression_coefficients.csv")
    ]
    vif = [
        {
            "feature": r["Feature"],
            "vif": round(to_float(r["VIF"]), 6),
            "source": rel_path(reg_dir / "numeric_vif.csv"),
        }
        for r in read_csv_rows(reg_dir / "numeric_vif.csv")
    ]
    resid_row = read_csv_rows(reg_dir / "residual_diagnostics.csv")[0]
    resid_stats = {
        "mean": round(to_float(resid_row["Residual_Mean"]), 2),
        "std": round(to_float(resid_row["Residual_Std"]), 2),
        "skewness": round(to_float(resid_row["Residual_Skewness"]), 4),
        "min": round(to_float(resid_row["Residual_Min"]), 2),
        "max": round(to_float(resid_row["Residual_Max"]), 2),
        "outliersAbove3SD": int(float(resid_row["Outliers_Above_3SD"])),
        "source": rel_path(reg_dir / "residual_diagnostics.csv"),
    }
    reg_scatter = sample_predictions(
        reg_dir / "regression_predictions.csv",
        "Actual_Payment",
        "Simple_Predicted",
        "Multiple_Predicted",
    )

    # Association Rules (Both Apriori & FP-Growth!)
    assoc_dir = BATCH_DIST_ROOT / "Part_H_Batch_Association_Rules" / "results"
    apriori_all = read_csv_rows(assoc_dir / "apriori_association_rules.csv")
    fpgrowth_all = read_csv_rows(assoc_dir / "fpgrowth_association_rules.csv")
    apriori_itemsets = read_csv_rows(assoc_dir / "apriori_frequent_itemsets.csv")
    fpgrowth_itemsets = read_csv_rows(assoc_dir / "fpgrowth_frequent_itemsets.csv")

    def norm_rules(rows: List[Dict[str, str]], src_name: str, limit: int = 120):
        sorted_rows = sorted(
            rows, key=lambda x: to_float(x.get("lift")), reverse=True
        )[:limit]
        return [
            {
                "antecedents": r.get("antecedents", ""),
                "consequents": r.get("consequents", ""),
                "support": round(to_float(r.get("support")), 5),
                "confidence": round(to_float(r.get("confidence")), 4),
                "lift": round(to_float(r.get("lift")), 4),
                "leverage": round(to_float(r.get("leverage")), 5),
                "source": rel_path(assoc_dir / src_name),
            }
            for r in sorted_rows
        ]

    # Decision Tree
    dt_dir = BATCH_DIST_ROOT / "Part_I_Batch_Decision_Tree" / "results"
    dt_txt = (dt_dir / "decision_tree_summary.txt").read_text(encoding="utf-8")
    dt_metrics = read_csv_rows(dt_dir / "decision_tree_metrics.csv")[0]
    dt_feat_imp = [
        {
            "feature": r["Feature"],
            "importance": round(to_float(r["Importance"]), 5),
        }
        for r in read_csv_rows(dt_dir / "feature_importance.csv")[:15]
    ]

    # Benchmark
    bench_dir = BATCH_DIST_ROOT / "Part_J_Batch_Architecture_Evaluation" / "outputs"
    bench_rows = read_csv_rows(bench_dir / "query_performance_summary.csv")
    queries = [
        {
            "name": r["Query_Type"],
            "runs": int(r["Runs"]),
            "avg": round(to_float(r["Average_ms"]), 4),
            "min": round(to_float(r["Minimum_ms"]), 4),
            "max": round(to_float(r["Maximum_ms"]), 4),
            "std": round(to_float(r["StdDev_ms"]), 4),
            "source": rel_path(bench_dir / "query_performance_summary.csv"),
        }
        for r in bench_rows
    ]

    # Charts
    def add_chart(src: Path, caption: str) -> None:
        res = copy_chart(src, "batch", caption)
        if res:
            charts.append(res)

    charts = []
    olap_dir = BATCH_DIST_ROOT / "Part_F_OLAP_Dashboard"
    for p in sorted(olap_dir.glob("*.png")):
        if "distributed" in p.name.lower():
            continue
        add_chart(p, f"OLAP Dashboard: {p.stem.replace('_', ' ')}")
    for p in sorted((olap_dir / "Part_F_OLAP_SQL_Evidence").glob("*.png")):
        add_chart(p, f"OLAP SQL Evidence: {p.stem.replace('_', ' ')}")
    for p in sorted((olap_dir / "OlapCube_Charts").glob("*.png")):
        if "distributed" in p.name.lower():
            continue
        add_chart(p, f"OLAP Cube: {p.stem.replace('_', ' ')}")
    for p in sorted(reg_dir.glob("*.png")):
        add_chart(p, f"Batch Regression: {p.stem.replace('_', ' ')}")
    for p in sorted(assoc_dir.glob("*.png")):
        add_chart(p, f"Batch Association Rules: {p.stem.replace('_', ' ')}")
    for p in sorted(dt_dir.glob("*.png")):
        add_chart(p, f"Batch Decision Tree: {p.stem.replace('_', ' ')}")
    for p in sorted((BATCH_DIST_ROOT / "Part_J_Batch_Architecture_Evaluation" / "charts").glob("*.png")):
        add_chart(p, f"Batch Benchmark: {p.stem.replace('_', ' ')}")

    return {
        "id": "batch",
        "name": "Batch Data Warehouse",
        "tagline": "Single-node PostgreSQL Star Schema & Offline ML Pipeline",
        "color": "#06b6d4",
        "stack": ["PostgreSQL 16", "SQL Star Schema", "Python scikit-learn", "mlxtend (Apriori & FP-Growth)", "Power BI"],
        "datasetSlice": {
            "totalRows": 100000,
            "trainRows": 80000,
            "testRows": 20000,
            "years": "2022–2024",
            "splitMethod": "80/20 Random / Stratified Split",
            "database": "medicare_hospital_dw (78.279 MB)",
        },
        "kpis": [
            {"label": "Fact Records", "value": "100,000", "unit": "rows", "source": rel_path(bench_dir / "architecture_evaluation_summary.txt")},
            {"label": "MLR R² (No DRG)", "value": "0.0344", "unit": "R²", "source": rel_path(reg_dir / "regression_metrics.csv")},
            {"label": "Tuned DT Accuracy", "value": "78.55%", "unit": "Test Acc", "source": rel_path(dt_dir / "decision_tree_metrics.csv")},
            {"label": "Macro ROC-AUC", "value": "0.9133", "unit": "AUC", "source": rel_path(dt_dir / "decision_tree_summary.txt")},
            {"label": "Avg JOIN Latency", "value": "99.80", "unit": "ms", "source": rel_path(bench_dir / "query_performance_summary.csv")},
        ],
        "regression": {
            "models": reg_models,
            "coefficients": coeffs,
            "vif": vif,
            "residualStats": resid_stats,
            "scatterSample": reg_scatter,
            "notes": "Batch MLR intentionally excluded DRG_Cd to isolate macro-structural predictors (region, year, volume bands), resulting in R² = 0.0344.",
        },
        "rules": {
            "algorithms": ["Apriori", "FP-Growth"],
            "params": {"minSupport": 0.005, "minConfidence": 0.5, "minLift": 1.0},
            "apriori": {
                "itemsetsCount": len(apriori_itemsets),
                "rulesCount": len(apriori_all),
                "rules": norm_rules(apriori_all, "apriori_association_rules.csv"),
            },
            "fpgrowth": {
                "itemsetsCount": len(fpgrowth_itemsets),
                "rulesCount": len(fpgrowth_all),
                "rules": norm_rules(fpgrowth_all, "fpgrowth_association_rules.csv"),
            },
        },
        "classification": {
            "target": "PaymentBand (Low / Medium / High)",
            "evolution": [
                {"stage": "Baseline DT", "accuracy": 0.5701, "f1": 0.4774},
                {"stage": "Tuned Batch DT (Entropy)", "accuracy": round(to_float(dt_metrics["Testing_Accuracy"]), 4), "f1": round(to_float(dt_metrics["Weighted_F1"]), 4)},
            ],
            "metrics": {
                "trainAccuracy": round(to_float(dt_metrics["Training_Accuracy"]), 4),
                "testAccuracy": round(to_float(dt_metrics["Testing_Accuracy"]), 4),
                "balancedAccuracy": round(to_float(dt_metrics["Balanced_Accuracy"]), 4),
                "weightedPrecision": round(to_float(dt_metrics["Weighted_Precision"]), 4),
                "weightedRecall": round(to_float(dt_metrics["Weighted_Recall"]), 4),
                "weightedF1": round(to_float(dt_metrics["Weighted_F1"]), 4),
                "macroF1": round(to_float(dt_metrics["Macro_F1"]), 4),
                "macroRocAuc": 0.9133,
                "weightedRocAuc": 0.9015,
            },
            "rocByClass": [
                {"band": "High", "auc": 0.9332},
                {"band": "Low", "auc": 0.9403},
                {"band": "Medium", "auc": 0.8663},
            ],
            "perClass": parse_classification_report_from_txt(dt_txt),
            "featureImportance": dt_feat_imp,
            "source": rel_path(dt_dir / "decision_tree_summary.txt"),
        },
        "benchmark": {
            "available": True,
            "hardware": "Single-node local PostgreSQL server (localhost:5432)",
            "method": "5 measured executions per query after 1 warm-up via EXPLAIN ANALYZE JSON (planning time excluded).",
            "storageMB": 78.279,
            "queries": queries,
            "shards": None,
            "caveats": [
                "Results depend on local hardware, indexes, cache, and workload.",
                "Cannot establish cross-architecture speedup without matched SQL queries and identical hardware.",
            ],
            "source": rel_path(bench_dir / "architecture_evaluation_summary.txt"),
        },
        "charts": charts,
    }


def build_distributed_module() -> Dict[str, Any]:
    reg_dir = BATCH_DIST_ROOT / "Part_G_Distributed_Regression" / "outputs"
    reg_comp_rows = read_csv_rows(reg_dir / "regression_model_comparison.csv")
    reg_models = [
        {
            "name": r.get("Model", ""),
            "mae": round(to_float(r.get("MAE")), 2),
            "mse": round(to_float(r.get("MSE")), 2),
            "rmse": round(to_float(r.get("RMSE")), 2),
            "r2": round(to_float(r.get("R2")), 6),
            "notes": (
                "Includes DRG codes + provider/region features (80/20 random split)"
                if "Multiple" in r.get("Model", "")
                else "Single predictor: total_discharges"
            ),
            "source": rel_path(reg_dir / "regression_model_comparison.csv"),
        }
        for r in reg_comp_rows
    ]
    coeffs = [
        {
            "feature": r.get("Feature", r.get("feature", "")),
            "coefficient": round(to_float(r.get("Coefficient", r.get("coefficient"))), 4),
            "source": rel_path(reg_dir / "multiple_regression_coefficients.csv"),
        }
        for r in read_csv_rows(reg_dir / "multiple_regression_coefficients.csv")[:25]
    ]
    reg_scatter = sample_predictions(
        reg_dir / "regression_predictions.csv",
        "actual_payment",
        "simple_prediction",
        "multiple_prediction",
    )

    # Association Rules
    assoc_dir = BATCH_DIST_ROOT / "Part_H_Distributed_Association_Rules" / "outputs"
    rules_all = read_csv_rows(assoc_dir / "association_rules.csv")
    freq_itemsets = read_csv_rows(assoc_dir / "frequent_itemsets.csv")
    norm_dist_rules = [
        {
            "antecedents": r.get("antecedents", ""),
            "consequents": r.get("consequents", ""),
            "support": round(to_float(r.get("support")), 5),
            "confidence": round(to_float(r.get("confidence")), 4),
            "lift": round(to_float(r.get("lift")), 4),
            "leverage": round(to_float(r.get("leverage")), 5),
            "source": rel_path(assoc_dir / "association_rules.csv"),
        }
        for r in sorted(rules_all, key=lambda x: to_float(x.get("lift")), reverse=True)[:120]
    ]

    # Decision Tree
    dt_dir = BATCH_DIST_ROOT / "Part_I_Distributed_Decision_Tree" / "final_tuned_outputs"
    dt_txt = (dt_dir / "decision_tree_summary.txt").read_text(encoding="utf-8")
    dt_metrics = read_csv_rows(dt_dir / "decision_tree_metrics.csv")[0]
    dt_comp = read_csv_rows(dt_dir / "model_comparison.csv")
    dt_roc = read_csv_rows(dt_dir / "roc_auc_scores.csv")
    dt_feat_imp = [
        {
            "feature": r["feature"],
            "importance": round(to_float(r["importance"]), 5),
        }
        for r in read_csv_rows(dt_dir / "feature_importance.csv")[:15]
    ]

    # Benchmark
    bench_dir = BATCH_DIST_ROOT / "Part_J_Distributed_Architecture_Evaluation" / "outputs"
    bench_rows = read_csv_rows(bench_dir / "query_performance_summary.csv")
    queries = [
        {
            "name": r["Query_Type"],
            "runs": int(r["Runs"]),
            "avg": round(to_float(r["Average_ms"]), 4),
            "min": round(to_float(r["Minimum_ms"]), 4),
            "max": round(to_float(r["Maximum_ms"]), 4),
            "std": round(to_float(r["Std_Dev_ms"]), 4),
            "source": rel_path(bench_dir / "query_performance_summary.csv"),
        }
        for r in bench_rows
    ]
    shard_rows = read_csv_rows(bench_dir / "shard_distribution.csv")

    def add_chart(src: Path, caption: str) -> None:
        res = copy_chart(src, "distributed", caption)
        if res:
            charts.append(res)

    charts = []
    olap_charts_dir = BATCH_DIST_ROOT / "Part_F_OLAP_Dashboard" / "OlapCube_Charts"
    for p in sorted(olap_charts_dir.glob("*.png")):
        if "distributed" in p.name.lower():
            add_chart(p, f"Distributed OLAP Cube: {p.stem.replace('_', ' ')}")
    dist_pb = BATCH_DIST_ROOT / "Part_F_OLAP_Dashboard" / "Distributed_Medicare_PowerBI_Dashboard.png"
    if dist_pb.exists():
        add_chart(dist_pb, "Distributed Power BI Dashboard")
    for p in sorted(reg_dir.glob("*.png")):
        add_chart(p, f"Distributed Regression: {p.stem.replace('_', ' ')}")
    for p in sorted(assoc_dir.glob("*.png")):
        add_chart(p, f"Distributed Association Rules: {p.stem.replace('_', ' ')}")
    for p in sorted(dt_dir.glob("*.png")):
        add_chart(p, f"Distributed Decision Tree: {p.stem.replace('_', ' ')}")
    for p in sorted((BATCH_DIST_ROOT / "Part_J_Distributed_Architecture_Evaluation" / "charts").glob("*.png")):
        add_chart(p, f"Distributed Benchmark: {p.stem.replace('_', ' ')}")

    return {
        "id": "distributed",
        "name": "Distributed Data Warehouse",
        "tagline": "Citus PostgreSQL (1 Coordinator + 2 Workers, 32 Shards) & Apache Spark",
        "color": "#10b981",
        "stack": ["Citus PostgreSQL", "Apache Spark", "Docker Compose (3 Nodes)", "32 Hash Shards", "Power BI"],
        "datasetSlice": {
            "totalRows": 100000,
            "trainRows": 80000,
            "testRows": 20000,
            "years": "2022–2024",
            "splitMethod": "80/20 Random / Stratified Split",
            "database": "medicare_distributed_dw (32 shards)",
        },
        "kpis": [
            {"label": "Citus Shards", "value": "32", "unit": "16 / worker", "source": rel_path(bench_dir / "shard_distribution.csv")},
            {"label": "MLR R² (with DRG)", "value": "0.8485", "unit": "R²", "source": rel_path(reg_dir / "regression_summary.txt")},
            {"label": "Tuned DT Accuracy", "value": "79.52%", "unit": "Test Acc", "source": rel_path(dt_dir / "decision_tree_metrics.csv")},
            {"label": "Macro ROC-AUC", "value": "0.9186", "unit": "AUC", "source": rel_path(dt_dir / "roc_auc_scores.csv")},
            {"label": "Avg JOIN Latency", "value": "4.39", "unit": "ms", "source": rel_path(bench_dir / "query_performance_summary.csv")},
        ],
        "regression": {
            "models": reg_models,
            "coefficients": coeffs,
            "vif": [],
            "residualStats": None,
            "scatterSample": reg_scatter,
            "notes": "Adding DRG codes boosted Multiple Linear Regression R² from 0.0344 (Batch no-DRG) to 0.8485 (RMSE $8,363.53). Random row splitting may place the same provider in train and test.",
        },
        "rules": {
            "algorithms": ["Apriori"],
            "params": {"minSupport": 0.03, "minConfidence": 0.5, "minLift": 1.0},
            "apriori": {
                "itemsetsCount": len(freq_itemsets),
                "rulesCount": len(rules_all),
                "rules": norm_dist_rules,
            },
        },
        "classification": {
            "target": "payment_band (Low / Medium / High)",
            "evolution": [
                {
                    "stage": r["Model"],
                    "accuracy": round(to_float(r["Testing Accuracy"]), 4),
                    "f1": round(to_float(r["Weighted F1"]), 4),
                }
                for r in dt_comp
            ],
            "metrics": {
                "trainAccuracy": round(to_float(dt_metrics["Training Accuracy"]), 4),
                "testAccuracy": round(to_float(dt_metrics["Testing Accuracy"]), 4),
                "balancedAccuracy": round(to_float(dt_metrics["Balanced Accuracy"]), 4),
                "weightedPrecision": round(to_float(dt_metrics["Precision Weighted"]), 4),
                "weightedRecall": round(to_float(dt_metrics["Recall Weighted"]), 4),
                "weightedF1": round(to_float(dt_metrics["F1 Weighted"]), 4),
                "macroF1": round(to_float(dt_metrics["F1 Macro"]), 4),
                "macroRocAuc": 0.9186,
                "weightedRocAuc": 0.9075,
            },
            "rocByClass": [
                {"band": r["Payment Band"], "auc": round(to_float(r["ROC AUC"]), 4)}
                for r in dt_roc
                if r["Payment Band"] in ("High", "Low", "Medium")
            ],
            "perClass": parse_classification_report_from_txt(dt_txt),
            "featureImportance": dt_feat_imp,
            "source": rel_path(dt_dir / "decision_tree_summary.txt"),
        },
        "benchmark": {
            "available": True,
            "hardware": "Citus Cluster: 1 Coordinator + 2 Active Worker Nodes (Docker)",
            "method": "5 executions per query type extracted from PostgreSQL EXPLAIN ANALYZE.",
            "storageMB": None,
            "queries": queries,
            "shards": [
                {
                    "worker": r["Worker"],
                    "factShards": int(r["Medicare Fact"]),
                    "summaryShards": int(r["Spark Summary"]),
                }
                for r in shard_rows
            ],
            "caveats": [
                "Measures database-side execution time; excludes Docker command startup overhead.",
                "Does not establish a direct single-node comparison without identical queries and hardware.",
            ],
            "source": rel_path(bench_dir / "architecture_evaluation_summary.txt"),
        },
        "charts": charts,
    }


def build_realtime_module() -> Dict[str, Any]:
    reg_dir = REALTIME_ROOT / "Part G - Regression Analysis"
    reg_res = reg_dir / "PartG_Results"
    reg_imp = reg_dir / "PartG_Improved_Results"

    reg_rows = read_csv_rows(reg_res / "Regression_Metrics.csv")
    imp_rows = read_csv_rows(reg_imp / "Regression_Metrics.csv")

    reg_models = [
        {
            "name": r["Model"],
            "mae": round(to_float(r["MAE"]), 2),
            "mse": round(to_float(r["MSE"]), 2),
            "rmse": round(to_float(r["RMSE"]), 2),
            "r2": round(to_float(r["R2"]), 6),
            "notes": "Temporal split: 2022–2023 train (66,667) → 2024 test (33,333)",
            "source": rel_path(reg_res / "Regression_Metrics.csv"),
        }
        for r in reg_rows
    ]
    for r in imp_rows:
        if "Multiple" in r["Model"]:
            reg_models.append(
                {
                    "name": "Improved Multiple Regression (Experiment)",
                    "mae": round(to_float(r["MAE"]), 2),
                    "mse": round(to_float(r["MSE"]), 2),
                    "rmse": round(to_float(r["RMSE"]), 2),
                    "r2": round(to_float(r["R2"]), 6),
                    "notes": "Overfit/unstable on 2024 temporal holdout (R² = -0.0287)",
                    "source": rel_path(reg_imp / "Regression_Metrics.csv"),
                }
            )

    coeffs = [
        {
            "feature": r.get("Feature", r.get("Variable", "")),
            "coefficient": round(to_float(r.get("Coefficient", r.get("Coeff", 0))), 4),
            "source": rel_path(reg_res / "Multiple_Regression_Coefficients.csv"),
        }
        for r in read_csv_rows(reg_res / "Multiple_Regression_Coefficients.csv")[:25]
    ]
    reg_scatter = sample_predictions(
        reg_res / "Regression_Predictions.csv",
        "Actual_Payment",
        "Simple_Predicted",
        "Multiple_Predicted",
    )

    # Association Rules
    assoc_dir = REALTIME_ROOT / "Part H - Association Rule Mining" / "Part_H_Association_Rule_Mining" / "PartH_Results"
    rules_all = read_csv_rows(assoc_dir / "Association_Rules.csv")
    freq_itemsets = read_csv_rows(assoc_dir / "Frequent_Itemsets.csv")
    norm_rt_rules = [
        {
            "antecedents": r.get("antecedents", ""),
            "consequents": r.get("consequents", ""),
            "support": round(to_float(r.get("support")), 5),
            "confidence": round(to_float(r.get("confidence")), 4),
            "lift": round(to_float(r.get("lift")), 4),
            "leverage": round(to_float(r.get("leverage")), 5),
            "source": rel_path(assoc_dir / "Association_Rules.csv"),
        }
        for r in sorted(rules_all, key=lambda x: to_float(x.get("lift")), reverse=True)[:120]
    ]

    # Decision Tree
    dt_dir = REALTIME_ROOT / "Part I - Decision Tree" / "Part_I_Decision_Tree"
    dt_json = json.loads((dt_dir / "Decision_Tree_Metrics.json").read_text(encoding="utf-8"))
    dt_feat_imp = [
        {
            "feature": r["Feature"],
            "importance": round(to_float(r["Importance"]), 5),
        }
        for r in read_csv_rows(dt_dir / "Decision_Tree_Feature_Importance.csv")[:15]
    ]

    def add_chart(src: Path, caption: str) -> None:
        res = copy_chart(src, "realtime", caption)
        if res:
            charts.append(res)

    charts = []
    part_f_dir = REALTIME_ROOT / "Part F - OLAP and Dashboard"
    for p in sorted(list(part_f_dir.glob("*.png")) + list(part_f_dir.glob("*.jpg"))):
        add_chart(p, f"Real-Time OLAP Power BI Dashboard: {p.stem.replace('_', ' ')}")
    snaps_dir = REALTIME_ROOT / "Part E -  Real-Time Data Warehouse" / "Real Time Data Warehouse Snaps"
    for p in sorted(snaps_dir.glob("*.png")):
        add_chart(p, f"Real-Time Streaming Snap: {p.stem}")
    for p in sorted(reg_res.glob("*.png")):
        add_chart(p, f"Temporal Regression: {p.stem.replace('_', ' ')}")
    for p in sorted(assoc_dir.glob("*.png")):
        add_chart(p, f"Real-Time Association Rules: {p.stem.replace('_', ' ')}")
    for p in sorted((dt_dir / "visualizations").glob("*.png")):
        add_chart(p, f"Temporal Decision Tree: {p.stem.replace('_', ' ')}")
    live_ev = REALTIME_ROOT / "Part_J_Architecture_Evaluation" / "reports" / "live_streaming" / "evidence"
    if live_ev.exists():
        for p in sorted(live_ev.glob("*.png")):
            add_chart(p, f"Live Streaming Evidence: {p.stem}")
    eda_charts = REALTIME_ROOT / "Part_J_Architecture_Evaluation" / "reports" / "eda" / "charts"
    if eda_charts.exists():
        for p in sorted(eda_charts.glob("*.png")):
            add_chart(p, f"EDA Distribution: {p.stem.replace('_', ' ')}")

    return {
        "id": "realtime",
        "name": "Real-Time Data Warehouse",
        "tagline": "Kafka → Spark Structured Streaming → ClickHouse + Temporal 2024 Validation",
        "color": "#f59e0b",
        "stack": ["Apache Kafka", "Spark Structured Streaming", "ClickHouse (realtime_dw)", "Python Temporal ML", "Power BI"],
        "datasetSlice": {
            "totalRows": 100000,
            "trainRows": 66667,
            "testRows": 33333,
            "years": "Train: 2022–2023 | Test: 2024",
            "splitMethod": "Temporal Out-of-Time Holdout Split",
            "database": "realtime_dw.medicare_events (ClickHouse)",
        },
        "kpis": [
            {"label": "Total Discharges", "value": "3,432,535", "unit": "2022–2024", "source": rel_path(REALTIME_ROOT / "Part F - OLAP and Dashboard" / "PartF_10_Analytical_Findings.txt")},
            {"label": "Temporal MLR R²", "value": "0.8486", "unit": "2024 Test", "source": rel_path(reg_dir / "PartG_Regression_Validation.txt")},
            {"label": "Seen DRG MAE", "value": "$3,704", "unit": "33,168 rows", "source": rel_path(reg_dir / "PartG_Regression_Validation.txt")},
            {"label": "Unseen DRG MAE", "value": "$19,462", "unit": "31 new DRGs", "source": rel_path(reg_dir / "PartG_Regression_Validation.txt")},
            {"label": "Temporal DT Acc", "value": "64.15%", "unit": "2024 Test", "source": rel_path(dt_dir / "Decision_Tree_Metrics.json")},
        ],
        "regression": {
            "models": reg_models,
            "coefficients": coeffs,
            "vif": [],
            "residualStats": None,
            "scatterSample": reg_scatter,
            "seenVsUnseenDrg": {
                "trainDrgCount": 505,
                "testDrgCount": 464,
                "unseenDrgCount": 31,
                "seenRecords": 33168,
                "seenMae": 3704.24,
                "unseenRecords": 165,
                "unseenMae": 19462.45,
                "source": rel_path(reg_dir / "PartG_Regression_Validation.txt"),
            },
            "notes": "Evaluated on future year (2024) holdout. Overall R² = 0.8486, but MAE spikes 5.25x ($3,704 → $19,462) on 31 previously unseen DRG categories.",
        },
        "rules": {
            "algorithms": ["Apriori"],
            "params": {"minSupport": 0.02, "minConfidence": 0.5, "minLift": 1.0},
            "apriori": {
                "itemsetsCount": len(freq_itemsets),
                "rulesCount": len(rules_all),
                "rules": norm_rt_rules,
            },
        },
        "classification": {
            "target": "HighPaymentFlag / PaymentBand (2024 Temporal Test)",
            "evolution": [
                {
                    "stage": "Temporal 2024 Holdout DT",
                    "accuracy": round(to_float(dt_json["Accuracy"]), 4),
                    "f1": round(to_float(dt_json["F1_Score"]), 4),
                }
            ],
            "metrics": {
                "trainAccuracy": None,
                "testAccuracy": round(to_float(dt_json["Accuracy"]), 4),
                "balancedAccuracy": None,
                "weightedPrecision": round(to_float(dt_json["Precision"]), 4),
                "weightedRecall": round(to_float(dt_json["Recall"]), 4),
                "weightedF1": round(to_float(dt_json["F1_Score"]), 4),
                "macroF1": round(to_float(dt_json["F1_Score"]), 4),
                "macroRocAuc": round(to_float(dt_json["ROC_AUC"]), 4),
                "weightedRocAuc": round(to_float(dt_json["ROC_AUC"]), 4),
                "treeDepth": dt_json["Tree_Depth"],
                "leaves": dt_json["Number_of_Leaves"],
                "features": dt_json["Number_of_Features"],
            },
            "rocByClass": [],
            "perClass": [],
            "featureImportance": dt_feat_imp,
            "source": rel_path(dt_dir / "Decision_Tree_Metrics.json"),
        },
        "benchmark": {
            "available": False,
            "hardware": "Kafka Producer → Spark Structured Streaming → ClickHouse",
            "method": "Live streaming ingestion & ClickHouse OLAP verification (no SQL EXPLAIN benchmark in this module).",
            "storageMB": None,
            "queries": [],
            "shards": None,
            "caveats": [
                "Not part of this module: Real-Time DW focuses on streaming ingestion latency and ClickHouse OLAP rather than PostgreSQL EXPLAIN ANALYZE benchmarks."
            ],
            "source": rel_path(REALTIME_ROOT / "Part E -  Real-Time Data Warehouse" / "PART E - REAL-TIME DATA WAREHOUSE IMPLEMENTATION.pdf"),
        },
        "charts": charts,
    }


def validate_all(batch: Dict, dist: Dict, rt: Dict, findings: List) -> List[str]:
    checks = []
    assert abs(batch["regression"]["models"][1]["r2"] - 0.034435) < 0.001, "Batch MLR R2 mismatch"
    checks.append("PASS: Batch MLR R² == 0.034435")

    assert abs(dist["regression"]["models"][1]["r2"] - 0.848503) < 0.001, "Distributed MLR R2 mismatch"
    checks.append("PASS: Distributed MLR R² == 0.848503")

    assert abs(rt["regression"]["models"][1]["r2"] - 0.848584) < 0.001, "Real-Time MLR R2 mismatch"
    checks.append("PASS: Real-Time Temporal MLR R² == 0.848584")

    assert abs(batch["classification"]["metrics"]["testAccuracy"] - 0.7855) < 0.001, "Batch DT Acc mismatch"
    checks.append("PASS: Batch Tuned DT Accuracy == 78.55%")

    assert abs(dist["classification"]["metrics"]["testAccuracy"] - 0.7952) < 0.001, "Dist DT Acc mismatch"
    checks.append("PASS: Distributed Tuned DT Accuracy == 79.52%")

    assert abs(rt["classification"]["metrics"]["testAccuracy"] - 0.6415) < 0.001, "RT DT Acc mismatch"
    checks.append("PASS: Real-Time Temporal DT Accuracy == 64.15%")

    assert len(findings) == 10, f"Expected 10 findings, got {len(findings)}"
    checks.append("PASS: 10 Analytical Findings parsed")

    b_join = next(q["avg"] for q in batch["benchmark"]["queries"] if q["name"] == "JOIN")
    d_join = next(q["avg"] for q in dist["benchmark"]["queries"] if q["name"] == "JOIN")
    assert abs(b_join - 99.8022) < 0.01 and abs(d_join - 4.3926) < 0.01
    checks.append("PASS: Query Benchmarks verified (Batch JOIN 99.80ms, Distributed JOIN 4.39ms)")

    return checks


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    manifest = build_manifest()
    reports = copy_reports(manifest)
    findings = parse_findings(REALTIME_ROOT / "Part F - OLAP and Dashboard" / "PartF_10_Analytical_Findings.txt")

    batch = build_batch_module()
    dist = build_distributed_module()
    rt = build_realtime_module()

    checks = validate_all(batch, dist, rt, findings)

    overview = {
        "dataset": {
            "totalRecords": 100000,
            "totalColumns": 32,
            "uniqueProviders": 2924,
            "totalDischarges": 3432535,
            "years": [2022, 2023, 2024],
            "topStates": ["FL", "CA", "NY"],
            "topRegions": ["South", "Midwest", "Northeast", "West"],
            "source": "EDA final Project/reports/eda/eda_findings.txt",
        },
        "starSchema": {
            "factTable": {
                "name": "dw.fact_medicare",
                "rows": 100000,
                "measures": ["Tot_Dschrgs", "Avg_Submtd_Cvrd_Chrg", "Avg_Tot_Pymt_Amt", "Avg_Mdcr_Pymt_Amt", "ChargeToPaymentRatio"],
                "flags": ["PaymentBand", "ChargeBand", "DischargeVolumeBand", "HighPaymentFlag"],
            },
            "dimensions": [
                {"name": "dw.dim_provider", "key": "provider_key", "attributes": ["Rndrng_Prvdr_CCN", "Rndrng_Prvdr_Org_Name", "ProviderVolumeBand"]},
                {"name": "dw.dim_drg", "key": "drg_key", "attributes": ["DRG_Cd", "DRG_Desc"]},
                {"name": "dw.dim_geography", "key": "geo_key", "attributes": ["Rndrng_Prvdr_State_Abrvtn", "StateRegionGroup", "Rndrng_Prvdr_RUCA"]},
                {"name": "dw.dim_year", "key": "year_key", "attributes": ["ReportingYear (2022–2024)"]},
            ],
        },
        "reports": reports,
    }

    walkthrough = [
        {"step": 1, "title": "The Medicare 100K Dataset", "route": "/data", "summary": "100,000 inpatient records across 2,924 hospitals and 3,432,535 discharges (2022–2024), curated into a 5-table Star Schema."},
        {"step": 2, "title": "Batch Data Warehouse (PostgreSQL)", "route": "/batch", "summary": "Single-node PostgreSQL baseline (78.28 MB) with Apriori & FP-Growth rules, tuned Decision Tree (78.55% acc), and EXPLAIN ANALYZE benchmarks."},
        {"step": 3, "title": "Distributed Data Warehouse (Citus + Spark)", "route": "/distributed", "summary": "1 Coordinator + 2 Worker nodes with 32 hash shards; DRG-enabled MLR reaches R² = 0.8485 and JOIN latency drops to 4.39 ms."},
        {"step": 4, "title": "Real-Time Data Warehouse (Kafka → Spark → ClickHouse)", "route": "/realtime", "summary": "Live streaming ingestion into ClickHouse plus strict 2022–2023 → 2024 temporal validation."},
        {"step": 5, "title": "10 Analytical Findings (OLAP)", "route": "/insights", "summary": "South leads volume (41% of discharges); West leads average payment ($22,323); CAR T-cell DRG 18 averages $428,575."},
        {"step": 6, "title": "Regression & The DRG Effect", "route": "/compare", "summary": "Why Batch MLR R² (0.0344 without DRG) jumps to 0.8485 when DRG codes are included."},
        {"step": 7, "title": "Seen vs. Unseen DRG Spotlight", "route": "/insights", "summary": "Temporal 2024 holdout exposes a 5.25x error spike ($3,704 → $19,462 MAE) on 31 newly introduced DRG categories."},
        {"step": 8, "title": "Decision Tree Evolution", "route": "/compare", "summary": "Hyperparameter tuning lifts accuracy from 57.01% → 79.52% (0.9186 AUC), while temporal shift drops holdout accuracy to 64.15%."},
        {"step": 9, "title": "Full File Audit & Reports", "route": "/reports", "summary": "100% of source files, PNG charts, Power BI dashboards, and PDF/DOCX reports indexed and downloadable offline."},
    ]

    (DATA_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (DATA_DIR / "overview.json").write_text(json.dumps(overview, indent=2), encoding="utf-8")
    (DATA_DIR / "findings.json").write_text(json.dumps(findings, indent=2), encoding="utf-8")
    (DATA_DIR / "batch.json").write_text(json.dumps(batch, indent=2), encoding="utf-8")
    (DATA_DIR / "distributed.json").write_text(json.dumps(dist, indent=2), encoding="utf-8")
    (DATA_DIR / "realtime.json").write_text(json.dumps(rt, indent=2), encoding="utf-8")
    (DATA_DIR / "walkthrough.json").write_text(json.dumps(walkthrough, indent=2), encoding="utf-8")

    report_lines = [
        "# Build Report — `prepare_site_data.py`",
        "",
        f"- **Total source files discovered:** {len(manifest)}",
        f"- **Charts copied:** Batch={len(batch['charts'])}, Distributed={len(dist['charts'])}, Real-Time={len(rt['charts'])}",
        f"- **Reports copied:** {len(reports)}",
        "",
        "## Validation Assertions",
        *[f"- {c}" for c in checks],
    ]
    BUILD_REPORT_PATH.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"Done! Discovered {len(manifest)} files. All {len(checks)} assertions passed.")


if __name__ == "__main__":
    main()

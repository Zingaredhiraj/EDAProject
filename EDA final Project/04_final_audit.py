import os
import re
import sys
import uuid
from decimal import Decimal, InvalidOperation
from datetime import datetime
from pathlib import Path

import pandas as pd


# ============================================================
# MEDIMETRICS - FINAL DATA QUALITY AUDIT
# Independent final verification
#
# Safety:
# - Reads source and working CSV files only.
# - Does not modify any input CSV.
# - Writes reports to reports/data_quality/final_audit.
# - If an existing report is locked, saves a timestamped copy.
# ============================================================


BASE = Path(__file__).resolve().parent

WORKING_FILE = BASE / "medimetrics_100k.csv"

SOURCE_FILES = [
    BASE / "CMS_2022.csv",
    BASE / "CMS_2023.csv",
    BASE / "CMS_2024.csv",
]

OUTPUT_DIR = BASE / "reports" / "data_quality" / "final_audit"

ID_COLUMNS = [
    "Rndrng_Prvdr_CCN",
    "Rndrng_Prvdr_Zip5",
]

NUMERIC_COLUMNS = [
    "Tot_Dschrgs",
    "Avg_Submtd_Cvrd_Chrg",
    "Avg_Tot_Pymt_Amt",
    "Avg_Mdcr_Pymt_Amt",
]

FINANCIAL_COLUMNS = [
    "Avg_Tot_Pymt_Amt",
    "Avg_Submtd_Cvrd_Chrg",
]

GRAIN_COLUMNS = [
    "Rndrng_Prvdr_CCN",
    "DRG_Cd",
    "ReportingYear",
]

REQUIRED_COLUMNS = list(dict.fromkeys(
    ID_COLUMNS + NUMERIC_COLUMNS + GRAIN_COLUMNS
))


# ============================================================
# 1. GENERAL HELPERS
# ============================================================

def read_dataset(path):
    """Read CSV while preserving identifiers and blank strings."""
    try:
        return pd.read_csv(
            path,
            dtype="string",
            keep_default_na=False,
            low_memory=False,
            encoding="utf-8-sig",
            on_bad_lines="error",
        )
    except Exception as exc:
        raise RuntimeError(
            f"Could not read input file:\n{path}\n"
            f"Reason: {exc}"
        ) from exc


def validate_columns(df, required, filename):
    """Validate required columns and reject duplicate column names."""
    if not df.columns.is_unique:
        duplicated = df.columns[df.columns.duplicated()].tolist()
        raise ValueError(
            f"{filename} contains duplicate column names: {duplicated}"
        )

    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(
            f"{filename} is missing required columns: {missing}"
        )


def save_csv(df, filename):
    """
    Save a report safely.

    First tries the requested filename. If Windows/Excel/another process
    locks an existing report, saves a timestamped alternative instead.
    A temporary file prevents a partially written final report.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    target = OUTPUT_DIR / filename
    temp = OUTPUT_DIR / f".{Path(filename).stem}.{uuid.uuid4().hex}.tmp"

    try:
        df.to_csv(
            temp,
            index=False,
            encoding="utf-8-sig",
        )

        try:
            os.replace(temp, target)
            print(f"Saved: {target.name}")
            return target

        except PermissionError:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            fallback = OUTPUT_DIR / (
                f"{Path(filename).stem}_{timestamp}{Path(filename).suffix}"
            )

            try:
                os.replace(temp, fallback)
                print(
                    "\nWARNING: The original report file could not be "
                    "overwritten (it may be open in Excel or another app)."
                )
                print(f"Saved this report under an alternative name: {fallback.name}")
                return fallback
            except Exception as fallback_exc:
                raise RuntimeError(
                    f"Could not save {filename} or its timestamped alternative.\n"
                    f"Close files using this folder and check folder permissions.\n"
                    f"Reason: {fallback_exc}"
                ) from fallback_exc

    except Exception:
        if temp.exists():
            try:
                temp.unlink()
            except OSError:
                pass
        raise


def normalize_numeric_text(value):
    """
    Normalize numeric text without converting through binary float.
    Examples: '1', '1.0', and '1.00' become the same normalized value.
    Non-numeric text is retained after trimming.
    """
    text = str(value).strip()

    if text == "":
        return ""

    try:
        number = Decimal(text)
        if not number.is_finite():
            return text
        if number == 0:
            return "0"
        return format(number.normalize(), "f")
    except (InvalidOperation, ValueError):
        return text


def normalize_payload(df, payload_columns):
    """Create normalized matching keys from the selected payload columns."""
    normalized = df[payload_columns].copy()

    for col in payload_columns:
        values = normalized[col].astype("string").fillna("").str.strip()

        if col in NUMERIC_COLUMNS:
            values = values.map(normalize_numeric_text).astype("string")

        normalized[col] = values.fillna("")

    return normalized


def compare_identifier(working, source, expected_length):
    """Classify exact matches, possible leading-zero loss, and differences."""
    working = working.fillna("").astype("string").str.strip()
    source = source.fillna("").astype("string").str.strip()

    numeric = (
        working.str.fullmatch(r"\d+").fillna(False)
        & source.str.fullmatch(r"\d+").fillna(False)
    )

    padded_match = (
        numeric
        & (working.str.len() < source.str.len())
        & (source.str.len() == expected_length)
        & (working.str.zfill(expected_length) == source)
    )

    exact_match = working.eq(source)

    status = pd.Series(
        "IDENTIFIER_DIFFERENCE",
        index=working.index,
        dtype="string",
    )

    status.loc[exact_match] = "EXACT_MATCH"
    status.loc[padded_match] = "POTENTIAL_LEADING_ZERO_LOSS"

    return status


def duplicate_metrics(df, columns, label):
    """Calculate duplicate groups, participating rows, and excess rows."""
    group_sizes = df.groupby(
        columns,
        dropna=False,
        sort=False,
    ).size()

    duplicate_groups = group_sizes[group_sizes > 1]

    return {
        "duplicate_definition": label,
        "columns_checked": " | ".join(columns),
        "duplicate_group_count": int(len(duplicate_groups)),
        "participating_rows": int(duplicate_groups.sum()),
        "excess_duplicate_rows": int((duplicate_groups - 1).sum()),
    }


def to_finite_numeric(series):
    """Convert a Series to numeric and treat infinite values as invalid."""
    numeric = pd.to_numeric(series, errors="coerce")
    return numeric.where(numeric.map(
        lambda value: pd.notna(value) and abs(value) != float("inf")
    ))


# ============================================================
# 2. INPUT VERIFICATION
# ============================================================

def main():
    print("=" * 65)
    print("MEDIMETRICS FINAL DATA QUALITY AUDIT")
    print("=" * 65)

    if not WORKING_FILE.is_file():
        raise FileNotFoundError(
            f"Working dataset not found:\n{WORKING_FILE}"
        )

    for file in SOURCE_FILES:
        if not file.is_file():
            raise FileNotFoundError(
                f"Source dataset not found:\n{file}"
            )

    med = read_dataset(WORKING_FILE)

    validate_columns(
        med,
        REQUIRED_COLUMNS,
        WORKING_FILE.name,
    )

    # Keep an untouched in-memory copy for exact duplicate checking.
    # No helper columns are added to the original working DataFrame.
    med_original = med.copy(deep=True)

    source_frames = []

    for file in SOURCE_FILES:
        df = read_dataset(file)

        match = re.fullmatch(r"CMS_(\d{4})", file.stem)
        if not match:
            raise ValueError(
                f"Cannot derive reporting year from filename: {file.name}"
            )

        year = match.group(1)

        source_required = [
            col for col in REQUIRED_COLUMNS
            if col != "ReportingYear"
        ]

        validate_columns(
            df,
            source_required,
            file.name,
        )

        df["ReportingYear"] = year
        source_frames.append(df)

    cms = pd.concat(
        source_frames,
        ignore_index=True,
    )

    validate_columns(
        cms,
        REQUIRED_COLUMNS,
        "Combined CMS source dataset",
    )

    print(f"Working dataset records: {len(med):,}")
    print(f"Combined source records: {len(cms):,}")
    print("All input files verified.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


    # ========================================================
    # 3. IDENTIFIER VALIDATION
    # ========================================================

    print("\n[1/4] IDENTIFIER VALIDATION")

    payload_columns = [
        col for col in med.columns
        if col in cms.columns
        and col not in ID_COLUMNS
        and not col.startswith("_")
    ]

    if not payload_columns:
        raise ValueError(
            "No common non-identifier columns are available for matching."
        )

    # Normalize payload fields independently in both datasets.
    med_payload = normalize_payload(med, payload_columns)
    cms_payload = normalize_payload(cms, payload_columns)

    # Count source records for each complete normalized payload.
    # This uses the actual payload columns, not only a hash fingerprint.
    source_counts = (
        cms_payload.groupby(
            payload_columns,
            dropna=False,
            sort=False,
        )
        .size()
        .rename("_source_candidate_count")
        .reset_index()
    )

    med_with_counts = med_payload.merge(
        source_counts,
        on=payload_columns,
        how="left",
        validate="many_to_one",
        sort=False,
    )

    med_with_counts["_source_candidate_count"] = (
        med_with_counts["_source_candidate_count"]
        .fillna(0)
        .astype("int64")
    )

    # Only source payloads appearing exactly once can be used for
    # unambiguous identifier comparison.
    unique_source_keys = source_counts.loc[
        source_counts["_source_candidate_count"] == 1,
        payload_columns,
    ]

    source_ids = cms[ID_COLUMNS].copy()

    source_for_matching = cms_payload.copy()
    source_for_matching["source_CCN"] = source_ids[
        "Rndrng_Prvdr_CCN"
    ].values
    source_for_matching["source_ZIP5"] = source_ids[
        "Rndrng_Prvdr_Zip5"
    ].values

    source_unique = unique_source_keys.merge(
        source_for_matching,
        on=payload_columns,
        how="left",
        validate="one_to_one",
        sort=False,
    )

    # Build working-side matching frame with original identifiers.
    working_for_matching = med_payload.copy()
    working_for_matching["Rndrng_Prvdr_CCN"] = (
        med["Rndrng_Prvdr_CCN"].values
    )
    working_for_matching["Rndrng_Prvdr_Zip5"] = (
        med["Rndrng_Prvdr_Zip5"].values
    )

    working_for_matching["_source_candidate_count"] = (
        med_with_counts["_source_candidate_count"].values
    )

    matched = working_for_matching.merge(
        source_unique[
            payload_columns + ["source_CCN", "source_ZIP5"]
        ],
        on=payload_columns,
        how="left",
        validate="many_to_one",
        sort=False,
    )

    unique_mask = matched["_source_candidate_count"] == 1
    matched_unique = matched.loc[unique_mask].copy()

    matched_unique["CCN_status"] = compare_identifier(
        matched_unique["Rndrng_Prvdr_CCN"],
        matched_unique["source_CCN"],
        6,
    )

    matched_unique["ZIP5_status"] = compare_identifier(
        matched_unique["Rndrng_Prvdr_Zip5"],
        matched_unique["source_ZIP5"],
        5,
    )

    identifier_differences = matched_unique.loc[
        (matched_unique["CCN_status"] != "EXACT_MATCH")
        | (matched_unique["ZIP5_status"] != "EXACT_MATCH")
    ].copy()

    save_csv(
        identifier_differences,
        "identifier_differences.csv",
    )

    no_candidate_count = int(
        (med_with_counts["_source_candidate_count"] == 0).sum()
    )

    multiple_candidate_count = int(
        (med_with_counts["_source_candidate_count"] > 1).sum()
    )

    identifier_summary = pd.DataFrame([
        {"metric": "Working records", "count": len(med)},
        {
            "metric": "Records with no source candidate",
            "count": no_candidate_count,
        },
        {
            "metric": "Records with multiple source candidates",
            "count": multiple_candidate_count,
        },
        {
            "metric": "Uniquely matched records",
            "count": len(matched_unique),
        },
        {
            "metric": "Exact CCN matches",
            "count": int(
                (matched_unique["CCN_status"] == "EXACT_MATCH").sum()
            ),
        },
        {
            "metric": "Potential CCN leading-zero losses",
            "count": int(
                (
                    matched_unique["CCN_status"]
                    == "POTENTIAL_LEADING_ZERO_LOSS"
                ).sum()
            ),
        },
        {
            "metric": "Exact ZIP5 matches",
            "count": int(
                (matched_unique["ZIP5_status"] == "EXACT_MATCH").sum()
            ),
        },
        {
            "metric": "Potential ZIP5 leading-zero losses",
            "count": int(
                (
                    matched_unique["ZIP5_status"]
                    == "POTENTIAL_LEADING_ZERO_LOSS"
                ).sum()
            ),
        },
    ])

    save_csv(
        identifier_summary,
        "identifier_validation.csv",
    )

    print(
        f"Uniquely matched records: {len(matched_unique):,}"
    )
    print(
        f"Identifier difference records: {len(identifier_differences):,}"
    )


    # ========================================================
    # 4. FINANCIAL RELATIONSHIP VALIDATION
    # ========================================================

    print("\n[2/4] FINANCIAL VALIDATION")

    financial_numeric = pd.DataFrame(index=med.index)

    for col in FINANCIAL_COLUMNS:
        financial_numeric[col] = to_finite_numeric(med[col])

    financial_valid = financial_numeric.notna().all(axis=1)

    # Negative financial amounts are treated as invalid values.
    nonnegative = (
        financial_numeric[FINANCIAL_COLUMNS] >= 0
    ).all(axis=1)

    financial_valid = financial_valid & nonnegative

    financial_issues_mask = (
        financial_valid
        & (
            financial_numeric["Avg_Tot_Pymt_Amt"]
            > financial_numeric["Avg_Submtd_Cvrd_Chrg"]
        )
    )

    financial_issues = med.loc[financial_issues_mask].copy()
    financial_count = int(financial_issues_mask.sum())

    save_csv(
        financial_issues,
        "financial_relationships.csv",
    )

    save_csv(
        financial_issues.head(10),
        "financial_relationships_sample.csv",
    )

    financial_summary = pd.DataFrame([
        {
            "metric": "Total records",
            "count": len(med),
        },
        {
            "metric": "Records with valid financial values",
            "count": int(financial_valid.sum()),
        },
        {
            "metric": "Records with missing/invalid/negative financial values",
            "count": int((~financial_valid).sum()),
        },
        {
            "metric": "Records flagged: Total Payment > Submitted Covered Charges",
            "count": financial_count,
        },
    ])

    save_csv(
        financial_summary,
        "financial_validation_summary.csv",
    )

    print(
        f"Records flagged (Total Payment > Covered Charges): "
        f"{financial_count:,}"
    )


    # ========================================================
    # 5. DUPLICATE VALIDATION
    # ========================================================

    print("\n[3/4] DUPLICATE VALIDATION")

    # Exact duplicate detection uses the same original columns
    # for both the row report and the metrics.
    exact_duplicate_mask = med_original.duplicated(keep=False)

    exact_duplicate_rows = med_original.loc[
        exact_duplicate_mask
    ].copy()

    exact_metrics = duplicate_metrics(
        med_original,
        list(med_original.columns),
        "Exact record duplicates",
    )

    grain_group_sizes = (
        med_original.groupby(
            GRAIN_COLUMNS,
            dropna=False,
            sort=False,
        )
        .size()
    )

    grain_duplicate_groups = grain_group_sizes[
        grain_group_sizes > 1
    ]

    grain_duplicate_mask = med_original.duplicated(
        subset=GRAIN_COLUMNS,
        keep=False,
    )

    grain_duplicate_rows = med_original.loc[
        grain_duplicate_mask
    ].copy()

    grain_metrics = duplicate_metrics(
        med_original,
        GRAIN_COLUMNS,
        "CCN + DRG + ReportingYear",
    )

    duplicate_summary = pd.DataFrame([
        exact_metrics,
        grain_metrics,
    ])

    save_csv(
        duplicate_summary,
        "duplicate_analysis.csv",
    )

    save_csv(
        exact_duplicate_rows,
        "exact_duplicate_rows.csv",
    )

    save_csv(
        grain_duplicate_rows,
        "grain_duplicate_rows.csv",
    )

    grain_groups_report = (
        grain_duplicate_groups
        .rename("record_count")
        .reset_index()
    )

    save_csv(
        grain_groups_report,
        "grain_duplicate_groups.csv",
    )

    print(
        f"Exact duplicate groups: "
        f"{exact_metrics['duplicate_group_count']:,}"
    )

    print(
        f"Business grain duplicate groups: "
        f"{grain_metrics['duplicate_group_count']:,}"
    )


    # ========================================================
    # 6. OUTLIER VALIDATION - IQR METHOD
    # ========================================================

    print("\n[4/4] OUTLIER VALIDATION")

    outlier_summary = []
    all_outlier_rows = []
    outlier_record_indexes = set()

    for col in NUMERIC_COLUMNS:
        values = to_finite_numeric(med[col])
        series = values.dropna()

        if series.empty:
            raise ValueError(
                f"No valid finite numerical observations in {col}."
            )

        q1 = series.quantile(0.25)
        median = series.quantile(0.50)
        q3 = series.quantile(0.75)

        iqr = q3 - q1

        lower_15 = q1 - (1.5 * iqr)
        upper_15 = q3 + (1.5 * iqr)

        lower_30 = q1 - (3.0 * iqr)
        upper_30 = q3 + (3.0 * iqr)

        outlier_mask = (
            values.notna()
            & (
                (values < lower_15)
                | (values > upper_15)
            )
        )

        extreme_mask = (
            values.notna()
            & (
                (values < lower_30)
                | (values > upper_30)
            )
        )

        outlier_count = int(outlier_mask.sum())
        extreme_count = int(extreme_mask.sum())
        valid_count = int(len(series))

        outlier_percent = (
            outlier_count / valid_count * 100
        )

        extreme_percent = (
            extreme_count / valid_count * 100
        )

        outlier_summary.append({
            "numerical_measure": col,
            "valid_observations": valid_count,
            "missing_or_invalid": len(med) - valid_count,
            "minimum": series.min(),
            "Q1": q1,
            "median": median,
            "Q3": q3,
            "maximum": series.max(),
            "IQR": iqr,
            "lower_1_5_IQR": lower_15,
            "upper_1_5_IQR": upper_15,
            "outlier_count": outlier_count,
            "outlier_percentage": outlier_percent,
            "lower_3_IQR": lower_30,
            "upper_3_IQR": upper_30,
            "extreme_outlier_count": extreme_count,
            "extreme_outlier_percentage": extreme_percent,
        })

        affected = med.loc[outlier_mask].copy()
        affected["numerical_measure"] = col
        affected["observed_value"] = values.loc[outlier_mask]
        affected["outlier_type"] = "1.5_IQR"

        affected.loc[
            extreme_mask.loc[affected.index],
            "outlier_type",
        ] = "EXTREME_3_IQR"

        affected["lower_1_5_IQR"] = lower_15
        affected["upper_1_5_IQR"] = upper_15
        affected["lower_3_IQR"] = lower_30
        affected["upper_3_IQR"] = upper_30

        all_outlier_rows.append(affected)
        outlier_record_indexes.update(affected.index.tolist())

    outlier_df = pd.DataFrame(outlier_summary)

    save_csv(
        outlier_df,
        "outlier_analysis.csv",
    )

    all_outliers = pd.concat(
        all_outlier_rows,
        ignore_index=True,
    )

    save_csv(
        all_outliers,
        "outlier_records.csv",
    )

    unique_outlier_records = len(outlier_record_indexes)
    total_outlier_observations = len(all_outliers)


    # ========================================================
    # 7. FINAL AUDIT SUMMARY
    # ========================================================

    summary = [
        ("Working dataset", WORKING_FILE.name),
        ("Total working records", len(med)),
        ("Total source records", len(cms)),
        ("Uniquely matched records", len(matched_unique)),
        ("Unmatched records", no_candidate_count),
        ("Ambiguous source matches", multiple_candidate_count),
        ("Identifier difference records", len(identifier_differences)),
        ("Financial inversion records", financial_count),
        ("Exact duplicate groups", exact_metrics["duplicate_group_count"]),
        ("Exact duplicate participating rows", exact_metrics["participating_rows"]),
        ("Exact duplicate excess rows", exact_metrics["excess_duplicate_rows"]),
        ("Business grain duplicate groups", grain_metrics["duplicate_group_count"]),
        ("Business grain participating rows", grain_metrics["participating_rows"]),
        ("Business grain excess rows", grain_metrics["excess_duplicate_rows"]),
        ("Total outlier observations across measures", total_outlier_observations),
        ("Unique records flagged as outliers", unique_outlier_records),
    ]

    summary_df = pd.DataFrame(
        summary,
        columns=["Metric", "Result"],
    )

    save_csv(
        summary_df,
        "final_audit_summary.csv",
    )


    # ========================================================
    # 8. COMPLETION
    # ========================================================

    print("\n" + "=" * 65)
    print("FINAL AUDIT COMPLETED SUCCESSFULLY")
    print("=" * 65)

    print(f"Working records: {len(med):,}")
    print(f"Combined source records: {len(cms):,}")
    print(f"Unique matches: {len(matched_unique):,}")
    print(f"Unmatched records: {no_candidate_count:,}")
    print(f"Ambiguous matches: {multiple_candidate_count:,}")
    print(f"Identifier differences: {len(identifier_differences):,}")
    print(f"Financial records flagged: {financial_count:,}")
    print(
        f"Exact duplicate excess rows: "
        f"{exact_metrics['excess_duplicate_rows']:,}"
    )
    print(
        f"Grain duplicate excess rows: "
        f"{grain_metrics['excess_duplicate_rows']:,}"
    )
    print(
        f"Outlier observations across measures: "
        f"{total_outlier_observations:,}"
    )
    print(
        f"Unique records flagged as outliers: "
        f"{unique_outlier_records:,}"
    )

    print("\nReports saved in:")
    print(OUTPUT_DIR)

    print("\nNo original CSV files were modified.")
    print("No working dataset records were modified.")
    print("FINAL AUDIT EXIT CODE: 0")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("\n" + "=" * 65)
        print("FINAL AUDIT FAILED")
        print("=" * 65)
        print(f"{type(error).__name__}: {error}")
        print("\nNo success status is being reported.")
        sys.exit(1)

"""Corrected Part-A curation script for the Medicare hospital dataset."""
from pathlib import Path
import hashlib
import sys
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "medimetrics_100k.csv"
OUTPUT_DIR = BASE_DIR / "reports" / "data_quality" / "final_audit" / "curated"
EXPECTED_ROWS = 100_000
ID_DTYPES = {
    "Rndrng_Prvdr_CCN": "string",
    "Rndrng_Prvdr_Zip5": "string",
    "Rndrng_Prvdr_State_Abrvtn": "string",
}
ORIGINAL_COLUMNS_REQUIRED = [
    "Rndrng_Prvdr_CCN", "Rndrng_Prvdr_Org_Name", "Rndrng_Prvdr_City",
    "Rndrng_Prvdr_St", "Rndrng_Prvdr_State_FIPS", "Rndrng_Prvdr_Zip5",
    "Rndrng_Prvdr_State_Abrvtn", "Rndrng_Prvdr_RUCA",
    "Rndrng_Prvdr_RUCA_Desc", "DRG_Cd", "DRG_Desc", "Tot_Dschrgs",
    "Avg_Submtd_Cvrd_Chrg", "Avg_Tot_Pymt_Amt", "Avg_Mdcr_Pymt_Amt",
    "ReportingYear",
]
MEASURES = [
    "Tot_Dschrgs", "Avg_Submtd_Cvrd_Chrg",
    "Avg_Tot_Pymt_Amt", "Avg_Mdcr_Pymt_Amt",
]

# U.S. Census Bureau four-region classification.
# DC is in the South; WV is also in the South.
STATE_REGION = {
    # Northeast
    "CT":"Northeast", "ME":"Northeast", "MA":"Northeast",
    "NH":"Northeast", "RI":"Northeast", "VT":"Northeast",
    "NJ":"Northeast", "NY":"Northeast", "PA":"Northeast",
    # Midwest
    "IL":"Midwest", "IN":"Midwest", "MI":"Midwest", "OH":"Midwest",
    "WI":"Midwest", "IA":"Midwest", "KS":"Midwest", "MN":"Midwest",
    "MO":"Midwest", "NE":"Midwest", "ND":"Midwest", "SD":"Midwest",
    # South
    "DE":"South", "FL":"South", "GA":"South", "MD":"South",
    "NC":"South", "SC":"South", "VA":"South", "WV":"South",
    "DC":"South", "AL":"South", "KY":"South", "MS":"South",
    "TN":"South", "AR":"South", "LA":"South", "OK":"South", "TX":"South",
    # West
    "AK":"West", "AZ":"West", "CA":"West", "CO":"West",
    "HI":"West", "ID":"West", "MT":"West", "NV":"West",
    "NM":"West", "OR":"West", "UT":"West", "WA":"West", "WY":"West",
}

def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if not INPUT_FILE.is_file():
        print(f"ERROR: Input file not found: {INPUT_FILE}")
        return 1

    before_hash = file_hash(INPUT_FILE)
    original = pd.read_csv(INPUT_FILE, dtype=ID_DTYPES)
    missing = [c for c in ORIGINAL_COLUMNS_REQUIRED if c not in original.columns]
    if missing:
        print(f"ERROR: Missing required columns: {missing}")
        return 1
    if len(original) != EXPECTED_ROWS:
        print(f"ERROR: Expected {EXPECTED_ROWS} rows, found {len(original)}")
        return 1

    original_columns = list(original.columns)
    med = original.copy(deep=True)
    for c in MEASURES:
        med[c] = pd.to_numeric(med[c], errors="coerce")

    # Quartile-based bands.
    band_sources = {
        "DischargeVolumeBand": "Tot_Dschrgs",
        "PaymentBand": "Avg_Tot_Pymt_Amt",
        "ChargeBand": "Avg_Submtd_Cvrd_Chrg",
    }
    band_thresholds = {}
    for band, col in band_sources.items():
        q1, q3 = med[col].quantile([0.25, 0.75])
        band_thresholds[band] = (float(q1), float(q3))
        med[band] = np.select(
            [med[col].le(q1), med[col].gt(q3)],
            ["Low", "High"], default="Medium"
        )

    # Charge-to-payment ratio; zero denominator becomes NaN.
    med["ChargeToPaymentRatio"] = (
        med["Avg_Submtd_Cvrd_Chrg"] /
        med["Avg_Tot_Pymt_Amt"].replace(0, np.nan)
    )

    # Independent 80th-percentile high-payment flag.
    high_payment_threshold = float(med["Avg_Tot_Pymt_Amt"].quantile(0.80))
    med["HighPaymentFlag"] = (
        med["Avg_Tot_Pymt_Amt"] >= high_payment_threshold
    ).fillna(False)

    # Provider-year discharge totals and quintile bands.
    provider_year = (
        med.groupby(["Rndrng_Prvdr_CCN", "ReportingYear"], dropna=False)
        ["Tot_Dschrgs"].sum(min_count=1).rename("ProviderYearDischarges")
        .reset_index()
    )
    quintile_values = provider_year["ProviderYearDischarges"].quantile(
        [0.2, 0.4, 0.6, 0.8]
    )
    q20, q40, q60, q80 = [float(quintile_values.loc[q]) for q in (0.2,0.4,0.6,0.8)]

    def provider_band(v):
        if pd.isna(v): return pd.NA
        if v <= q20: return "VeryLow"
        if v <= q40: return "Low"
        if v <= q60: return "Medium"
        if v <= q80: return "High"
        return "VeryHigh"

    provider_year["ProviderVolumeBand"] = provider_year[
        "ProviderYearDischarges"
    ].apply(provider_band)
    band_lookup = provider_year.set_index(
        ["Rndrng_Prvdr_CCN", "ReportingYear"]
    )["ProviderVolumeBand"]
    med["ProviderVolumeBand"] = pd.Series(
        [band_lookup.get((ccn, yr), pd.NA)
         for ccn, yr in zip(med["Rndrng_Prvdr_CCN"], med["ReportingYear"])],
        index=med.index, dtype="string"
    )

    # State region mapping and coverage report.
    med["Rndrng_Prvdr_State_Abrvtn"] = (
        med["Rndrng_Prvdr_State_Abrvtn"].astype("string").str.strip().str.upper()
    )
    med["StateRegionGroup"] = med["Rndrng_Prvdr_State_Abrvtn"].map(
        STATE_REGION
    ).astype("string")
    source_states = set(med["Rndrng_Prvdr_State_Abrvtn"].dropna().unique())
    unmapped_states = sorted(source_states - set(STATE_REGION))
    pd.DataFrame(sorted(STATE_REGION.items()), columns=["State","Region"]).to_csv(
        OUTPUT_DIR / "state_region_mapping.csv", index=False
    )
    if unmapped_states:
        pd.DataFrame({"UnmappedState":unmapped_states}).to_csv(
            OUTPUT_DIR / "unmapped_states.csv", index=False
        )

    # DRGGroup is intentionally not fabricated without an authoritative
    # CMS MS-DRG mapping reference.
    unique_drg_count = int(med["DRG_Cd"].nunique(dropna=True))
    pd.DataFrame([{
        "Status":"Pending: authoritative CMS MS-DRG reference unavailable; no mapping invented",
        "Unique_DRG_Count":unique_drg_count
    }]).to_csv(OUTPUT_DIR / "drg_mapping_status.csv", index=False)

    # Eight outlier flags: 1.5*IQR and 3*IQR for four measures.
    outlier_rows = []
    flag_columns = []
    for col in MEASURES:
        s = med[col]
        q1, q3 = s.quantile([0.25,0.75])
        iqr = q3-q1
        low15, high15 = q1-1.5*iqr, q3+1.5*iqr
        low3, high3 = q1-3*iqr, q3+3*iqr
        f15 = f"{col}_outlier_1_5iqr"
        f3 = f"{col}_outlier_3iqr"
        med[f15] = ((s < low15) | (s > high15)).fillna(False)
        med[f3] = ((s < low3) | (s > high3)).fillna(False)
        flag_columns.extend([f15,f3])
        violations = int((med[f3] & ~med[f15]).sum())
        outlier_rows.append({
            "Measure":col, "Q1":q1, "Q3":q3, "IQR":iqr,
            "Lower_1_5_IQR":low15, "Upper_1_5_IQR":high15,
            "Lower_3_IQR":low3, "Upper_3_IQR":high3,
            "Outliers_1_5_IQR":int(med[f15].sum()),
            "Outliers_3_IQR":int(med[f3].sum()),
            "Nesting_Violations":violations
        })
    pd.DataFrame(outlier_rows).to_csv(
        OUTPUT_DIR / "outlier_thresholds.csv", index=False
    )
    if any(x["Nesting_Violations"] for x in outlier_rows):
        print("ERROR: Outlier nesting validation failed.")
        return 1

    # Financial inversion flag and supporting report.
    med["payment_exceeds_charge"] = (
        med["Avg_Tot_Pymt_Amt"] > med["Avg_Submtd_Cvrd_Chrg"]
    ).fillna(False)
    financial = med.loc[med["payment_exceeds_charge"]].copy()
    financial.to_csv(OUTPUT_DIR / "financial_inversions.csv", index=False)

    # Missing RUCA report.
    med.loc[med["Rndrng_Prvdr_RUCA"].isna()].to_csv(
        OUTPUT_DIR / "missing_value_report.csv", index=False
    )

    # Outlier flags export.
    med[["Rndrng_Prvdr_CCN","DRG_Cd","ReportingYear"]+flag_columns].to_csv(
        OUTPUT_DIR / "outlier_flags.csv", index=False
    )

    # Identifier format/presence report. This does not falsely compare
    # each identifier to itself or claim a cross-source match.
    id_report = pd.DataFrame([
        ["CCN_non_null", int(med["Rndrng_Prvdr_CCN"].notna().sum())],
        ["ZIP5_non_null", int(med["Rndrng_Prvdr_Zip5"].notna().sum())],
        ["CCN_length_6", int(med["Rndrng_Prvdr_CCN"].str.len().eq(6).sum())],
        ["ZIP5_length_5", int(med["Rndrng_Prvdr_Zip5"].str.len().eq(5).sum())],
    ], columns=["Metric","Count"])
    id_report.to_csv(OUTPUT_DIR / "identifier_validation_report.csv", index=False)

    # Preserve all original columns and values exactly.
    try:
        pd.testing.assert_frame_equal(
            med[original_columns], original, check_dtype=True, check_exact=True
        )
    except AssertionError as exc:
        print("ERROR: Original source columns/values changed.")
        print(exc)
        return 1
    if len(med) != EXPECTED_ROWS or len(flag_columns) != 8:
        print("ERROR: Row count or outlier flag count validation failed.")
        return 1
    if file_hash(INPUT_FILE) != before_hash:
        print("ERROR: Input file hash changed during processing.")
        return 1

    ruca_missing = int(med["Rndrng_Prvdr_RUCA"].isna().sum())
    financial_count = int(med["payment_exceeds_charge"].sum())

    # Summary explicitly distinguishes required attributes implemented
    # from DRGGroup which is pending.
    summary = {
        "total_rows":len(med),
        "original_columns":len(original_columns),
        "new_derived_columns_created":7,
        "required_derived_attributes":9,
        "drg_group_status":"pending_authoritative_reference",
        "outlier_flag_columns":len(flag_columns),
        "financial_inversion_rows":financial_count,
        "missing_ruca_rows":ruca_missing,
        "state_region_mapping_entries":len(STATE_REGION),
        "source_state_codes_found":len(source_states),
        "unmapped_source_state_codes":len(unmapped_states),
        "final_column_count":len(med.columns),
        "original_columns_values_preserved":True,
        "input_file_hash_unchanged":True,
    }
    pd.DataFrame([summary]).to_csv(OUTPUT_DIR/"curation_summary.csv",index=False)

    log = [
        "MEDICARE DATA CURATION LOG",
        f"Execution time: {pd.Timestamp.now()}",
        f"Input rows: {len(original)}",
        f"Original columns preserved: {len(original_columns)}",
        "Quartile band thresholds:",
    ]
    for band,(q1,q3) in band_thresholds.items():
        log.append(f"{band}: Q1={q1}, Q3={q3}")
    log += [
        f"HighPaymentFlag 80th percentile: {high_payment_threshold}",
        f"Provider-year quintiles: 20%={q20}, 40%={q40}, 60%={q60}, 80%={q80}",
        f"State mapping dictionary entries: {len(STATE_REGION)}",
        f"Source states found: {len(source_states)}",
        f"Unmapped source states: {unmapped_states}",
        "Outlier results:",
    ]
    for x in outlier_rows:
        log.append(
            f"{x['Measure']}: 1.5xIQR={x['Outliers_1_5_IQR']}, "
            f"3xIQR={x['Outliers_3_IQR']}, violations={x['Nesting_Violations']}"
        )
    log += [
        f"Financial inversion rows: {financial_count}",
        f"Missing RUCA rows retained: {ruca_missing}",
        f"Unique DRG codes: {unique_drg_count}",
        "DRGGroup: pending authoritative CMS reference; no categories fabricated.",
        "Original source values: preserved.",
        f"Final column count: {len(med.columns)}",
    ]
    (OUTPUT_DIR/"curation_log.txt").write_text("\n".join(log),encoding="utf-8")

    # Save curated dataset only after validations pass.
    curated_path = OUTPUT_DIR/"medimetrics_curated.csv"
    med.to_csv(curated_path,index=False)

    print("CURATION COMPLETED")
    print(f"Rows: {len(med)}")
    print(f"Columns: {len(med.columns)}")
    print(f"State mapping entries: {len(STATE_REGION)}")
    print(f"Unmapped source states: {unmapped_states}")
    print(f"Financial flags: {financial_count}")
    print(f"Missing RUCA: {ruca_missing}")
    print("Eight outlier flags created; nesting checks passed.")
    print("Original columns and values preserved.")
    print("DRGGroup remains pending authoritative reference.")
    print(f"Curated dataset: {curated_path}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

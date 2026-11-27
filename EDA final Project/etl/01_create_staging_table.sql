
-- ============================================================
-- MEDICARE HOSPITAL DATA WAREHOUSE
-- ETL: STAGING TABLE
-- Source: medimetrics_curated.csv
-- Expected columns: 32
-- ============================================================

CREATE SCHEMA IF NOT EXISTS staging;

CREATE TABLE IF NOT EXISTS staging.medicare_raw (

    -- Original CMS columns
    rndrng_prvdr_ccn VARCHAR(10),
    rndrng_prvdr_org_name VARCHAR(255),
    rndrng_prvdr_city VARCHAR(100),
    rndrng_prvdr_st VARCHAR(100),
    rndrng_prvdr_state_fips VARCHAR(10),
    rndrng_prvdr_zip5 VARCHAR(5),
    rndrng_prvdr_state_abrvtn VARCHAR(2),
    rndrng_prvdr_ruca VARCHAR(20),
    rndrng_prvdr_ruca_desc VARCHAR(255),
    drg_cd INTEGER,
    drg_desc VARCHAR(500),
    tot_dschrgs INTEGER,
    avg_submtd_cvrd_chrg NUMERIC(15,2),
    avg_tot_pymt_amt NUMERIC(15,2),
    avg_mdcr_pymt_amt NUMERIC(15,2),
    reportingyear SMALLINT,

    -- Derived attributes
    dischargevolumeband VARCHAR(30),
    paymentband VARCHAR(30),
    chargeband VARCHAR(30),
    chargetopaymentratio NUMERIC(18,6),
    highpaymentflag BOOLEAN,
    providervolumeband VARCHAR(30),
    stateregiongroup VARCHAR(50),

    -- Outlier flags
    tot_dschrgs_outlier_1_5iqr BOOLEAN,
    tot_dschrgs_outlier_3iqr BOOLEAN,
    avg_submtd_cvrd_chrg_outlier_1_5iqr BOOLEAN,
    avg_submtd_cvrd_chrg_outlier_3iqr BOOLEAN,
    avg_tot_pymt_amt_outlier_1_5iqr BOOLEAN,
    avg_tot_pymt_amt_outlier_3iqr BOOLEAN,
    avg_mdcr_pymt_amt_outlier_1_5iqr BOOLEAN,
    avg_mdcr_pymt_amt_outlier_3iqr BOOLEAN,

    -- Financial validation
    payment_exceeds_charge BOOLEAN
);

-- Verify staging table
SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_schema = 'staging'
  AND table_name = 'medicare_raw';

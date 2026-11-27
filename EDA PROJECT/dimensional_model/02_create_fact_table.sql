
-- ============================================================
-- MEDICARE HOSPITAL DATA WAREHOUSE
-- PART B: FACT TABLE CREATION
-- Database: medicare_hospital_dw
-- Schema: dw
-- PostgreSQL 18
-- ============================================================

CREATE TABLE IF NOT EXISTS dw.fact_medicare (

    -- Primary key
    fact_key BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Foreign keys
    provider_key BIGINT NOT NULL,
    drg_key BIGINT NOT NULL,
    year_key SMALLINT NOT NULL,
    geography_key BIGINT NOT NULL,

    -- Original numerical measures
    total_discharges INTEGER NOT NULL,
    avg_submitted_covered_charges NUMERIC(15, 2) NOT NULL,
    avg_total_payment NUMERIC(15, 2) NOT NULL,
    avg_medicare_payment NUMERIC(15, 2) NOT NULL,

    -- Derived analytical attributes
    discharge_volume_band VARCHAR(30),
    payment_band VARCHAR(30),
    charge_band VARCHAR(30),
    charge_to_payment_ratio NUMERIC(18, 6),
    high_payment_flag BOOLEAN,
    provider_volume_band VARCHAR(30),

    -- Outlier flags: Discharges
    total_discharges_outlier_1_5iqr BOOLEAN,
    total_discharges_outlier_3iqr BOOLEAN,

    -- Outlier flags: Submitted covered charges
    submitted_charges_outlier_1_5iqr BOOLEAN,
    submitted_charges_outlier_3iqr BOOLEAN,

    -- Outlier flags: Total payment
    total_payment_outlier_1_5iqr BOOLEAN,
    total_payment_outlier_3iqr BOOLEAN,

    -- Outlier flags: Medicare payment
    medicare_payment_outlier_1_5iqr BOOLEAN,
    medicare_payment_outlier_3iqr BOOLEAN,

    -- Financial validation flag
    payment_exceeds_charge BOOLEAN,

    -- Constraints
    CONSTRAINT pk_fact_medicare
        PRIMARY KEY (fact_key),

    CONSTRAINT uq_fact_provider_drg_year
        UNIQUE (provider_key, drg_key, year_key),

    CONSTRAINT fk_fact_provider
        FOREIGN KEY (provider_key)
        REFERENCES dw.dim_provider(provider_key),

    CONSTRAINT fk_fact_drg_year
        FOREIGN KEY (drg_key, year_key)
        REFERENCES dw.dim_drg(drg_key, reporting_year),

    CONSTRAINT fk_fact_year
        FOREIGN KEY (year_key)
        REFERENCES dw.dim_year(year_key),

    CONSTRAINT fk_fact_geography
        FOREIGN KEY (geography_key)
        REFERENCES dw.dim_geography(geography_key),

    CONSTRAINT chk_fact_discharges
        CHECK (total_discharges >= 0),

    CONSTRAINT chk_fact_charges
        CHECK (avg_submitted_covered_charges >= 0),

    CONSTRAINT chk_fact_total_payment
        CHECK (avg_total_payment >= 0),

    CONSTRAINT chk_fact_medicare_payment
        CHECK (avg_medicare_payment >= 0)
);

-- ============================================================
-- VERIFY FACT TABLE CREATION
-- ============================================================

SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_schema = 'dw'
  AND table_name = 'fact_medicare';

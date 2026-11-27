
-- ============================================================
-- MEDICARE HOSPITAL DATA WAREHOUSE
-- PART B: DIMENSION TABLE CREATION
-- Database : medicare_hospital_dw
-- Schema   : dw
-- PostgreSQL Version: 18
-- ============================================================

-- STEP 1: CREATE WAREHOUSE SCHEMA
CREATE SCHEMA IF NOT EXISTS dw;


-- ============================================================
-- STEP 2: PROVIDER DIMENSION
-- One record per unique provider CCN
-- ============================================================

CREATE TABLE IF NOT EXISTS dw.dim_provider (
    provider_key BIGINT GENERATED ALWAYS AS IDENTITY,
    provider_ccn VARCHAR(10) NOT NULL,
    provider_org_name VARCHAR(255),

    CONSTRAINT pk_dim_provider
        PRIMARY KEY (provider_key),

    CONSTRAINT uq_dim_provider_ccn
        UNIQUE (provider_ccn)
);


-- ============================================================
-- STEP 3: DRG DIMENSION
-- One record per DRG code per reporting year
-- Preserves historical DRG descriptions
-- ============================================================

CREATE TABLE IF NOT EXISTS dw.dim_drg (
    drg_key BIGINT GENERATED ALWAYS AS IDENTITY,
    drg_code INTEGER NOT NULL,
    drg_description VARCHAR(500) NOT NULL,
    reporting_year SMALLINT NOT NULL,

    CONSTRAINT pk_dim_drg
        PRIMARY KEY (drg_key),

    CONSTRAINT uq_dim_drg_year
        UNIQUE (drg_code, reporting_year),

    CONSTRAINT chk_dim_drg_year
        CHECK (reporting_year BETWEEN 1900 AND 2100)
);


-- ============================================================
-- STEP 4: YEAR DIMENSION
-- One record per reporting year
-- ============================================================

CREATE TABLE IF NOT EXISTS dw.dim_year (
    year_key SMALLINT,
    reporting_year SMALLINT NOT NULL,

    CONSTRAINT pk_dim_year
        PRIMARY KEY (year_key),

    CONSTRAINT uq_dim_year_reporting_year
        UNIQUE (reporting_year),

    CONSTRAINT chk_dim_year
        CHECK (
            year_key = reporting_year
            AND reporting_year BETWEEN 1900 AND 2100
        )
);


-- ============================================================
-- STEP 5: GEOGRAPHY DIMENSION
-- One record per unique provider geography combination
-- NULL RUCA values are preserved
-- ============================================================

CREATE TABLE IF NOT EXISTS dw.dim_geography (
    geography_key BIGINT GENERATED ALWAYS AS IDENTITY,
    provider_city VARCHAR(100) NOT NULL,
    provider_state VARCHAR(100) NOT NULL,
    state_fips VARCHAR(10) NOT NULL,
    zip5 VARCHAR(5) NOT NULL,
    state_abbreviation VARCHAR(2) NOT NULL,
    ruca_code VARCHAR(20),
    ruca_description VARCHAR(255),
    state_region_group VARCHAR(50) NOT NULL,

    CONSTRAINT pk_dim_geography
        PRIMARY KEY (geography_key),

    CONSTRAINT uq_dim_geography
        UNIQUE NULLS NOT DISTINCT (
            provider_city,
            provider_state,
            state_fips,
            zip5,
            state_abbreviation,
            ruca_code,
            ruca_description,
            state_region_group
        )
);


-- ============================================================
-- STEP 6: VERIFY DIMENSION TABLES
-- ============================================================

SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_schema = 'dw'
  AND table_type = 'BASE TABLE'
ORDER BY table_name;


-- ============================================================
-- END OF DIMENSION TABLE CREATION
-- ============================================================

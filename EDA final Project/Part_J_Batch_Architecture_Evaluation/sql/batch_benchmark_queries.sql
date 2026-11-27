-- COUNT
SELECT COUNT(*)
        FROM dw.fact_medicare;

-- AGGREGATION
SELECT
            y.reporting_year,
            SUM(f.total_discharges) AS total_discharges
        FROM dw.fact_medicare f
        JOIN dw.dim_year y
            ON f.year_key = y.year_key
        GROUP BY y.reporting_year
        ORDER BY y.reporting_year;

-- JOIN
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
        ORDER BY y.reporting_year;
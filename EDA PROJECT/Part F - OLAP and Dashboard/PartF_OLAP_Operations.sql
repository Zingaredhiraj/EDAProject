-- ============================================================
-- PART F: OLAP OPERATIONS
-- Healthcare Utilization and Hospital Payment Analytics
-- Database: realtime_dw
-- Table: medicare_events
-- ============================================================


-- 1. ROLL-UP OPERATION
-- Business Question:
-- What is the total Medicare discharge volume for each region?

SELECT
    StateRegionGroup AS Region,
    sum(ifNull(Tot_Dschrgs, 0)) AS Total_Discharges
FROM realtime_dw.medicare_events
GROUP BY StateRegionGroup
ORDER BY Total_Discharges DESC;


-- 2. DRILL-DOWN OPERATION
-- Business Question:
-- How can regional discharge totals be examined at state level?

SELECT
    StateRegionGroup AS Region,
    Rndrng_Prvdr_State_Abrvtn AS State,
    sum(ifNull(Tot_Dschrgs, 0)) AS Total_Discharges
FROM realtime_dw.medicare_events
GROUP BY
    StateRegionGroup,
    Rndrng_Prvdr_State_Abrvtn
ORDER BY
    Region,
    Total_Discharges DESC;


-- 3. SLICE OPERATION
-- Business Question:
-- What are the Medicare discharge totals for hospitals
-- in the South region?

SELECT
    Rndrng_Prvdr_State_Abrvtn AS State,
    sum(ifNull(Tot_Dschrgs, 0)) AS Total_Discharges
FROM realtime_dw.medicare_events
WHERE StateRegionGroup = 'South'
GROUP BY Rndrng_Prvdr_State_Abrvtn
ORDER BY Total_Discharges DESC;


-- 4. DICE OPERATION
-- Business Question:
-- What are the discharges for hospitals in Georgia
-- within the South region?

SELECT
    Rndrng_Prvdr_Org_Name AS Hospital,
    Rndrng_Prvdr_State_Abrvtn AS State,
    sum(ifNull(Tot_Dschrgs, 0)) AS Total_Discharges
FROM realtime_dw.medicare_events
WHERE
    Rndrng_Prvdr_State_Abrvtn = 'GA'
    AND StateRegionGroup = 'South'
GROUP BY
    Rndrng_Prvdr_Org_Name,
    Rndrng_Prvdr_State_Abrvtn
ORDER BY Total_Discharges DESC;


-- 5. PIVOT OPERATION
-- Business Question:
-- How do state-wise discharge volumes compare
-- across geographical regions?

SELECT
    Rndrng_Prvdr_State_Abrvtn AS State,
    sumIf(ifNull(Tot_Dschrgs, 0), StateRegionGroup = 'Midwest') AS Midwest,
    sumIf(ifNull(Tot_Dschrgs, 0), StateRegionGroup = 'Northeast') AS Northeast,
    sumIf(ifNull(Tot_Dschrgs, 0), StateRegionGroup = 'South') AS South,
    sumIf(ifNull(Tot_Dschrgs, 0), StateRegionGroup = 'West') AS West
FROM realtime_dw.medicare_events
GROUP BY Rndrng_Prvdr_State_Abrvtn
ORDER BY State;


-- ============================================================
-- END OF PART F OLAP OPERATIONS
-- ============================================================
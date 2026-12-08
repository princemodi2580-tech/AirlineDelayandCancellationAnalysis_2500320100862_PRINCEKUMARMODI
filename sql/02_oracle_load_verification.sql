-- ============================================================================
-- Project 17: Airline Delay and Cancellation Analysis
-- Oracle SQL Post-Load Verification & Reconciliation Script
-- ============================================================================

-- 1. Row Count & Integrity Verification Across Fact & Dimension Tables
SELECT 'DIM_AIRLINE' AS table_name, COUNT(*) AS row_count FROM dim_airline
UNION ALL
SELECT 'DIM_AIRPORT', COUNT(*) FROM dim_airport
UNION ALL
SELECT 'DIM_DATE', COUNT(*) FROM dim_date
UNION ALL
SELECT 'DIM_CANCELLATION_REASON', COUNT(*) FROM dim_cancellation_reason
UNION ALL
SELECT 'FACT_FLIGHTS', COUNT(*) FROM fact_flights;

-- 2. Verify Zero Unmatched Foreign Keys & Zero Month-10 Numeric IDs Remaining
SELECT
    COUNT(*) AS total_flights,
    SUM(was_oct_dot_id_repaired) AS oct_dot_ids_repaired,
    SUM(CASE WHEN LENGTH(origin_airport) != 3 OR LENGTH(destination_airport) != 3 THEN 1 ELSE 0 END) AS remaining_non_iata,
    SUM(cancelled) AS total_cancelled,
    SUM(diverted) AS total_diverted,
    SUM(operated_flag) AS total_operated
FROM fact_flights;

-- 3. 3-Airline Reconciliation Check (AA, DL, UA)
SELECT
    f.airline_code,
    a.airline_name,
    COUNT(*) AS scheduled_flights,
    SUM(f.cancelled) AS cancelled_flights,
    ROUND(SUM(f.cancelled) * 100.0 / COUNT(*), 4) AS cancellation_rate_pct,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END), 4) AS avg_arrival_delay_net,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.departure_delay END), 4) AS avg_departure_delay_net,
    ROUND(SUM(f.is_arr_delayed_15) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS dot_delay_rate_pct
FROM fact_flights f
JOIN dim_airline a ON f.airline_code = a.airline_code
WHERE f.airline_code IN ('AA', 'DL', 'UA')
GROUP BY f.airline_code, a.airline_name
ORDER BY f.airline_code;

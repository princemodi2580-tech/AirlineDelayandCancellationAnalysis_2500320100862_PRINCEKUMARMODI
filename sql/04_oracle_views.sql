-- ============================================================================
-- Project 17: Airline Delay and Cancellation Analysis
-- Oracle SQL BI-Ready Views for Power BI Consumption
-- ============================================================================

CREATE OR REPLACE VIEW vw_airline_kpi_summary AS
SELECT
    f.airline_code,
    a.airline_name,
    a.airline_short,
    COUNT(*) AS total_flights,
    SUM(f.operated_flag) AS operated_flights,
    SUM(f.cancelled) AS cancelled_flights,
    SUM(f.diverted) AS diverted_flights,
    ROUND(SUM(f.cancelled) * 100.0 / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.departure_delay END), 2) AS avg_dep_delay_net,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END), 2) AS avg_arr_delay_net,
    ROUND(AVG(CASE WHEN f.is_arr_delayed_15 = 1 THEN f.arrival_delay END), 2) AS avg_delay_when_delayed_15,
    ROUND(SUM(f.is_arr_delayed_15) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS dot_delay_rate_pct,
    ROUND(SUM(CASE WHEN f.operated_flag = 1 AND f.arrival_delay < 15 THEN 1 ELSE 0 END) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS on_time_rate_pct
FROM fact_flights f
JOIN dim_airline a ON f.airline_code = a.airline_code
GROUP BY f.airline_code, a.airline_name, a.airline_short;

CREATE OR REPLACE VIEW vw_airport_performance AS
SELECT
    f.origin_airport AS airport_code,
    ap.airport_name,
    ap.city,
    ap.state,
    ap.latitude,
    ap.longitude,
    COUNT(*) AS total_departures,
    SUM(f.operated_flag) AS operated_departures,
    SUM(f.cancelled) AS cancelled_departures,
    ROUND(SUM(f.cancelled) * 100.0 / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.departure_delay END), 2) AS avg_dep_delay_net,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END), 2) AS avg_arr_delay_net,
    ROUND(SUM(f.is_dep_delayed_15) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS dep_delay_15_pct
FROM fact_flights f
JOIN dim_airport ap ON f.origin_airport = ap.airport_code
GROUP BY f.origin_airport, ap.airport_name, ap.city, ap.state, ap.latitude, ap.longitude;

CREATE OR REPLACE VIEW vw_monthly_trend AS
SELECT
    d.year,
    d.month,
    d.month_name,
    d.season,
    COUNT(*) AS total_flights,
    SUM(f.operated_flag) AS operated_flights,
    SUM(f.cancelled) AS cancelled_flights,
    ROUND(SUM(f.cancelled) * 100.0 / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.departure_delay END), 2) AS avg_dep_delay_net,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END), 2) AS avg_arr_delay_net,
    ROUND(SUM(f.is_arr_delayed_15) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS dot_delay_rate_pct
FROM fact_flights f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year, d.month, d.month_name, d.season;

CREATE OR REPLACE VIEW vw_top_worst_routes AS
SELECT
    f.route_code,
    f.origin_airport,
    ao.city || ', ' || ao.state AS origin_city_state,
    f.destination_airport,
    ad.city || ', ' || ad.state AS dest_city_state,
    COUNT(*) AS total_flights,
    SUM(f.operated_flag) AS operated_flights,
    SUM(f.cancelled) AS cancelled_flights,
    ROUND(AVG(f.distance), 0) AS avg_distance_miles,
    ROUND(SUM(f.cancelled) * 100.0 / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END), 2) AS avg_arr_delay_net,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.departure_delay END), 2) AS avg_dep_delay_net,
    ROUND(SUM(f.is_arr_delayed_15) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS dot_delay_rate_pct
FROM fact_flights f
JOIN dim_airport ao ON f.origin_airport = ao.airport_code
JOIN dim_airport ad ON f.destination_airport = ad.airport_code
GROUP BY f.route_code, f.origin_airport, ao.city, ao.state, f.destination_airport, ad.city, ad.state
HAVING COUNT(*) >= 1000;

CREATE OR REPLACE VIEW vw_delay_cause_attribution AS
SELECT
    f.month,
    d.month_name,
    f.airline_code,
    a.airline_short,
    SUM(f.is_arr_delayed_15) AS delayed_15_flights,
    ROUND(SUM(f.late_aircraft_delay), 0) AS late_aircraft_min,
    ROUND(SUM(f.airline_delay), 0)       AS airline_min,
    ROUND(SUM(f.air_system_delay), 0)    AS nas_min,
    ROUND(SUM(f.weather_delay), 0)       AS weather_min,
    ROUND(SUM(f.security_delay), 0)      AS security_min
FROM fact_flights f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_airline a ON f.airline_code = a.airline_code
WHERE f.is_arr_delayed_15 = 1
GROUP BY f.month, d.month_name, f.airline_code, a.airline_short;

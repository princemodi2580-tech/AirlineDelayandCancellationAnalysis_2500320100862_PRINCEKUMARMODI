-- ============================================================================
-- Project 17: Airline Delay and Cancellation Analysis
-- Oracle SQL Core Analytical Queries (Aggregations, Routes, Edge Cases)
-- ============================================================================

-- Q1. Airline Delay & Cancellation Scorecard (All 14 US Carriers)
SELECT
    f.airline_code,
    a.airline_short,
    COUNT(*) AS total_flights,
    SUM(f.operated_flag) AS operated_flights,
    SUM(f.cancelled) AS cancelled_flights,
    ROUND(SUM(f.cancelled) * 100.0 / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.departure_delay END), 2) AS avg_dep_delay_net,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END), 2) AS avg_arr_delay_net,
    ROUND(AVG(CASE WHEN f.is_arr_delayed_15 = 1 THEN f.arrival_delay END), 2) AS avg_delay_when_delayed_15,
    ROUND(SUM(f.is_arr_delayed_15) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS dot_delay_rate_pct,
    ROUND(SUM(CASE WHEN f.operated_flag = 1 AND f.arrival_delay < 15 THEN 1 ELSE 0 END) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS on_time_rate_pct,
    RANK() OVER (ORDER BY AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END) DESC) AS worst_delay_rank
FROM fact_flights f
JOIN dim_airline a ON f.airline_code = a.airline_code
GROUP BY f.airline_code, a.airline_short
ORDER BY avg_arr_delay_net DESC;

-- Q2. Monthly Delay & Cancellation Seasonality (Jan - Dec 2015)
SELECT
    d.month,
    d.month_name,
    d.season,
    COUNT(*) AS total_flights,
    SUM(f.cancelled) AS cancelled_flights,
    ROUND(SUM(f.cancelled) * 100.0 / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.departure_delay END), 2) AS avg_dep_delay_net,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END), 2) AS avg_arr_delay_net,
    ROUND(SUM(f.is_arr_delayed_15) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS dot_delay_rate_pct
FROM fact_flights f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.month, d.month_name, d.season
ORDER BY d.month;

-- Q3. Top 25 Origin Airports by Volume & Delay Profile
SELECT
    f.origin_airport,
    ap.airport_name,
    ap.city,
    ap.state,
    COUNT(*) AS total_departures,
    SUM(f.cancelled) AS cancelled_departures,
    ROUND(SUM(f.cancelled) * 100.0 / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.departure_delay END), 2) AS avg_dep_delay_net,
    ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END), 2) AS avg_arr_delay_net,
    ROUND(SUM(f.is_dep_delayed_15) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS dep_delay_15_pct
FROM fact_flights f
JOIN dim_airport ap ON f.origin_airport = ap.airport_code
GROUP BY f.origin_airport, ap.airport_name, ap.city, ap.state
ORDER BY total_departures DESC
FETCH FIRST 25 ROWS ONLY;

-- Q4. Top 5 Worst Routes (Minimum 1,000 Annual Scheduled Flights for Statistical Reliability)
SELECT
    route_code,
    origin_airport,
    orig_city || ', ' || orig_state AS origin_city_state,
    destination_airport,
    dest_city || ', ' || dest_state AS dest_city_state,
    total_flights,
    cancelled_flights,
    cancellation_rate_pct,
    avg_arr_delay_net,
    avg_dep_delay_net,
    dot_delay_rate_pct
FROM (
    SELECT
        f.route_code,
        f.origin_airport,
        ao.city AS orig_city,
        ao.state AS orig_state,
        f.destination_airport,
        ad.city AS dest_city,
        ad.state AS dest_state,
        COUNT(*) AS total_flights,
        SUM(f.cancelled) AS cancelled_flights,
        ROUND(SUM(f.cancelled) * 100.0 / COUNT(*), 2) AS cancellation_rate_pct,
        ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END), 2) AS avg_arr_delay_net,
        ROUND(AVG(CASE WHEN f.operated_flag = 1 THEN f.departure_delay END), 2) AS avg_dep_delay_net,
        ROUND(SUM(f.is_arr_delayed_15) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS dot_delay_rate_pct
    FROM fact_flights f
    JOIN dim_airport ao ON f.origin_airport = ao.airport_code
    JOIN dim_airport ad ON f.destination_airport = ad.airport_code
    GROUP BY f.route_code, f.origin_airport, ao.city, ao.state, f.destination_airport, ad.city, ad.state
    HAVING COUNT(*) >= 1000
)
ORDER BY avg_arr_delay_net DESC
FETCH FIRST 5 ROWS ONLY;

-- Q5. Delay Attribution Breakdown (Minutes & Share Across BTS Delay Causes)
SELECT
    COUNT(*) AS delayed_15_flights,
    ROUND(SUM(late_aircraft_delay), 0) AS total_late_aircraft_min,
    ROUND(SUM(airline_delay), 0)       AS total_airline_min,
    ROUND(SUM(air_system_delay), 0)    AS total_nas_min,
    ROUND(SUM(weather_delay), 0)       AS total_weather_min,
    ROUND(SUM(security_delay), 0)      AS total_security_min,
    ROUND(SUM(late_aircraft_delay) * 100.0 / NULLIF(SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 0), 2) AS pct_late_aircraft,
    ROUND(SUM(airline_delay) * 100.0 / NULLIF(SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 0), 2) AS pct_airline,
    ROUND(SUM(air_system_delay) * 100.0 / NULLIF(SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 0), 2) AS pct_nas,
    ROUND(SUM(weather_delay) * 100.0 / NULLIF(SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 0), 2) AS pct_weather,
    ROUND(SUM(security_delay) * 100.0 / NULLIF(SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 0), 2) AS pct_security
FROM fact_flights
WHERE is_arr_delayed_15 = 1;

-- Q6. Cancellation Reason Breakdown
SELECT
    f.cancellation_code,
    c.cancellation_description,
    COUNT(*) AS cancelled_flights,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS share_of_cancellations_pct
FROM fact_flights f
JOIN dim_cancellation_reason c ON f.cancellation_code = c.cancellation_code
WHERE f.cancelled = 1
GROUP BY f.cancellation_code, c.cancellation_description
ORDER BY cancelled_flights DESC;

-- Q7. Key Test Cases Validation: Overnight Flights & Early/Negative Delays
SELECT
    is_overnight_actual,
    COUNT(*) AS operated_flights,
    ROUND(AVG(arrival_delay), 2) AS avg_arr_delay_net,
    ROUND(AVG(clock_span_min), 2) AS avg_clock_span_min,
    ROUND(SUM(is_arr_delayed_15) * 100.0 / COUNT(*), 2) AS dot_delay_rate_pct,
    ROUND(SUM(is_early_arrival) * 100.0 / COUNT(*), 2) AS early_arrival_pct
FROM fact_flights
WHERE operated_flag = 1
GROUP BY is_overnight_actual
ORDER BY is_overnight_actual;

-- Q8. Departure Hour x Day-of-Week Delay Cascade Matrix
SELECT
    sched_dep_hour,
    day_of_week,
    COUNT(*) AS total_flights,
    ROUND(AVG(CASE WHEN operated_flag = 1 THEN arrival_delay END), 2) AS avg_arr_delay_net,
    ROUND(SUM(is_arr_delayed_15) * 100.0 / NULLIF(SUM(operated_flag), 0), 2) AS dot_delay_rate_pct
FROM fact_flights
GROUP BY sched_dep_hour, day_of_week
ORDER BY sched_dep_hour, day_of_week;

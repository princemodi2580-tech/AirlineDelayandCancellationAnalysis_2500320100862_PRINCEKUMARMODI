-- ============================================================================
-- Project 17: Airline Delay and Cancellation Analysis
-- Oracle SQL*Loader Control Script & Verification Load Checks
-- ============================================================================
-- Run dimensions first via SQL*Loader (sqlldr userid=user/pass@db control=...):
--   1. dim_airlines.csv      -> DIM_AIRLINE
--   2. dim_airports.csv      -> DIM_AIRPORT
--   3. dim_date.csv          -> DIM_DATE
--   4. dim_cancellation.csv  -> DIM_CANCELLATION_REASON
--   5. flights_clean.csv     -> FACT_FLIGHTS (DIRECT=TRUE for 5.82M rows)
-- ============================================================================

OPTIONS (DIRECT=TRUE, ERRORS=50, SKIP=1, ROWS=50000)
LOAD DATA
INFILE '../data/processed/flights_clean.csv'
INTO TABLE fact_flights
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    flight_id,
    year,
    month,
    day,
    day_of_week,
    date_key,
    flight_date              FILLER,
    airline_code,
    flight_number,
    tail_number,
    origin_airport,
    destination_airport,
    route_code,
    was_oct_dot_id_repaired,
    scheduled_departure_hhmm,
    departure_time_hhmm,
    scheduled_arrival_hhmm,
    arrival_time_hhmm,
    sched_dep_min,
    dep_min,
    sched_arr_min,
    arr_min,
    sched_dep_hour,
    departure_delay,
    arrival_delay,
    taxi_out,
    taxi_in,
    scheduled_time,
    elapsed_time,
    air_time,
    distance,
    cancelled,
    diverted,
    operated_flag,
    cancellation_code,
    flight_status,
    arr_delay_pos,
    dep_delay_pos,
    is_arr_delayed_15,
    is_dep_delayed_15,
    is_early_arrival,
    is_early_departure,
    air_system_delay,
    security_delay,
    airline_delay,
    late_aircraft_delay,
    weather_delay,
    is_overnight_scheduled,
    is_overnight_actual,
    clock_span_min,
    dep_time_block,
    delay_bucket
)

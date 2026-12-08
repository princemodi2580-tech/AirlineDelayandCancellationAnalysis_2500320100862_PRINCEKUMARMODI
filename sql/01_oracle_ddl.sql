-- ============================================================================
-- Project 17: Airline Delay and Cancellation Analysis
-- Oracle SQL Star-Schema DDL (Oracle 19c / 21c / 23ai Compatible)
-- ============================================================================

-- Drop existing tables safely (if re-running)
BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN ('FACT_FLIGHTS','DIM_AIRLINE','DIM_AIRPORT','DIM_DATE','DIM_CANCELLATION_REASON')
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- 1. Dimension: Airlines
CREATE TABLE dim_airline (
    airline_code        VARCHAR2(5)    CONSTRAINT pk_dim_airline PRIMARY KEY,
    airline_name        VARCHAR2(120)  NOT NULL,
    airline_short       VARCHAR2(80)   NOT NULL
);

-- 2. Dimension: Airports
CREATE TABLE dim_airport (
    airport_code        VARCHAR2(5)    CONSTRAINT pk_dim_airport PRIMARY KEY,
    airport_name        VARCHAR2(150)  NOT NULL,
    city                VARCHAR2(80)   NOT NULL,
    state               VARCHAR2(10)   NOT NULL,
    country             VARCHAR2(10)   DEFAULT 'USA' NOT NULL,
    latitude            NUMBER(10, 6),
    longitude           NUMBER(10, 6)
);

-- 3. Dimension: Calendar Date
CREATE TABLE dim_date (
    date_key            NUMBER(8)      CONSTRAINT pk_dim_date PRIMARY KEY,
    flight_date         DATE           NOT NULL,
    year                NUMBER(4)      NOT NULL,
    month               NUMBER(2)      NOT NULL,
    month_name          VARCHAR2(10)   NOT NULL,
    month_full          VARCHAR2(20)   NOT NULL,
    quarter             VARCHAR2(4)    NOT NULL,
    day_of_month        NUMBER(2)      NOT NULL,
    day_of_week         NUMBER(1)      NOT NULL,
    day_name            VARCHAR2(10)   NOT NULL,
    is_weekend          NUMBER(1)      DEFAULT 0 NOT NULL,
    season              VARCHAR2(15)   NOT NULL
);

-- 4. Dimension: Cancellation Reason
CREATE TABLE dim_cancellation_reason (
    cancellation_code        VARCHAR2(5)   CONSTRAINT pk_dim_cancel PRIMARY KEY,
    cancellation_description VARCHAR2(60)  NOT NULL
);

-- 5. Fact Table: Flights (5,819,079 US Scheduled Flights, 2015)
CREATE TABLE fact_flights (
    flight_id                NUMBER(12)    CONSTRAINT pk_fact_flights PRIMARY KEY,
    date_key                 NUMBER(8)     NOT NULL CONSTRAINT fk_flights_date REFERENCES dim_date(date_key),
    airline_code             VARCHAR2(5)   NOT NULL CONSTRAINT fk_flights_airline REFERENCES dim_airline(airline_code),
    origin_airport           VARCHAR2(5)   NOT NULL CONSTRAINT fk_flights_origin REFERENCES dim_airport(airport_code),
    destination_airport      VARCHAR2(5)   NOT NULL CONSTRAINT fk_flights_dest REFERENCES dim_airport(airport_code),
    cancellation_code        VARCHAR2(5)   DEFAULT 'N/A' NOT NULL CONSTRAINT fk_flights_cancel REFERENCES dim_cancellation_reason(cancellation_code),
    year                     NUMBER(4)     NOT NULL,
    month                    NUMBER(2)     NOT NULL,
    day                      NUMBER(2)     NOT NULL,
    day_of_week              NUMBER(1)     NOT NULL,
    flight_number            NUMBER(6)     NOT NULL,
    tail_number              VARCHAR2(12),
    route_code               VARCHAR2(12)  NOT NULL,
    scheduled_departure_hhmm VARCHAR2(4)   NOT NULL,
    departure_time_hhmm      VARCHAR2(4),
    scheduled_arrival_hhmm   VARCHAR2(4)   NOT NULL,
    arrival_time_hhmm        VARCHAR2(4),
    sched_dep_min            NUMBER(4)     NOT NULL,
    dep_min                  NUMBER(4),
    sched_arr_min            NUMBER(4)     NOT NULL,
    arr_min                  NUMBER(4),
    sched_dep_hour           NUMBER(2)     NOT NULL,
    dep_time_block           VARCHAR2(30)  NOT NULL,
    departure_delay          NUMBER(8, 2),
    arrival_delay            NUMBER(8, 2),
    arr_delay_pos            NUMBER(8, 2),
    dep_delay_pos            NUMBER(8, 2),
    taxi_out                 NUMBER(6, 2),
    taxi_in                  NUMBER(6, 2),
    scheduled_time           NUMBER(6, 2),
    elapsed_time             NUMBER(6, 2),
    air_time                 NUMBER(6, 2),
    clock_span_min           NUMBER(6, 2),
    distance                 NUMBER(6)     NOT NULL,
    cancelled                NUMBER(1)     NOT NULL,
    diverted                 NUMBER(1)     NOT NULL,
    operated_flag            NUMBER(1)     NOT NULL,
    flight_status            VARCHAR2(15)  NOT NULL,
    is_arr_delayed_15        NUMBER(1)     NOT NULL,
    is_dep_delayed_15        NUMBER(1)     NOT NULL,
    is_early_arrival         NUMBER(1)     NOT NULL,
    is_early_departure       NUMBER(1)     NOT NULL,
    is_overnight_scheduled   NUMBER(1)     NOT NULL,
    is_overnight_actual      NUMBER(1)     NOT NULL,
    was_oct_dot_id_repaired  NUMBER(1)     NOT NULL,
    delay_bucket             VARCHAR2(25)  NOT NULL,
    air_system_delay         NUMBER(8, 2)  DEFAULT 0 NOT NULL,
    security_delay           NUMBER(8, 2)  DEFAULT 0 NOT NULL,
    airline_delay            NUMBER(8, 2)  DEFAULT 0 NOT NULL,
    late_aircraft_delay      NUMBER(8, 2)  DEFAULT 0 NOT NULL,
    weather_delay            NUMBER(8, 2)  DEFAULT 0 NOT NULL
);

-- Performance Indexes for Star-Schema Slicing & Power BI DirectQuery
CREATE INDEX idx_fact_airline     ON fact_flights (airline_code);
CREATE INDEX idx_fact_origin      ON fact_flights (origin_airport);
CREATE INDEX idx_fact_dest        ON fact_flights (destination_airport);
CREATE INDEX idx_fact_month       ON fact_flights (month);
CREATE INDEX idx_fact_route       ON fact_flights (route_code);
CREATE INDEX idx_fact_date_status ON fact_flights (date_key, flight_status);

"""Project 17: Airline Delay and Cancellation Analysis
Step 3: Build Star-Schema SQL Warehouse (DuckDB), Execute Core Analytical Queries,
Reconcile Python vs SQL Metrics, and Export Analytical Output Tables.
"""

from __future__ import annotations

import time
from pathlib import Path
import duckdb
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
TABLES_DIR = ROOT / "outputs" / "tables"
DB_PATH = PROC_DIR / "airline_delays.duckdb"


def main() -> None:
    t0 = time.time()
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = duckdb.connect(str(DB_PATH))
    log_lines: list[str] = []

    def log(msg: str) -> None:
        print(msg)
        log_lines.append(msg)

    # 1. Load Star Schema Tables
    con.execute(f"CREATE TABLE dim_airline AS SELECT * FROM read_csv_auto('{(PROC_DIR / 'dim_airlines.csv').as_posix()}', header=true)")
    con.execute(f"CREATE TABLE dim_airport AS SELECT * FROM read_csv_auto('{(PROC_DIR / 'dim_airports.csv').as_posix()}', header=true)")
    con.execute(f"CREATE TABLE dim_date AS SELECT * FROM read_csv_auto('{(PROC_DIR / 'dim_date.csv').as_posix()}', header=true)")
    con.execute(f"CREATE TABLE dim_cancellation_reason AS SELECT * FROM read_csv_auto('{(PROC_DIR / 'dim_cancellation.csv').as_posix()}', header=true)")
    con.execute(f"CREATE TABLE fact_flights AS SELECT * FROM read_parquet('{(PROC_DIR / 'flights_clean.parquet').as_posix()}')")

    # 2. Create BI Views (mirroring sql/04_oracle_views.sql)
    con.execute("""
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
        ROUND(SUM(CASE WHEN f.operated_flag = 1 AND f.arrival_delay < 15 THEN 1 ELSE 0 END) * 100.0 / NULLIF(SUM(f.operated_flag), 0), 2) AS on_time_rate_pct,
        RANK() OVER (ORDER BY AVG(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay END) DESC) AS worst_delay_rank
    FROM fact_flights f
    JOIN dim_airline a ON f.airline_code = a.airline_code
    GROUP BY f.airline_code, a.airline_name, a.airline_short;
    """)

    con.execute("""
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
    """)

    con.execute("""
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
    """)

    con.execute("""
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
    """)

    # 3. Execute Queries & Export Tables
    row_counts = con.execute("""
        SELECT 'DIM_AIRLINE' AS table_name, COUNT(*) AS row_count FROM dim_airline
        UNION ALL SELECT 'DIM_AIRPORT', COUNT(*) FROM dim_airport
        UNION ALL SELECT 'DIM_DATE', COUNT(*) FROM dim_date
        UNION ALL SELECT 'DIM_CANCELLATION_REASON', COUNT(*) FROM dim_cancellation_reason
        UNION ALL SELECT 'FACT_FLIGHTS', COUNT(*) FROM fact_flights
    """).df()
    row_counts.to_csv(TABLES_DIR / "sql_table_row_counts.csv", index=False)
    log("=== STAR SCHEMA TABLE ROW COUNTS ===")
    log(row_counts.to_string(index=False))

    airline_kpis = con.execute("SELECT * FROM vw_airline_kpi_summary ORDER BY avg_arr_delay_net DESC").df()
    airline_kpis.to_csv(TABLES_DIR / "sql_airline_kpis.csv", index=False)
    log("\n=== Q1: AIRLINE DELAY & CANCELLATION SCORECARD ===")
    log(airline_kpis.to_string(index=False))

    monthly_trend = con.execute("SELECT * FROM vw_monthly_trend ORDER BY month").df()
    monthly_trend.to_csv(TABLES_DIR / "sql_monthly_trend.csv", index=False)
    log("\n=== Q2: MONTHLY DELAY & CANCELLATION SEASONALITY ===")
    log(monthly_trend.to_string(index=False))

    airport_perf = con.execute("SELECT * FROM vw_airport_performance ORDER BY total_departures DESC").df()
    airport_perf.to_csv(TABLES_DIR / "sql_airport_performance.csv", index=False)
    log("\n=== Q3: TOP 15 BUSIEST ORIGIN AIRPORTS ===")
    log(airport_perf.head(15)[["airport_code", "city", "state", "total_departures", "cancellation_rate_pct", "avg_dep_delay_net", "avg_arr_delay_net", "dep_delay_15_pct"]].to_string(index=False))

    top15_routes = con.execute("SELECT * FROM vw_top_worst_routes ORDER BY avg_arr_delay_net DESC LIMIT 15").df()
    top15_routes.to_csv(TABLES_DIR / "sql_top15_worst_routes.csv", index=False)
    top5_routes = top15_routes.head(5).copy()
    top5_routes.to_csv(TABLES_DIR / "sql_top5_worst_routes.csv", index=False)
    log("\n=== Q4: TOP 5 WORST ROUTES (>= 1,000 FLIGHTS/YEAR) ===")
    log(top5_routes[["route_code", "origin_city_state", "dest_city_state", "total_flights", "cancellation_rate_pct", "avg_arr_delay_net", "dot_delay_rate_pct"]].to_string(index=False))

    delay_causes_summary = con.execute("""
        SELECT
            COUNT(*) AS delayed_15_flights,
            ROUND(SUM(late_aircraft_delay), 0) AS total_late_aircraft_min,
            ROUND(SUM(airline_delay), 0)       AS total_airline_min,
            ROUND(SUM(air_system_delay), 0)    AS total_nas_min,
            ROUND(SUM(weather_delay), 0)       AS total_weather_min,
            ROUND(SUM(security_delay), 0)      AS total_security_min,
            ROUND(SUM(late_aircraft_delay) * 100.0 / SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 2) AS pct_late_aircraft,
            ROUND(SUM(airline_delay) * 100.0 / SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 2) AS pct_airline,
            ROUND(SUM(air_system_delay) * 100.0 / SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 2) AS pct_nas,
            ROUND(SUM(weather_delay) * 100.0 / SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 2) AS pct_weather,
            ROUND(SUM(security_delay) * 100.0 / SUM(late_aircraft_delay + airline_delay + air_system_delay + weather_delay + security_delay), 2) AS pct_security
        FROM fact_flights
        WHERE is_arr_delayed_15 = 1
    """).df()
    delay_causes_summary.to_csv(TABLES_DIR / "sql_delay_causes_summary.csv", index=False)

    delay_causes_airline = con.execute("""
        SELECT
            f.airline_code,
            a.airline_short,
            SUM(f.is_arr_delayed_15) AS delayed_15_flights,
            ROUND(SUM(f.late_aircraft_delay) / 60.0, 1) AS late_aircraft_hrs,
            ROUND(SUM(f.airline_delay) / 60.0, 1)       AS airline_hrs,
            ROUND(SUM(f.air_system_delay) / 60.0, 1)    AS nas_hrs,
            ROUND(SUM(f.weather_delay) / 60.0, 1)       AS weather_hrs,
            ROUND(SUM(f.security_delay) / 60.0, 1)      AS security_hrs
        FROM fact_flights f
        JOIN dim_airline a ON f.airline_code = a.airline_code
        WHERE f.is_arr_delayed_15 = 1
        GROUP BY f.airline_code, a.airline_short
        ORDER BY delayed_15_flights DESC
    """).df()
    delay_causes_airline.to_csv(TABLES_DIR / "sql_delay_causes_by_airline.csv", index=False)

    delay_causes_month = con.execute("""
        SELECT
            f.month,
            d.month_name,
            SUM(f.is_arr_delayed_15) AS delayed_15_flights,
            ROUND(SUM(f.late_aircraft_delay) / 60.0, 1) AS late_aircraft_hrs,
            ROUND(SUM(f.airline_delay) / 60.0, 1)       AS airline_hrs,
            ROUND(SUM(f.air_system_delay) / 60.0, 1)    AS nas_hrs,
            ROUND(SUM(f.weather_delay) / 60.0, 1)       AS weather_hrs,
            ROUND(SUM(f.security_delay) / 60.0, 1)      AS security_hrs
        FROM fact_flights f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.is_arr_delayed_15 = 1
        GROUP BY f.month, d.month_name
        ORDER BY f.month
    """).df()
    delay_causes_month.to_csv(TABLES_DIR / "sql_delay_causes_by_month.csv", index=False)

    cancel_reasons = con.execute("""
        SELECT
            f.cancellation_code,
            c.cancellation_description,
            COUNT(*) AS cancelled_flights,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS share_pct
        FROM fact_flights f
        JOIN dim_cancellation_reason c ON f.cancellation_code = c.cancellation_code
        WHERE f.cancelled = 1
        GROUP BY f.cancellation_code, c.cancellation_description
        ORDER BY cancelled_flights DESC
    """).df()
    cancel_reasons.to_csv(TABLES_DIR / "sql_cancellation_reasons.csv", index=False)
    log("\n=== Q6: CANCELLATION REASON BREAKDOWN ===")
    log(cancel_reasons.to_string(index=False))

    overnight_val = con.execute("""
        SELECT
            is_overnight_actual,
            CASE WHEN is_overnight_actual = 1 THEN 'Overnight (Cross-Midnight)' ELSE 'Same-Day Arrival' END AS flight_category,
            COUNT(*) AS operated_flights,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS share_pct,
            ROUND(AVG(arrival_delay), 2) AS avg_arr_delay_net,
            ROUND(AVG(departure_delay), 2) AS avg_dep_delay_net,
            ROUND(AVG(clock_span_min), 1) AS avg_clock_span_min,
            ROUND(SUM(is_arr_delayed_15) * 100.0 / COUNT(*), 2) AS dot_delay_rate_pct,
            ROUND(SUM(is_early_arrival) * 100.0 / COUNT(*), 2) AS early_arrival_pct
        FROM fact_flights
        WHERE operated_flag = 1
        GROUP BY is_overnight_actual
        ORDER BY is_overnight_actual
    """).df()
    overnight_val.to_csv(TABLES_DIR / "sql_overnight_validation.csv", index=False)
    log("\n=== Q7: OVERNIGHT VS SAME-DAY FLIGHT PROFILE ===")
    log(overnight_val.to_string(index=False))

    hour_dow = con.execute("""
        SELECT
            sched_dep_hour,
            day_of_week,
            COUNT(*) AS total_flights,
            ROUND(AVG(CASE WHEN operated_flag = 1 THEN arrival_delay END), 2) AS avg_arr_delay_net,
            ROUND(SUM(is_arr_delayed_15) * 100.0 / NULLIF(SUM(operated_flag), 0), 2) AS dot_delay_rate_pct
        FROM fact_flights
        GROUP BY sched_dep_hour, day_of_week
        ORDER BY sched_dep_hour, day_of_week
    """).df()
    hour_dow.to_csv(TABLES_DIR / "sql_hour_dow_matrix.csv", index=False)

    delay_buckets = con.execute("""
        SELECT
            delay_bucket,
            COUNT(*) AS flight_count,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS share_pct
        FROM fact_flights
        GROUP BY delay_bucket
        ORDER BY flight_count DESC
    """).df()
    delay_buckets.to_csv(TABLES_DIR / "sql_delay_bucket_distribution.csv", index=False)

    # 4. Cross-Tool Reconciliation: Independent Python Pandas vs DuckDB SQL
    pdf_df = pd.read_parquet(
        PROC_DIR / "flights_clean.parquet",
        columns=["airline_code", "month", "operated_flag", "cancelled", "arrival_delay", "departure_delay", "is_arr_delayed_15"],
    )
    py_three = (
        pdf_df[pdf_df["airline_code"].isin(["AA", "DL", "UA"])]
        .groupby("airline_code")
        .agg(
            py_flights=("cancelled", "count"),
            py_cancelled=("cancelled", "sum"),
            py_avg_arr_delay=("arrival_delay", lambda s: s[pdf_df.loc[s.index, "operated_flag"] == 1].mean()),
        )
        .reset_index()
    )
    sql_three = con.execute("""
        SELECT
            airline_code,
            COUNT(*) AS sql_flights,
            SUM(cancelled) AS sql_cancelled,
            AVG(CASE WHEN operated_flag = 1 THEN arrival_delay END) AS sql_avg_arr_delay
        FROM fact_flights
        WHERE airline_code IN ('AA', 'DL', 'UA')
        GROUP BY airline_code
        ORDER BY airline_code
    """).df()
    recon = py_three.merge(sql_three, on="airline_code")
    recon["flight_diff"] = (recon["py_flights"] - recon["sql_flights"]).abs()
    recon["cancel_diff"] = (recon["py_cancelled"] - recon["sql_cancelled"]).abs()
    recon["delay_diff"] = (recon["py_avg_arr_delay"] - recon["sql_avg_arr_delay"]).abs().round(8)
    recon.to_csv(TABLES_DIR / "cross_tool_reconciliation.csv", index=False)
    log("\n=== CROSS-TOOL RECONCILIATION (PYTHON PANDAS VS SQL) ===")
    log(recon.to_string(index=False))

    log(f"\nSQL analytics suite completed in {time.time() - t0:.2f}s.")
    with open(TABLES_DIR / "sql_execution_log.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")


if __name__ == "__main__":
    main()

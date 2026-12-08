"""Project 17: Automated Verification Suite (pytest)
Covers all required test cases and measurable acceptance criteria:
  1. Cancelled flights with NULL departure/arrival times
  2. Negative delays (early departures/arrivals)
  3. Overnight flights & '2400' midnight wraparound
  4. October 2015 numeric DOT Airport IDs resolved 100% to IATA codes
  5. Cross-tool reconciliation (Raw vs Python vs SQL) & 3-airline exact match
  6. Airline, airport, monthly metrics & Top 5 worst routes availability
"""

from __future__ import annotations

import json
from pathlib import Path
import duckdb
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
TABLES_DIR = ROOT / "outputs" / "tables"
DB_PATH = PROC_DIR / "airline_delays.duckdb"


def test_row_count_integrity_and_no_dropped_records() -> None:
    with open(TABLES_DIR / "data_quality_report.json", encoding="utf-8") as f:
        dq = json.load(f)
    assert dq["raw_audit"]["total_raw_rows"] == 5_819_079
    assert dq["clean_audit"]["clean_total_rows"] == 5_819_079
    assert dq["raw_audit"]["duplicate_schedule_keys"] == 0
    assert dq["clean_audit"]["remaining_non_iata"] == 0
    assert dq["clean_audit"]["unmatched_airport_dim_keys"] == 0


def test_october_airport_mapping_completeness() -> None:
    mapping = pd.read_csv(PROC_DIR / "airport_id_mapping.csv", dtype=str)
    assert len(mapping) == 307
    assert mapping["iata_code"].isna().sum() == 0
    lookup = dict(zip(mapping["dot_id"], mapping["iata_code"]))
    assert lookup["10397"] == "ATL"
    assert lookup["13930"] == "ORD"
    assert lookup["11298"] == "DFW"
    assert lookup["10333"] == "APN"


def test_cancelled_flights_with_no_times() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    res = con.execute(
        """
        SELECT
            COUNT(*) AS cancelled_cnt,
            SUM(CASE WHEN departure_time_hhmm IS NULL AND arrival_time_hhmm IS NULL THEN 1 ELSE 0 END) AS no_times_cnt,
            SUM(operated_flag) AS operated_cnt,
            SUM(is_arr_delayed_15) AS delayed15_cnt,
            COUNT(arrival_delay) AS non_null_arr_delay
        FROM fact_flights
        WHERE cancelled = 1
        """
    ).fetchone()
    assert res[0] == 89_884
    assert res[1] == 86_153
    assert res[2] == 0
    assert res[3] == 0
    assert res[4] == 0


def test_negative_delays_preserved_and_flagged() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    res = con.execute(
        """
        SELECT
            COUNT(*) AS early_arr_cnt,
            MIN(arrival_delay) AS min_arr_delay,
            MAX(arr_delay_pos) AS max_pos_when_early,
            SUM(is_arr_delayed_15) AS flagged_delayed15_when_early
        FROM fact_flights
        WHERE operated_flag = 1 AND arrival_delay < 0
        """
    ).fetchone()
    assert res[0] > 3_400_000
    assert res[1] == -87.0
    assert res[2] == 0.0
    assert res[3] == 0


def test_overnight_flights_and_2400_wraparound() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    res = con.execute(
        """
        SELECT
            COUNT(*) AS overnight_cnt,
            MIN(clock_span_min) AS min_clock_span,
            MAX(clock_span_min) AS max_clock_span,
            SUM(CASE WHEN arrival_time_hhmm = '2400' AND arr_min != 1440 THEN 1 ELSE 0 END) AS bad_2400
        FROM fact_flights
        WHERE operated_flag = 1 AND is_overnight_actual = 1
        """
    ).fetchone()
    assert res[0] == 230_857
    assert res[1] > 0
    assert res[2] < 1440
    assert res[3] == 0


def test_three_airline_reconciliation_python_vs_sql() -> None:
    recon = pd.read_csv(TABLES_DIR / "cross_tool_reconciliation.csv")
    assert set(recon["airline_code"]) == {"AA", "DL", "UA"}
    assert (recon["flight_diff"] == 0).all()
    assert (recon["cancel_diff"] == 0).all()
    assert (recon["delay_diff"] < 1e-6).all()


def test_acceptance_criteria_outputs_present() -> None:
    airlines = pd.read_csv(TABLES_DIR / "sql_airline_kpis.csv")
    monthly = pd.read_csv(TABLES_DIR / "sql_monthly_trend.csv")
    airports = pd.read_csv(TABLES_DIR / "sql_airport_performance.csv")
    top5 = pd.read_csv(TABLES_DIR / "sql_top5_worst_routes.csv")
    assert len(airlines) == 14
    assert len(monthly) == 12
    assert len(airports) == 322
    assert len(top5) == 5
    assert (top5["total_flights"] >= 1000).all()
    assert top5["avg_arr_delay_net"].is_monotonic_decreasing

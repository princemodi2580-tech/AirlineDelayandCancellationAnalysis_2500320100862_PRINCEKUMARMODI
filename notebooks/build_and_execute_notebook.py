"""Create and execute Project17_Airline_Delay_Analysis.ipynb cleanly."""

from __future__ import annotations

from pathlib import Path
import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor


ROOT = Path(__file__).resolve().parents[1]
NB_PATH = ROOT / "notebooks" / "Project17_Airline_Delay_Analysis.ipynb"


def main() -> None:
    nb = nbf.v4.new_notebook()
    cells = [
        nbf.v4.new_markdown_cell(
            "# Project No. 17: Airline Delay and Cancellation Analysis\n\n"
            "**Dataset:** US DOT Bureau of Transportation Statistics (BTS) 2015 On-Time Performance (`5,819,079` flights)  \n"
            "**Scope:** Exploratory audit, October DOT ID resolution, key test cases (cancelled/null, negative delays, overnight), "
            "SQL star-schema aggregations, 3-airline reconciliation (`AA`, `DL`, `UA`), and Top 5 worst routes."
        ),
        nbf.v4.new_code_cell(
            "import json\n"
            "from pathlib import Path\n"
            "import duckdb\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n\n"
            "ROOT = Path('..').resolve()\n"
            "DB_PATH = ROOT / 'data' / 'processed' / 'airline_delays.duckdb'\n"
            "con = duckdb.connect(str(DB_PATH), read_only=True)\n"
            "print('Connected to warehouse:', DB_PATH.name)"
        ),
        nbf.v4.new_code_cell(
            "# 1. Data-Quality Audit Summary\n"
            "dq = pd.read_csv(ROOT / 'outputs' / 'tables' / 'data_quality_report.csv')\n"
            "dq"
        ),
        nbf.v4.new_code_cell(
            "# 2. Key Test Cases Verification in SQL\n"
            "test_summary = con.execute('''\n"
            "SELECT\n"
            "  COUNT(*) AS total_flights,\n"
            "  SUM(was_oct_dot_id_repaired) AS oct_ids_repaired,\n"
            "  SUM(CASE WHEN cancelled=1 AND departure_time_hhmm IS NULL AND arrival_time_hhmm IS NULL THEN 1 ELSE 0 END) AS cancelled_no_times,\n"
            "  SUM(is_early_arrival) AS negative_arrival_delays,\n"
            "  SUM(is_overnight_actual) AS overnight_actual_flights\n"
            "FROM fact_flights\n"
            "''').df()\n"
            "test_summary"
        ),
        nbf.v4.new_code_cell(
            "# 3. Three-Airline Cross-Tool Verification (AA, DL, UA)\n"
            "recon = pd.read_csv(ROOT / 'outputs' / 'tables' / 'cross_tool_reconciliation.csv')\n"
            "recon"
        ),
        nbf.v4.new_code_cell(
            "# 4. Airline Delay & Cancellation Scorecard (All 14 US Carriers)\n"
            "airlines = con.execute('SELECT * FROM vw_airline_kpi_summary ORDER BY avg_arr_delay_net DESC').df()\n"
            "airlines[['airline_code', 'airline_short', 'total_flights', 'cancellation_rate_pct', 'avg_arr_delay_net', 'dot_delay_rate_pct', 'on_time_rate_pct']]"
        ),
        nbf.v4.new_code_cell(
            "# 5. Monthly Seasonality Trend\n"
            "monthly = con.execute('SELECT * FROM vw_monthly_trend ORDER BY month').df()\n"
            "monthly[['month_name', 'season', 'total_flights', 'cancelled_flights', 'cancellation_rate_pct', 'avg_arr_delay_net', 'dot_delay_rate_pct']]"
        ),
        nbf.v4.new_code_cell(
            "# 6. Top 5 Worst Routes (>= 1,000 Annual Scheduled Flights)\n"
            "top5 = con.execute('SELECT * FROM vw_top_worst_routes ORDER BY avg_arr_delay_net DESC LIMIT 5').df()\n"
            "top5[['route_code', 'origin_city_state', 'dest_city_state', 'total_flights', 'cancellation_rate_pct', 'avg_arr_delay_net', 'dot_delay_rate_pct']]"
        ),
        nbf.v4.new_code_cell(
            "# 7. Quick Inline Visual Check: Top 5 Worst Routes & Airline Delay Ranking\n"
            "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.5), dpi=130)\n"
            "air_s = airlines.sort_values('avg_arr_delay_net')\n"
            "ax1.barh(air_s['airline_code'], air_s['avg_arr_delay_net'], color='#0F4C81')\n"
            "ax1.axvline(0, color='#0F172A', lw=1)\n"
            "ax1.set_title('Net Arrival Delay by Airline (min)')\n"
            "t5_s = top5.sort_values('avg_arr_delay_net')\n"
            "ax2.barh(t5_s['route_code'], t5_s['avg_arr_delay_net'], color='#E63946')\n"
            "ax2.set_title('Top 5 Worst Routes (>=1,000 Flights)')\n"
            "plt.tight_layout()\n"
            "plt.show()\n"
            "con.close()"
        ),
    ]
    nb["cells"] = cells
    nb["metadata"]["kernelspec"] = {
        "display_name": "Python 3 (.venv)",
        "language": "python",
        "name": "python3",
    }

    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)

    ep = ExecutePreprocessor(timeout=120, kernel_name="python3")
    with open(NB_PATH, encoding="utf-8") as f:
        nb_loaded = nbf.read(f, as_version=4)
    ep.preprocess(nb_loaded, {"metadata": {"path": str(NB_PATH.parent)}})
    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb_loaded, f)
    print(f"Created & executed notebook: {NB_PATH}")


if __name__ == "__main__":
    main()

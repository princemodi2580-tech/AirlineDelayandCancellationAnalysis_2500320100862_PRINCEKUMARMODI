# Project No. 17 — Airline Delay & Cancellation Analysis (US DOT BTS)

[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![Oracle SQL](https://img.shields.io/badge/Oracle_SQL-19c%2F21c-red.svg)](#star-schema--oracle-sql)
[![Pytest](https://img.shields.io/badge/Pytest-7%2F7_Passed-brightgreen.svg)](#automated-verification--test-cases)

**Domain:** Travel, Transport & Food  
**Dataset:** Official US Department of Transportation — Bureau of Transportation Statistics (BTS) 2015 On-Time Performance (**5,819,079** scheduled flights across **14** US carriers, **322** airports, **4,697** routes, and all **12** months).

---

## 1. Problem Statement & KPI Definitions

Flight delays and cancellations impose severe operational costs across hub-and-spoke aviation networks. Raw BTS schedules also conceal critical data-quality pitfalls: all **486,165** October 2015 flights use 5-digit DOT numeric Airport IDs instead of 3-letter IATA codes, **86,153** cancelled flights lack departure/arrival times, and **60.16%** of operated flights arrive early (`< 0 min`), pulling down simple averages and masking severe delay tails.

| KPI Name | Exact Mathematical / SQL Definition | FY 2015 Value |
| :--- | :--- | ---: |
| **Total Scheduled Flights** | `COUNT(*)` over `fact_flights` | **5,819,079** |
| **Net Arrival Delay (min)** | `AVG(arrival_delay) WHERE operated_flag = 1` (includes negative early arrivals) | **+4.41 min** |
| **Net Departure Delay (min)** | `AVG(departure_delay) WHERE operated_flag = 1` | **+9.29 min** |
| **DOT Delay Rate (>=15m)** | `SUM(is_arr_delayed_15) * 100.0 / SUM(operated_flag)` | **18.61%** |
| **Delayed-Only Severity** | `AVG(arrival_delay) WHERE arrival_delay >= 15` | **+58.91 min** |
| **Cancellation Rate (%)** | `SUM(cancelled) * 100.0 / COUNT(*)` | **1.54%** (89,884 flights) |
| **On-Time Performance (%)** | `SUM(operated_flag = 1 AND arrival_delay < 15) * 100.0 / SUM(operated_flag)` | **81.39%** |

---

## 2. Key Findings

- **Carrier Performance Spread:** Ultra-low-cost carriers **Spirit Airlines (`NK`, +14.47m, 29.71% delayed)** and **Frontier Airlines (`F9`, +12.50m, 26.16% delayed)** experienced the longest net delays, while **American Eagle (`MQ`)** posted the highest cancellation rate (**5.10%**, 15,025 flights). **Delta Air Lines (`DL`, +0.19m, 0.44% cancel, 86.44% OTP)** and **Alaska Airlines (`AS`, -0.98m, 0.39% cancel, 86.96% OTP)** led reliability.
- **Monthly Seasonality:** **February 2015** saw the highest cancellation rate (**4.78%**, 20,517 cancelled flights due to winter storms), while **June 2015** saw peak arrival delays (**+9.60m**, 23.48% delayed). **September (-0.77m)** and **October (-0.78m)** achieved the strongest performance once October's numeric airport IDs were repaired.
- **Root-Cause Divergence:** **Weather (`B`)** drives **54.35%** of cancellations (48,851 flights), followed by **Airline/Carrier (`A`, 28.11%)** and **National Air System (`C`, 17.52%)**. Conversely, **72.04%** of attributed delay minutes stem from operational propagation: **Late Aircraft (39.84%)** and **Airline/Carrier (32.20%)**.
- **Top 5 Worst Routes (Minimum 1,000 Annual Flights):**
  1. `DCA-JFK` (Arlington, VA → New York, NY): **+20.32 min**, 11.10% cancel, 35.16% delayed (`1,027` flights)
  2. `ORD-COS` (Chicago, IL → Colorado Springs, CO): **+17.61 min**, 2.34% cancel, 33.87% delayed (`1,027` flights)
  3. `DFW-TYS` (Dallas-Fort Worth, TX → Knoxville, TN): **+17.41 min**, 2.93% cancel, 29.91% delayed (`1,776` flights)
  4. `RDU-LGA` (Raleigh, NC → New York, NY): **+17.29 min**, 10.17% cancel, 33.26% delayed (`1,966` flights)
  5. `SBN-ORD` (South Bend, IN → Chicago, IL): **+17.20 min**, 4.58% cancel, 24.46% delayed (`1,265` flights)

---

## 3. Data Quality Audit & Automated Verification (`pytest`)

All edge cases specified in Project 17 are resolved in [`src/01_build_airport_mapping.py`](src/01_build_airport_mapping.py) and [`src/02_clean_and_etl.py`](src/02_clean_and_etl.py) and verified in [`tests/test_pipeline.py`](tests/test_pipeline.py):

- **October 2015 Numeric DOT IDs (`486,165` rows):** Mapped **307 / 307 (100%)** numeric DOT Airport IDs back to 3-letter IATA codes (`0` orphan foreign keys).
- **Cancelled Flights with No Times (`86,153` null dep/arr + `3,731` gate returns):** Excluded from `operated_flag = 1` delay denominators while tracked in `cancellation_rate_pct`.
- **Negative Delays (`3,500,899` early arrivals; min `-87m`):** Preserved in net mean and paired with `is_arr_delayed_15` and `arr_delay_pos`.
- **Overnight Flights (`230,857` operated) & `'2400'` Timestamps (`2,971` rows):** Normalized `'2400' -> 1440` min and computed `clock_span_min` across midnight wraparound (`+26.95m` avg arrival delay vs `+3.46m` same-day).
- **3-Airline Cross-Tool Verification (`AA`, `DL`, `UA`):** Exact `0.000000` discrepancy across Raw BTS, Python Pandas, and SQL Star Schema.

---

## 4. Repository Structure

```text
airline-delay-cancellation-analysis/
├── data/
│   ├── raw/                        # US DOT BTS Parquet files + L_AIRPORT_ID.csv
│   └── processed/                  # Cleaned star-schema dimensions, Parquet & DuckDB warehouse
├── src/
│   ├── 01_build_airport_mapping.py # Resolves 307/307 Oct 2015 DOT IDs -> IATA
│   ├── 02_clean_and_etl.py         # Vectorized ETL pipeline & Data-Quality Audit
│   ├── 03_run_sql_analytics.py     # DuckDB star-schema queries & Python-SQL reconciliation
│   ├── 04_generate_visuals.py      # Generates 8 high-res (300 DPI) PNG charts & ERD
│   ├── 05_build_dashboard_html.py  # Self-contained interactive HTML/Plotly dashboard
│   ├── 06_build_pptx.py            # Generates 14-slide executive PowerPoint deck
│   └── 07_build_master_pdf.py      # Generates 13-page (<20 pages) Master Report PDF
├── sql/
│   ├── 01_oracle_ddl.sql           # Oracle 19c/21c Star-Schema DDL + Indexes
│   ├── 02_oracle_load_sqlloader.ctl# SQL*Loader control file
│   ├── 02_oracle_load_verification.sql
│   ├── 03_oracle_analytics_queries.sql
│   └── 04_oracle_views.sql         # 5 BI-ready views for Power BI
├── powerbi/
│   ├── DAX_Measures.dax            # 20+ DAX measures incl. route volume guardrail
│   ├── PowerQuery_Transformations.m
│   ├── Aviation_Theme.json
│   └── PowerBI_Dashboard_Spec.md   # Blueprint for Power BI Desktop (.pbix)
├── notebooks/
│   └── Project17_Airline_Delay_Analysis.ipynb
├── tests/
│   └── test_pipeline.py            # 7 automated pytest verification assertions
└── outputs/
    ├── charts/                     # 8 high-resolution PNG figures (incl. Star-Schema ERD)
    ├── tables/                     # CSV/JSON analytical tables, DQ report & execution logs
    ├── dashboard/index.html        # Interactive BI dashboard (open in any browser)
    ├── ppt/                        # 14-slide Executive PowerPoint (.pptx)
    └── pdf/                        # 13-page Master Project Report (.pdf)
```

---

## 5. Reproducing End-to-End

```powershell
# 1. Activate environment
.\.venv\Scripts\Activate.ps1

# 2. Run ETL, SQL Analytics, Visuals, Dashboard, PPTX & Master PDF
python src/01_build_airport_mapping.py
python src/02_clean_and_etl.py
python src/03_run_sql_analytics.py
pytest -v
python src/04_generate_visuals.py
python src/05_build_dashboard_html.py
python src/06_build_pptx.py
python src/07_build_master_pdf.py
```

---

## 6. Key Deliverables

- **GitHub Repository:** [princemodi2580-tech/AirlineDelayandCancellationAnalysis_2500320100862_PRINCEKUMARMODI](https://github.com/princemodi2580-tech/AirlineDelayandCancellationAnalysis_2500320100862_PRINCEKUMARMODI)
- **Master Report PDF (< 20 Pages):** [`outputs/pdf/Project17_Airline_Delay_Cancellation_Master_Report.pdf`](outputs/pdf/Project17_Airline_Delay_Cancellation_Master_Report.pdf) (13 pages with embedded outputs, SQL/pytest logs, and visuals)
- **Executive Presentation (.pptx):** [`outputs/ppt/Project17_Airline_Delay_Cancellation_Analysis.pptx`](outputs/ppt/Project17_Airline_Delay_Cancellation_Analysis.pptx) (14 slides)
- **Interactive BI Dashboard:** [`outputs/dashboard/index.html`](outputs/dashboard/index.html)
- **Power BI Semantic Layer:** [`powerbi/`](powerbi/) (`DAX_Measures.dax`, `PowerQuery_Transformations.m`, `Aviation_Theme.json`, `PowerBI_Dashboard_Spec.md`) — *Note: Power BI Desktop is not installed on the build host, so a compiled `.pbix` binary is replaced by the complete Power BI semantic layer + interactive HTML twin.*

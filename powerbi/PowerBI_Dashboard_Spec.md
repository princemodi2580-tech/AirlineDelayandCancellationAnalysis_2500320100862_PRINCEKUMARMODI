# Power BI Dashboard Blueprint (`Project 17: Airline Delay & Cancellation Analysis`)

> **Environment Note:** Power BI Desktop is not installed on this Windows host, so `.pbix` binary compilation cannot be run headlessly here. To ensure immediate interactive exploration *plus* zero-friction Power BI recreation, this repository provides:
> 1. **Interactive Web Twin (`outputs/dashboard/index.html`)** with live Airline, Month, and Origin Airport slicers and drill-down tables.
> 2. **Complete Power BI Semantic Layer**: [`DAX_Measures.dax`](DAX_Measures.dax), [`PowerQuery_Transformations.m`](PowerQuery_Transformations.m), [`Aviation_Theme.json`](Aviation_Theme.json), and pre-built Oracle Views (`sql/04_oracle_views.sql`).

## Star Schema Data Model
- **Fact Table**: `fact_flights` (5,819,079 rows)
- **Dimensions**:
  - `dim_airline[airline_code]` 1 ──► * `fact_flights[airline_code]`
  - `dim_airport[airport_code]` 1 ──► * `fact_flights[origin_airport]` (active), `fact_flights[destination_airport]` (inactive / `USERELATIONSHIP`)
  - `dim_date[date_key]` 1 ──► * `fact_flights[date_key]`
  - `dim_cancellation_reason[cancellation_code]` 1 ──► * `fact_flights[cancellation_code]`

## Slicers (Synced Across All 3 Pages)
1. **Month / Season** (`dim_date[month_name]`, `dim_date[season]`)
2. **Airline Carrier** (`dim_airline[airline_short]`)
3. **Origin Airport / State** (`dim_airport[state]` → `dim_airport[airport_code]` drill-down)
4. **Day of Week / Time Block** (`dim_date[day_name]`, `fact_flights[dep_time_block]`)

## Page Architecture
1. **Page 1 — Executive Operations Overview**: 6 KPI Cards (`Total Scheduled Flights`, `Avg Arrival Delay (Net)`, `DOT Delay Rate %`, `Cancellation Rate %`, `Avg Delay When >=15m`, `On-Time Performance %`), Monthly Delay & Cancellation Dual-Axis Trend, Carrier Performance Horizontal Bar, Cancellation Reason Donut.
2. **Page 2 — Airports, Geography & Top 5 Worst Routes**: US Airport Bubble Map (`latitude`, `longitude`, bubble size = `Total Departures`, color = `Avg Arrival Delay`), Top 25 Busiest Airports Matrix, Top 5 Worst Routes (>= 1,000 Flights) Spotlight Table & Drill-Through.
3. **Page 3 — Delay Cause Attribution & Operational Edge Cases**: 100% Stacked Cause Attribution (`Late Aircraft`, `Carrier`, `NAS`, `Weather`, `Security`), Departure Hour × Day-of-Week Delay Cascade Matrix, Overnight vs Same-Day & Delay Bucket Distribution.

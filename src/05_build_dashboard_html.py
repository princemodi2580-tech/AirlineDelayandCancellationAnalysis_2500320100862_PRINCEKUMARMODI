"""Project 17: Airline Delay and Cancellation Analysis
Step 5: Build Self-Contained Interactive Power BI-Style Web Dashboard (HTML + Plotly.js)
with Live Month, Airline, and Origin Airport Slicers + Drill-Down Tables.
"""

from __future__ import annotations

import json
from pathlib import Path
import duckdb


ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
DASH_DIR = ROOT / "outputs" / "dashboard"
DB_PATH = PROC_DIR / "airline_delays.duckdb"


def main() -> None:
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)

    # Compact OLAP cube: (month, airline_code, origin_airport) -> exact additive metrics
    cube_df = con.execute("""
        SELECT
            f.month AS m,
            f.airline_code AS al,
            f.origin_airport AS ap,
            COUNT(*) AS flt,
            SUM(f.operated_flag) AS op,
            SUM(f.cancelled) AS canc,
            SUM(f.is_arr_delayed_15) AS d15,
            ROUND(SUM(CASE WHEN f.operated_flag = 1 THEN f.arrival_delay ELSE 0 END), 1) AS sum_arr,
            ROUND(SUM(CASE WHEN f.operated_flag = 1 THEN f.departure_delay ELSE 0 END), 1) AS sum_dep,
            ROUND(SUM(f.late_aircraft_delay), 0) AS la_m,
            ROUND(SUM(f.airline_delay), 0) AS al_m,
            ROUND(SUM(f.air_system_delay), 0) AS nas_m,
            ROUND(SUM(f.weather_delay), 0) AS wx_m,
            ROUND(SUM(f.security_delay), 0) AS sec_m
        FROM fact_flights f
        GROUP BY 1, 2, 3
    """).df()

    airlines = con.execute("SELECT airline_code, airline_short FROM dim_airline ORDER BY airline_short").df()
    airports = con.execute("""
        SELECT DISTINCT f.origin_airport AS code, ap.city || ', ' || ap.state AS loc, ap.airport_name
        FROM fact_flights f
        JOIN dim_airport ap ON f.origin_airport = ap.airport_code
        ORDER BY 1
    """).df()
    routes = con.execute("""
        SELECT route_code, origin_airport, origin_city_state, destination_airport, dest_city_state,
               total_flights, cancelled_flights, cancellation_rate_pct, avg_arr_delay_net, dot_delay_rate_pct
        FROM vw_top_worst_routes
        ORDER BY avg_arr_delay_net DESC
        LIMIT 25
    """).df()
    cancel_codes = con.execute("""
        SELECT f.month AS m, f.airline_code AS al, f.cancellation_code AS cc, COUNT(*) AS cnt
        FROM fact_flights f WHERE f.cancelled = 1 GROUP BY 1, 2, 3
    """).df()

    payload = {
        "cube": cube_df.to_dict(orient="records"),
        "airlines": dict(zip(airlines["airline_code"], airlines["airline_short"])),
        "airports": {r["code"]: f"{r['code']} — {r['loc']}" for _, r in airports.iterrows()},
        "routes": routes.to_dict(orient="records"),
        "canc": cancel_codes.to_dict(orient="records"),
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Project 17 — US Airline Delay & Cancellation Analytics Dashboard</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    :root {{
      --navy: #0F172A;
      --cobalt: #0F4C81;
      --sky: #00A8E8;
      --coral: #E63946;
      --amber: #F4A261;
      --teal: #2A9D8F;
      --bg: #F1F5F9;
      --card: #FFFFFF;
      --border: #CBD5E1;
      --muted: #64748B;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }}
    body {{ background: var(--bg); color: var(--navy); padding: 14px 18px; }}
    .topbar {{
      background: linear-gradient(135deg, #0F172A 0%, #0F4C81 100%);
      color: #fff; border-radius: 10px; padding: 14px 20px;
      display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;
      box-shadow: 0 4px 14px rgba(15,23,42,0.16);
    }}
    .topbar h1 {{ font-size: 19px; font-weight: 700; letter-spacing: 0.2px; }}
    .topbar p {{ font-size: 12px; color: #CBD5E1; margin-top: 2px; }}
    .badge {{ background: rgba(0,168,232,0.22); border: 1px solid #38BDF8; color: #E0F2FE; padding: 5px 12px; border-radius: 999px; font-size: 11.5px; font-weight: 600; }}
    .slicers {{
      display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;
      background: var(--card); border: 1px solid var(--border); border-radius: 10px;
      padding: 10px 14px; margin-bottom: 12px; align-items: end;
    }}
    .slicer label {{ display: block; font-size: 11px; font-weight: 700; color: var(--muted); text-transform: uppercase; margin-bottom: 4px; }}
    .slicer select, .slicer button {{
      width: 100%; padding: 7px 10px; border: 1px solid var(--border); border-radius: 6px;
      font-size: 12.5px; color: var(--navy); background: #F8FAFC; font-weight: 600;
    }}
    .slicer button {{ background: var(--cobalt); color: #fff; border-color: var(--cobalt); cursor: pointer; }}
    .slicer button:hover {{ background: #0B3A63; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; margin-bottom: 12px; }}
    .kpi {{
      background: var(--card); border: 1px solid var(--border); border-top: 4px solid var(--cobalt);
      border-radius: 8px; padding: 10px 12px; box-shadow: 0 1px 4px rgba(15,23,42,0.05);
    }}
    .kpi.coral {{ border-top-color: var(--coral); }}
    .kpi.amber {{ border-top-color: var(--amber); }}
    .kpi.teal {{ border-top-color: var(--teal); }}
    .kpi.sky {{ border-top-color: var(--sky); }}
    .kpi-lbl {{ font-size: 10.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; }}
    .kpi-val {{ font-size: 21px; font-weight: 800; margin: 4px 0 2px; color: var(--navy); }}
    .kpi-sub {{ font-size: 11px; color: var(--muted); }}
    .charts-row {{ display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 12px; margin-bottom: 12px; }}
    .card {{
      background: var(--card); border: 1px solid var(--border); border-radius: 10px;
      padding: 12px 14px; box-shadow: 0 1px 4px rgba(15,23,42,0.05);
    }}
    .card h2 {{ font-size: 13.5px; font-weight: 700; color: var(--navy); margin-bottom: 6px; }}
    .plot {{ width: 100%; height: 295px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 11.8px; margin-top: 4px; }}
    th {{ background: #0F172A; color: #fff; text-align: left; padding: 6px 8px; font-weight: 600; }}
    td {{ padding: 6px 8px; border-bottom: 1px solid #E2E8F0; }}
    tr:nth-child(even) {{ background: #F8FAFC; }}
    .pill-bad {{ background: #FEE2E2; color: #B91C1C; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 11px; }}
  </style>
</head>
<body>
  <div class="topbar">
    <div>
      <h1>US Airline Delay & Cancellation Operations Dashboard (FY 2015)</h1>
      <p>Project 17 Interactive Power BI Twin &bull; Star Schema OLAP Cube (5,819,079 US DOT BTS Flights &bull; 14 Carriers &bull; 322 Airports)</p>
    </div>
    <div class="badge">Python + Oracle SQL + BI Verified</div>
  </div>

  <div class="slicers">
    <div class="slicer">
      <label>Month Slicer</label>
      <select id="selMonth">
        <option value="ALL">All Months (Jan–Dec 2015)</option>
        <option value="1">January</option><option value="2">February</option><option value="3">March</option>
        <option value="4">April</option><option value="5">May</option><option value="6">June</option>
        <option value="7">July</option><option value="8">August</option><option value="9">September</option>
        <option value="10">October (Repaired IDs)</option><option value="11">November</option><option value="12">December</option>
      </select>
    </div>
    <div class="slicer">
      <label>Airline Carrier Slicer</label>
      <select id="selAirline"><option value="ALL">All 14 US Airlines</option></select>
    </div>
    <div class="slicer">
      <label>Origin Airport Slicer</label>
      <select id="selAirport"><option value="ALL">All 322 Origin Airports</option></select>
    </div>
    <div class="slicer">
      <label>Reset Filters</label>
      <button id="btnReset">Reset All Slicers</button>
    </div>
  </div>

  <div class="kpi-grid">
    <div class="kpi"><div class="kpi-lbl">Scheduled Flights</div><div class="kpi-val" id="kFlights">—</div><div class="kpi-sub" id="kOpSub">—</div></div>
    <div class="kpi sky"><div class="kpi-lbl">Avg Arrival Delay (Net)</div><div class="kpi-val" id="kArr">—</div><div class="kpi-sub" id="kDepSub">—</div></div>
    <div class="kpi amber"><div class="kpi-lbl">DOT Delay Rate (>=15m)</div><div class="kpi-val" id="kD15">—</div><div class="kpi-sub" id="kD15Sub">—</div></div>
    <div class="kpi coral"><div class="kpi-lbl">Cancellation Rate</div><div class="kpi-val" id="kCanc">—</div><div class="kpi-sub" id="kCancSub">—</div></div>
    <div class="kpi teal"><div class="kpi-lbl">On-Time Performance</div><div class="kpi-val" id="kOtp">—</div><div class="kpi-sub">Arrival &lt; 15 min</div></div>
    <div class="kpi"><div class="kpi-lbl">Late Aircraft Share</div><div class="kpi-val" id="kLa">—</div><div class="kpi-sub">Of attributed delay min</div></div>
  </div>

  <div class="charts-row">
    <div class="card">
      <h2>Carrier Performance Ranking (Mean Arrival Delay & DOT Delay %)</h2>
      <div id="chartAirline" class="plot"></div>
    </div>
    <div class="card">
      <h2>Monthly Seasonality Trend (Arrival Delay min & Cancellation %)</h2>
      <div id="chartMonth" class="plot"></div>
    </div>
  </div>

  <div class="charts-row">
    <div class="card">
      <h2>Delay Cause Attribution & Cancellation Drivers</h2>
      <div id="chartCauses" class="plot"></div>
    </div>
    <div class="card">
      <h2>Top 5 Worst Routes (Minimum 1,000 Annual Scheduled Flights)</h2>
      <table>
        <thead>
          <tr><th>Route</th><th>Corridor</th><th>Flights</th><th>Avg Arr Delay</th><th>DOT >=15m</th><th>Cancel %</th></tr>
        </thead>
        <tbody id="tblRoutes"></tbody>
      </table>
    </div>
  </div>

<script>
const DATA = {json.dumps(payload, separators=(",", ":"))};
const MONTH_NAMES = ["","Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

const selMonth = document.getElementById("selMonth");
const selAirline = document.getElementById("selAirline");
const selAirport = document.getElementById("selAirport");

Object.entries(DATA.airlines).forEach(([k, v]) => {{
  const opt = document.createElement("option"); opt.value = k; opt.textContent = `${{v}} (${{k}})`; selAirline.appendChild(opt);
}});
Object.entries(DATA.airports).forEach(([k, v]) => {{
  const opt = document.createElement("option"); opt.value = k; opt.textContent = v; selAirport.appendChild(opt);
}});

// Render static Top 5 worst routes table + top 3 extra routes for drill context
const tbody = document.getElementById("tblRoutes");
DATA.routes.slice(0, 8).forEach((r, idx) => {{
  const tr = document.createElement("tr");
  const badge = idx < 5 ? `<span class="pill-bad">#${{idx+1}}</span> ` : `#${{idx+1}} `;
  tr.innerHTML = `<td>${{badge}}<b>${{r.route_code}}</b></td>
    <td>${{r.origin_city_state}} &rarr; ${{r.dest_city_state}}</td>
    <td>${{r.total_flights.toLocaleString()}}</td>
    <td><b>+${{r.avg_arr_delay_net.toFixed(2)}}m</b></td>
    <td>${{r.dot_delay_rate_pct.toFixed(1)}}%</td>
    <td>${{r.cancellation_rate_pct.toFixed(2)}}%</td>`;
  tbody.appendChild(tr);
}});

function render() {{
  const fm = selMonth.value, fa = selAirline.value, fap = selAirport.value;
  const rows = DATA.cube.filter(r =>
    (fm === "ALL" || r.m == fm) &&
    (fa === "ALL" || r.al === fa) &&
    (fap === "ALL" || r.ap === fap)
  );

  let flt=0, op=0, canc=0, d15=0, sumArr=0, sumDep=0, la=0, al=0, nas=0, wx=0, sec=0;
  const byAl = {{}}, byMo = {{}};
  for (let m=1; m<=12; m++) byMo[m] = {{flt:0, op:0, canc:0, sumArr:0}};

  rows.forEach(r => {{
    flt += r.flt; op += r.op; canc += r.canc; d15 += r.d15;
    sumArr += r.sum_arr; sumDep += r.sum_dep;
    la += r.la_m; al += r.al_m; nas += r.nas_m; wx += r.wx_m; sec += r.sec_m;

    if (!byAl[r.al]) byAl[r.al] = {{op:0, flt:0, canc:0, d15:0, sumArr:0}};
    byAl[r.al].op += r.op; byAl[r.al].flt += r.flt; byAl[r.al].canc += r.canc;
    byAl[r.al].d15 += r.d15; byAl[r.al].sumArr += r.sum_arr;

    byMo[r.m].flt += r.flt; byMo[r.m].op += r.op; byMo[r.m].canc += r.canc; byMo[r.m].sumArr += r.sum_arr;
  }});

  const avgArr = op ? (sumArr / op) : 0;
  const avgDep = op ? (sumDep / op) : 0;
  const cancPct = flt ? (canc * 100 / flt) : 0;
  const d15Pct = op ? (d15 * 100 / op) : 0;
  const otpPct = 100 - d15Pct;
  const totCause = la + al + nas + wx + sec;
  const laPct = totCause ? (la * 100 / totCause) : 0;

  document.getElementById("kFlights").textContent = flt.toLocaleString();
  document.getElementById("kOpSub").textContent = `${{op.toLocaleString()}} operated`;
  document.getElementById("kArr").textContent = `${{avgArr >= 0 ? "+" : ""}}${{avgArr.toFixed(2)}}m`;
  document.getElementById("kDepSub").textContent = `Dep net: ${{avgDep >= 0 ? "+" : ""}}${{avgDep.toFixed(2)}}m`;
  document.getElementById("kD15").textContent = `${{d15Pct.toFixed(2)}}%`;
  document.getElementById("kD15Sub").textContent = `${{d15.toLocaleString()}} delayed flights`;
  document.getElementById("kCanc").textContent = `${{cancPct.toFixed(2)}}%`;
  document.getElementById("kCancSub").textContent = `${{canc.toLocaleString()}} cancelled`;
  document.getElementById("kOtp").textContent = `${{otpPct.toFixed(2)}}%`;
  document.getElementById("kLa").textContent = `${{laPct.toFixed(1)}}%`;

  // Chart 1: Airline Bar
  const alArr = Object.entries(byAl).map(([k, v]) => ({{
    code: k,
    name: DATA.airlines[k] || k,
    arr: v.op ? v.sumArr / v.op : 0,
    d15: v.op ? v.d15 * 100 / v.op : 0
  }})).sort((a,b) => a.arr - b.arr);

  Plotly.newPlot("chartAirline", [{{
    type: "bar", orientation: "h",
    y: alArr.map(x => `${{x.name}} (${{x.code}})`),
    x: alArr.map(x => x.arr),
    marker: {{ color: alArr.map(x => x.arr < 1 ? "#2A9D8F" : (x.arr < 5 ? "#00A8E8" : (x.arr < 10 ? "#F4A261" : "#E63946"))) }},
    text: alArr.map(x => `${{x.arr>=0?"+":""}}${{x.arr.toFixed(2)}}m (${{x.d15.toFixed(1)}}%)`),
    textposition: "outside",
    cliponaxis: false
  }}], {{ margin: {{l:195, r:45, t:10, b:32}}, xaxis: {{title:"Mean Net Arrival Delay (min)", range:[-6.8, 22.0]}}, yaxis:{{automargin:true}}, font:{{size:10.5}} }}, {{displayModeBar:false, responsive:true}});

  // Chart 2: Monthly Dual Axis
  const ms = [1,2,3,4,5,6,7,8,9,10,11,12];
  Plotly.newPlot("chartMonth", [
    {{ x: ms.map(m => MONTH_NAMES[m]), y: ms.map(m => byMo[m].op ? byMo[m].sumArr / byMo[m].op : 0),
       type: "scatter", mode: "lines+markers", name: "Avg Arr Delay (min)", line: {{color:"#0F4C81", width:3}}, marker:{{size:7}} }},
    {{ x: ms.map(m => MONTH_NAMES[m]), y: ms.map(m => byMo[m].flt ? byMo[m].canc * 100 / byMo[m].flt : 0),
       type: "bar", name: "Cancel Rate (%)", yaxis: "y2", marker: {{color:"rgba(230,57,70,0.65)"}} }}
  ], {{
    margin: {{l:45, r:45, t:10, b:30}},
    yaxis: {{title:"Avg Arr Delay (min)"}},
    yaxis2: {{title:"Cancel Rate (%)", overlaying:"y", side:"right"}},
    legend: {{orientation:"h", y:1.12}}, font:{{size:11}}
  }}, {{displayModeBar:false, responsive:true}});

  // Chart 3: Delay Causes Bar
  const maxH = Math.max(la, al, nas, wx, sec, 1) / 60 * 1.18;
  Plotly.newPlot("chartCauses", [{{
    type: "bar",
    x: ["Late Aircraft", "Airline/Carrier", "NAS / ATC", "Weather", "Security"],
    y: [la/60, al/60, nas/60, wx/60, sec/60],
    marker: {{color: ["#E63946", "#0F4C81", "#F4A261", "#00A8E8", "#64748B"]}},
    text: [la, al, nas, wx, sec].map(v => totCause ? (v*100/totCause).toFixed(1)+"%" : "0%"),
    textposition: "outside"
  }}], {{ margin: {{l:55, r:20, t:18, b:35}}, yaxis:{{title:"Total Delay Hours", range:[0, maxH]}}, font:{{size:11}} }}, {{displayModeBar:false, responsive:true}});
}}

selMonth.addEventListener("change", render);
selAirline.addEventListener("change", render);
selAirport.addEventListener("change", render);
document.getElementById("btnReset").addEventListener("click", () => {{
  selMonth.value = "ALL"; selAirline.value = "ALL"; selAirport.value = "ALL"; render();
}});
render();
</script>
</body>
</html>
"""
    out_file = DASH_DIR / "index.html"
    out_file.write_text(html, encoding="utf-8")
    print(f"Interactive dashboard written to {out_file} ({out_file.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()

"""Project 17: Airline Delay and Cancellation Analysis
Step 6: Build Widescreen (16:9) 14-Slide Executive PowerPoint Presentation (.pptx).
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
CHARTS_DIR = ROOT / "outputs" / "charts"
DASH_DIR = ROOT / "outputs" / "dashboard"
TABLES_DIR = ROOT / "outputs" / "tables"
PPT_DIR = ROOT / "outputs" / "ppt"

C_NAVY = RGBColor(15, 23, 42)
C_COBALT = RGBColor(15, 76, 129)
C_SKY = RGBColor(0, 168, 232)
C_CORAL = RGBColor(230, 57, 70)
C_AMBER = RGBColor(244, 162, 97)
C_TEAL = RGBColor(42, 157, 143)
C_SLATE = RGBColor(100, 116, 139)
C_LIGHT = RGBColor(248, 250, 252)
C_BORDER = RGBColor(203, 213, 225)
C_WHITE = RGBColor(255, 255, 255)


def set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str, page_num: int, total_pages: int = 14) -> None:
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_COBALT
    bar.line.fill.background()

    # Title
    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.18), Inches(11.6), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Segoe UI"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = C_NAVY

    # Subtitle
    tb2 = slide.shapes.add_textbox(Inches(0.5), Inches(0.62), Inches(12.2), Inches(0.32))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0
    p2 = tf2.paragraphs[0]
    p2.text = subtitle
    p2.font.name = "Segoe UI"
    p2.font.size = Pt(11.5)
    p2.font.color.rgb = C_SLATE

    # Thin divider
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(0.96), Inches(12.333), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = C_BORDER
    line.line.fill.background()

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.5), Inches(7.15), Inches(9.5), Inches(0.25))
    fp = ft.text_frame.paragraphs[0]
    fp.text = "Project 17: US Airline Delay & Cancellation Analysis  |  US DOT BTS FY 2015 (N = 5,819,079 Flights)"
    fp.font.name = "Segoe UI"
    fp.font.size = Pt(9)
    fp.font.color.rgb = C_SLATE

    pg = slide.shapes.add_textbox(Inches(11.5), Inches(7.15), Inches(1.333), Inches(0.25))
    pp = pg.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    pp.text = f"{page_num} / {total_pages}"
    pp.font.name = "Segoe UI"
    pp.font.size = Pt(9.5)
    pp.font.bold = True
    pp.font.color.rgb = C_COBALT


def add_card(slide, x: float, y: float, w: float, h: float, title: str, body_lines: list[str], accent: RGBColor = C_COBALT) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.fill.solid()
    card.fill.fore_color.rgb = C_LIGHT
    card.line.color.rgb = C_BORDER
    card.line.width = Pt(1)
    card.adjustments[0] = 0.03

    top_strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.08))
    top_strip.fill.solid()
    top_strip.fill.fore_color.rgb = accent
    top_strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.16), Inches(w - 0.36), Inches(h - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = "Segoe UI"
    p0.font.size = Pt(12.5)
    p0.font.bold = True
    p0.font.color.rgb = accent
    p0.space_after = Pt(6)

    for line in body_lines:
        p = tf.add_paragraph()
        p.text = line
        p.font.name = "Segoe UI"
        p.font.size = Pt(10.5)
        p.font.color.rgb = C_NAVY
        p.space_after = Pt(4)


def add_table_styled(slide, x: float, y: float, w: float, h: float, headers: list[str], rows: list[list[str]], font_size: int = 10, col_widths: list[float] | None = None) -> None:
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            table.columns[i].width = Inches(cw)

    for c_idx, h_txt in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h_txt
        p.font.name = "Segoe UI"
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = C_WHITE

    for r_idx, row in enumerate(rows):
        bg_col = C_WHITE if r_idx % 2 == 0 else C_LIGHT
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_col
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.font.name = "Segoe UI"
            p.font.size = Pt(font_size - 0.5)
            p.font.bold = (c_idx == 0 or (c_idx == len(row) - 1 and ("PASS" in str(val) or "EXACT" in str(val))))
            p.font.color.rgb = C_TEAL if (c_idx == len(row) - 1 and ("PASS" in str(val) or "EXACT" in str(val))) else C_NAVY


def add_chart_slide(prs: Presentation, title: str, subtitle: str, img_path: Path, takeaway: str, page_num: int) -> None:
    from PIL import Image
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_WHITE)
    add_header(slide, title, subtitle, page_num)

    with Image.open(img_path) as im:
        iw, ih = im.size
    max_h = 5.38
    max_w = 12.2
    aspect = iw / ih
    draw_h = min(max_h, max_w / aspect)
    draw_w = draw_h * aspect
    left = (13.333 - draw_w) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(left), Inches(1.03), width=Inches(draw_w), height=Inches(draw_h))

    # Bottom takeaway strip
    strip = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), Inches(6.50), Inches(12.333), Inches(0.55))
    strip.fill.solid()
    strip.fill.fore_color.rgb = RGBColor(239, 246, 255)
    strip.line.color.rgb = C_COBALT
    strip.line.width = Pt(1)
    strip.adjustments[0] = 0.08
    tb = slide.shapes.add_textbox(Inches(0.68), Inches(6.60), Inches(12.0), Inches(0.40))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = takeaway
    p.font.name = "Segoe UI"
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = C_COBALT


def main() -> None:
    PPT_DIR.mkdir(parents=True, exist_ok=True)
    with open(TABLES_DIR / "data_quality_report.json", encoding="utf-8") as f:
        dq = json.load(f)
    dq_df = pd.read_csv(TABLES_DIR / "data_quality_report.csv")
    recon = pd.read_csv(TABLES_DIR / "cross_tool_reconciliation.csv")
    top5 = pd.read_csv(TABLES_DIR / "sql_top5_worst_routes.csv")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # -------------------------------------------------------------------------
    # Slide 1: Cover Hero
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s1, C_NAVY)

    # Geometric accent stripe
    s_stripe = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    s_stripe.fill.solid()
    s_stripe.fill.fore_color.rgb = C_SKY
    s_stripe.line.fill.background()

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(1.1), Inches(3.8), Inches(0.45))
    badge.fill.solid()
    badge.fill.fore_color.rgb = C_COBALT
    badge.line.color.rgb = C_SKY
    bp = badge.text_frame.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    bp.text = "PROJECT NO. 17  |  TRAVEL & TRANSPORT"
    bp.font.name = "Segoe UI"
    bp.font.size = Pt(11.5)
    bp.font.bold = True
    bp.font.color.rgb = C_WHITE

    t1 = s1.shapes.add_textbox(Inches(0.9), Inches(1.85), Inches(11.5), Inches(1.6))
    tf1 = t1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    p.text = "US Airline Delay & Cancellation\nOperations Analytics"
    p.font.name = "Segoe UI"
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.color.rgb = C_WHITE

    sub = s1.shapes.add_textbox(Inches(0.9), Inches(3.65), Inches(11.2), Inches(0.85))
    tf_sub = sub.text_frame
    tf_sub.word_wrap = True
    ps = tf_sub.paragraphs[0]
    ps.text = "End-to-End Python ETL, Oracle SQL Star Schema, Automated Quality Verification & Interactive BI Dashboard across 5,819,079 US DOT Bureau of Transportation Statistics (BTS) Flights"
    ps.font.name = "Segoe UI"
    ps.font.size = Pt(15)
    ps.font.color.rgb = RGBColor(203, 213, 225)

    # Bottom KPI pill strip on Cover
    cover_stats = [
        ("5,819,079", "Scheduled Flights (FY 2015)"),
        ("14 Carriers / 322 Airports", "4,697 Distinct Routes"),
        ("486,165 Oct IDs Repaired", "307/307 DOT IDs -> IATA"),
        ("0.000000 Discrepancy", "Python = SQL = Manual Check"),
    ]
    for idx, (big, small) in enumerate(cover_stats):
        cx = 0.9 + idx * 2.95
        box = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(cx), Inches(5.15), Inches(2.75), Inches(1.2))
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(30, 41, 59)
        box.line.color.rgb = C_SKY
        box.line.width = Pt(1)
        box.adjustments[0] = 0.08
        tb = s1.shapes.add_textbox(Inches(cx + 0.15), Inches(5.30), Inches(2.45), Inches(0.95))
        tb.text_frame.word_wrap = True
        p_b = tb.text_frame.paragraphs[0]
        p_b.text = big
        p_b.font.name = "Segoe UI"
        p_b.font.size = Pt(16)
        p_b.font.bold = True
        p_b.font.color.rgb = C_SKY
        p_s = tb.text_frame.add_paragraph()
        p_s.text = small
        p_s.font.name = "Segoe UI"
        p_s.font.size = Pt(10.5)
        p_s.font.color.rgb = RGBColor(226, 232, 240)

    repo_url = "https://github.com/princemodi2580-tech/AirlineDelayandCancellationAnalysis_2500320100862_PRINCEKUMARMODI"
    repo_pill = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(6.58), Inches(11.6), Inches(0.46))
    repo_pill.fill.solid()
    repo_pill.fill.fore_color.rgb = RGBColor(224, 242, 254)
    repo_pill.line.color.rgb = C_SKY
    repo_pill.line.width = Pt(1)
    repo_pill.adjustments[0] = 0.2
    repo_tf = repo_pill.text_frame
    repo_tf.word_wrap = True
    repo_tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    rp = repo_tf.paragraphs[0]
    rp.alignment = PP_ALIGN.CENTER
    r_lbl = rp.add_run()
    r_lbl.text = "GitHub Repository:  "
    r_lbl.font.name = "Segoe UI"
    r_lbl.font.size = Pt(10.5)
    r_lbl.font.bold = True
    r_lbl.font.color.rgb = C_NAVY
    r_lnk = rp.add_run()
    r_lnk.text = repo_url
    r_lnk.font.name = "Segoe UI"
    r_lnk.font.size = Pt(10.5)
    r_lnk.font.bold = True
    r_lnk.font.color.rgb = C_COBALT
    r_lnk.hyperlink.address = repo_url

    # -------------------------------------------------------------------------
    # Slide 2: Problem Statement & KPI Definitions
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s2, C_WHITE)
    add_header(s2, "Problem Statement & Standardized KPI Definitions", "Establishing rigorous operational metrics across carriers, hubs, calendar months, and routes", 2)

    add_card(s2, 0.5, 1.15, 6.0, 2.35, "Business Problem Statement", [
        "• US domestic carriers lose billions annually from cascade delays, hub bottlenecks, and weather/crew cancellations.",
        "• Raw BTS records contain severe data pitfalls: 486,165 October rows use 5-digit DOT IDs instead of IATA codes; cancelled flights lack timestamps; 60%+ negative early arrivals mask tail severity.",
        "• Objective: Engineer a reconciled Python + Oracle SQL + BI platform quantifying airline, airport, seasonal, and route bottlenecks."
    ], C_COBALT)

    add_card(s2, 6.8, 1.15, 6.03, 2.35, "Data Scope & Acceptance Targets", [
        "• Source: Official US DOT BTS On-Time Performance (Jan–Dec 2015).",
        "• Scale: 5,819,079 scheduled flights | 14 carriers | 322 airports | 4,697 routes.",
        "• Verification Targets: Reconcile AA, DL, UA averages across Python & SQL; test cancelled/null, negative, and overnight flights; isolate Top 5 Worst Routes (>= 1,000 flights/year)."
    ], C_TEAL)

    kpi_rows = [
        ["Net Arrival Delay (min)", "AVG(arrival_delay) WHERE operated_flag = 1", "+4.41 min", "BTS industry mean including early arrivals (<0m)"],
        ["DOT Delay Rate (>=15m)", "SUM(is_arr_delayed_15) / Operated * 100", "18.61%", "Official FAA/DOT definition of a delayed arrival"],
        ["Delayed-Only Severity", "AVG(arrival_delay) WHERE arrival_delay >= 15", "+58.91 min", "True customer impact excluding early-arrival offset"],
        ["Cancellation Rate (%)", "SUM(cancelled) / Total Scheduled * 100", "1.54%", "Denominator includes all 5.82M scheduled flights"],
        ["On-Time Performance (OTP)", "Operated with arrival_delay < 15 / Operated", "81.39%", "Complement of DOT >=15m delay rate"],
        ["Overnight Cross-Midnight", "Operated where arr_min < dep_min (+1440m)", "230,857 (4.04%)", "Captures red-eye & late evening delayed spillovers"],
    ]
    add_table_styled(
        s2, 0.5, 3.72, 12.33, 3.25,
        ["KPI Name", "Exact Formula / SQL Logic", "FY15 Value", "Analytical Rationale"],
        kpi_rows, font_size=10, col_widths=[2.4, 3.8, 1.5, 4.63]
    )

    # -------------------------------------------------------------------------
    # Slide 3: Star-Schema Architecture
    # -------------------------------------------------------------------------
    add_chart_slide(
        prs,
        "Star-Schema Data Warehouse Architecture (ER Diagram)",
        "Oracle SQL 5-table dimensional design with role-playing airport joins and indexed BI views",
        CHARTS_DIR / "fig01_star_schema_erd.png",
        "Architecture Takeaway: FACT_FLIGHTS (5.82M rows) connects via 1:N foreign keys to 4 conformed dimensions with 0 orphan keys after October DOT ID repair.",
        3
    )

    # -------------------------------------------------------------------------
    # Slide 4: Python ETL & Data Quality Audit
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s4, C_WHITE)
    add_header(s4, "Python Cleaning Pipeline & Data Quality Report", "Systematic resolution of 486K October DOT IDs, zero-time cancellations, negative delays, and overnight wraparounds", 4)

    dq_rows_tbl = []
    for _, r in dq_df.head(9).iterrows():
        dq_rows_tbl.append([r["Quality Check / Anomaly"], f"{int(r['Record Count']):,}", r["Resolution & Verification"]])
    add_table_styled(
        s4, 0.5, 1.15, 12.33, 4.55,
        ["Data Quality Check / Edge Case", "Records Detected", "Python & SQL Resolution Applied"],
        dq_rows_tbl, font_size=9.5, col_widths=[3.6, 1.6, 7.13]
    )

    add_card(s4, 0.5, 5.88, 6.0, 1.15, "Critical Engineering Discovery: October 2015 Anomaly", [
        "All 486,165 October flights encoded airports as 5-digit DOT IDs (e.g., 10397=ATL). Naive joins lose 8.35% of the year; our ETL maps 307/307 codes to IATA with 0 mismatches."
    ], C_CORAL)
    add_card(s4, 6.8, 5.88, 6.03, 1.15, "Diverted vs. Operated Denominator Precision", [
        "15,187 diverted flights have departure_delay populated but arrival_delay NULL. Restricting delay metrics to operated_flag=1 ensures apples-to-apples comparisons."
    ], C_COBALT)

    # -------------------------------------------------------------------------
    # Slide 5: Executive Operational KPI Scorecard
    # -------------------------------------------------------------------------
    add_chart_slide(
        prs,
        "Executive Operational KPI Scorecard & Outcome Distribution",
        "60.16% of flights arrive early, yet 1.06M DOT-delayed flights average +58.9 minutes late",
        CHARTS_DIR / "fig02_executive_kpi_scorecard.png",
        "Key Insight: Net arrival delay (+4.41 min) masks tail pain — 325,591 flights (5.60%) suffered severe delays of 60+ minutes, averaging nearly 1 hour late across delayed flights.",
        5
    )

    # -------------------------------------------------------------------------
    # Slide 6: Carrier Performance
    # -------------------------------------------------------------------------
    add_chart_slide(
        prs,
        "Airline Delay & Cancellation Performance Scorecard",
        "Comparing all 14 US reporting carriers across net delay, DOT >=15m delay rate, cancellation rate, and severity",
        CHARTS_DIR / "fig03_airline_performance.png",
        "Carrier Spotlight: Spirit (NK +14.47m) & Frontier (F9 +12.50m) lead delays; American Eagle (MQ 5.10%) leads cancellations; Delta (DL +0.19m, 0.44%) sets mega-carrier standard.",
        6
    )

    # -------------------------------------------------------------------------
    # Slide 7: Monthly Seasonality
    # -------------------------------------------------------------------------
    add_chart_slide(
        prs,
        "Monthly Seasonality: Traffic Volume, Delays & Cancellations",
        "Dual-peak disruption profile: February winter storm cancellations vs. June convective weather & peak summer volume",
        CHARTS_DIR / "fig04_monthly_seasonality.png",
        "Seasonal Takeaway: February recorded 4.78% cancellations (20,517 flights); June hit +9.60m avg delay (23.5% delayed); Sep (-0.77m) & repaired Oct (-0.78m) ran ahead of schedule.",
        7
    )

    # -------------------------------------------------------------------------
    # Slide 8: Root-Cause Attribution
    # -------------------------------------------------------------------------
    add_chart_slide(
        prs,
        "Root-Cause Attribution: Delay Minutes vs. Cancellations",
        "Decomposing 62.65M attributed delay minutes and 89,884 cancellations across BTS cause codes",
        CHARTS_DIR / "fig05_delay_causes_breakdown.png",
        "Attribution Insight: Weather causes 54.4% of cancellations, but Late Aircraft propagation (39.8%) + Carrier ops (32.2%) explain 72.0% of delay minutes (51% at Southwest).",
        8
    )

    # -------------------------------------------------------------------------
    # Slide 9: US Airport Geography & Mega-Hubs
    # -------------------------------------------------------------------------
    add_chart_slide(
        prs,
        "US Airport Geography & Mega-Hub Congestion Quadrants",
        "Comparing departure volume, arrival delay, and cancellation risk across 322 US airports and Top 20 hubs",
        CHARTS_DIR / "fig06_airports_geo_and_hubs.png",
        "Hub Benchmark: Chicago O'Hare (ORD: +7.60m, 2.74% cancel) and Newark (EWR: 2.88% cancel) struggle, while Atlanta (ATL: 379K deps, +2.42m, 0.68% cancel) leads mega-hub efficiency.",
        9
    )

    # -------------------------------------------------------------------------
    # Slide 10: Top 5 Worst Routes & Delay Cascade
    # -------------------------------------------------------------------------
    add_chart_slide(
        prs,
        "Top 5 Worst Routes (>=1,000 Flights) & Hourly Delay Cascade",
        "Slot-constrained NYC & Chicago spokes dominate worst corridors as morning buffers erode across the day",
        CHARTS_DIR / "fig07_top5_worst_routes_and_cascade.png",
        "Route & Schedule Takeaway: DCA-JFK (+20.32m, 11.1% cancel) & RDU-LGA (+17.29m, 10.2% cancel) lead worst routes; Thursday 19:00 departures cascade to +13.0 min average delay.",
        10
    )

    # -------------------------------------------------------------------------
    # Slide 11: Key Test Cases & Verification
    # -------------------------------------------------------------------------
    add_chart_slide(
        prs,
        "Key Test Cases & Cross-Tool Verification (Python vs. SQL)",
        "Validating negative delays, cross-midnight overnight wraparound (+26.95m), and 0.000000 reconciliation across AA, DL, UA",
        CHARTS_DIR / "fig08_test_cases_and_reconciliation.png",
        "Verification Passed: 7/7 automated pytest assertions pass; Python Pandas & SQL Warehouse match to 6 decimal places on AA (+3.451372m), DL (+0.186754m), and UA (+5.431594m).",
        11
    )

    # -------------------------------------------------------------------------
    # Slide 12: Interactive BI Dashboard Showcase
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s12, C_WHITE)
    add_header(s12, "Interactive BI Dashboard & Power BI Semantic Layer", "Self-contained HTML/Plotly OLAP dashboard paired with Power BI DAX, Power Query M, and Oracle Views", 12)
    s12.shapes.add_picture(str(DASH_DIR / "dashboard_preview.png"), Inches(0.55), Inches(1.06), width=Inches(8.75))

    add_card(s12, 9.5, 1.08, 3.33, 2.75, "Interactive Slicers & Drill", [
        "• Month Slicer (Jan–Dec, incl. Repaired Oct)",
        "• Carrier Slicer (All 14 US Airlines)",
        "• Origin Airport Slicer (All 322 Airports)",
        "• Dynamic OLAP recalculation of 6 KPIs, rankings, seasonality, and cause mix."
    ], C_COBALT)
    add_card(s12, 9.5, 4.0, 3.33, 2.95, "Power BI Production Assets", [
        "• DAX_Measures.dax: 20+ KPIs incl. RANKX route guardrail (>=1,000 flights).",
        "• PowerQuery_Transformations.m: Typed ingestion from Parquet / Oracle.",
        "• 04_oracle_views.sql: 5 pre-aggregated BI views.",
        "• Aviation_Theme.json: Executive palette."
    ], C_TEAL)

    # -------------------------------------------------------------------------
    # Slide 13: Recommendations & Impact
    # -------------------------------------------------------------------------
    s13 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s13, C_WHITE)
    add_header(s13, "Strategic Recommendations & Operational Action Plan", "Data-driven interventions targeting the 72% controllable/propagated delay share and mega-hub spokes", 13)

    recs = [
        ("1. Break Late-Aircraft Propagation", C_CORAL, [
            "• Target: 39.84% of all delay minutes (24.96M min) stem from Late Aircraft.",
            "• Action: Insert 10–15 min strategic turn-time buffers at afternoon hub banks (14:00–19:00) for high-ripple carriers (WN 51%, OO 44%).",
            "• Impact: Absorbs early-day slippage before evening Thu/Fri banks spike to +13.0m."
        ]),
        ("2. Re-slot NYC & ORD Regional Spokes", C_COBALT, [
            "• Target: Top 5 worst routes (DCA-JFK +20.3m, RDU-LGA +17.3m, SBN-ORD +17.2m) show >10% NYC cancellation rates.",
            "• Action: Up-gauge frequency into fewer, larger regional jets on slot-restricted LGA/JFK/ORD spokes during convective summer months.",
            "• Impact: Cuts Ground Delay Program exposure & protects connecting itineraries."
        ]),
        ("3. Pre-Emptive Winter Cancellation Playbook", C_AMBER, [
            "• Target: Feb 2015 winter storms triggered 20,517 cancellations (4.78%), led by regional feeder MQ (5.10%).",
            "• Action: Implement 36-hour proactive re-accommodation before Northeast/Midwest blizzards instead of rolling day-of cancellations.",
            "• Impact: Preserves aircraft/crew positioning and accelerates post-storm recovery."
        ]),
        ("4. Standardize Net + Tail BI Reporting", C_TEAL, [
            "• Target: 60.16% early arrivals pull net mean to +4.41m while 325K severe flights wait 60+ min.",
            "• Action: Mandate pairing Net Arrival Delay with DOT >=15m Delay Rate & Delayed-Only Severity (+58.9m) in executive scorecards.",
            "• Impact: Eliminates blind spots from early-arrival schedule padding."
        ]),
    ]
    coords = [(0.5, 1.15), (6.8, 1.15), (0.5, 4.15), (6.8, 4.15)]
    for (title, col, lines), (cx, cy) in zip(recs, coords):
        add_card(s13, cx, cy, 6.03, 2.75, title, lines, col)

    # -------------------------------------------------------------------------
    # Slide 14: Deliverables & Acceptance Checklist
    # -------------------------------------------------------------------------
    s14 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s14, C_WHITE)
    add_header(s14, "Project 17 Deliverables & Acceptance Verification", "Complete end-to-end engineering checklist verified via automated tests and visual inspection", 14)

    deliv_rows = [
        ["Problem Statement & KPI Definitions", "Master PDF, PPT Slide 2, README.md", "COMPLETE (VERIFIED)"],
        ["Star-Schema / ER Diagram", "outputs/charts/fig01_star_schema_erd.png", "COMPLETE (VERIFIED)"],
        ["Python Cleaning Pipeline & Notebook", "src/01..02_*.py + executed .ipynb + 7/7 pytest PASS", "COMPLETE (PASSED)"],
        ["Oracle SQL Scripts (DDL, Load, Queries, Views)", "sql/01..04_*.sql + DuckDB 1:1 verified execution", "COMPLETE (VERIFIED)"],
        ["3-Airline Manual/Cross-Tool Verification", "AA (+3.45m), DL (+0.19m), UA (+5.43m) = 0.0000 diff", "COMPLETE (EXACT MATCH)"],
        ["Key Test Cases (Cancel/Null, Neg Delay, Overnight)", "86,153 null-time canc, 3.50M neg, 230,857 overnight", "COMPLETE (PASSED)"],
        ["Top 5 Worst Routes & Monthly/Airport/Airline KPIs", "DCA-JFK, ORD-COS, DFW-TYS, RDU-LGA, SBN-ORD", "COMPLETE (VERIFIED)"],
        ["Data-Quality Report & Insights Summary", "outputs/tables/data_quality_report.json & .csv", "COMPLETE (VERIFIED)"],
        ["Interactive Dashboard & Power BI Blueprint", "outputs/dashboard/index.html + powerbi/*.dax/.m/.json", "COMPLETE (VERIFIED)"],
        ["Executive PPTX & Master Output PDF (<20 Pages)", "14-slide PPTX + 13-page Master PDF with Outputs", "COMPLETE (VERIFIED)"],
        ["GitHub Repository (Branch: main)", "github.com/princemodi2580-tech/AirlineDelayandCancellationAnalysis_2500320100862_PRINCEKUMARMODI", "PUBLISHED (VERIFIED)"],
    ]
    add_table_styled(
        s14, 0.5, 1.12, 12.33, 5.82,
        ["Project 17 Deliverable / Criterion", "Artifact Location & Proof", "Verification Status"],
        deliv_rows, font_size=9.5, col_widths=[4.1, 5.93, 2.3]
    )

    out_pptx = PPT_DIR / "Project17_Airline_Delay_Cancellation_Analysis.pptx"
    prs.save(str(out_pptx))
    print(f"Saved 14-slide PowerPoint presentation to {out_pptx}")


if __name__ == "__main__":
    main()

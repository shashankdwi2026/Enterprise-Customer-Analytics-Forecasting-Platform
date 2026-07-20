import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.project_paths import GOLD_DIR, PROJECT_ROOT


DOCS_DIR = PROJECT_ROOT / "docs"
AUDIT_DIR = DOCS_DIR / "audit"
OUTPUT_DOCX = DOCS_DIR / "Enterprise_Customer_Analytics_Project_Documentation.docx"


BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
INK = RGBColor(33, 37, 41)
MUTED = RGBColor(89, 89, 89)
HEADER_FILL = "F2F4F7"
CALLOUT_FILL = "F4F6F9"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin_name, margin_value in [("top", top), ("start", start), ("bottom", bottom), ("end", end)]:
        node = tc_mar.find(qn(f"w:{margin_name}"))
        if node is None:
            node = OxmlElement(f"w:{margin_name}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(margin_value))
        node.set(qn("w:type"), "dxa")


def set_table_width(table, width_dxa=9360, indent_dxa=120):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(width_dxa))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), str(indent_dxa))
    tbl_ind.set(qn("w:type"), "dxa")


def set_cell_width(cell, width_dxa):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(width_dxa))
    tc_w.set(qn("w:type"), "dxa")


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def style_document(doc):
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = INK
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    for style_name, size, color, before, after in [
        ("Heading 1", 16, BLUE, 16, 8),
        ("Heading 2", 13, BLUE, 12, 6),
        ("Heading 3", 12, DARK_BLUE, 8, 4),
    ]:
        style = styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style.font.bold = True
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer_run = footer.add_run("Enterprise Customer Analytics Project")
    footer_run.font.size = Pt(9)
    footer_run.font.color.rgb = MUTED


def add_title(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run("Enterprise Customer Analytics & Forecasting Platform")
    run.font.name = "Calibri"
    run.font.size = Pt(24)
    run.font.bold = True
    run.font.color.rgb = RGBColor(11, 37, 69)

    subtitle = doc.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(12)
    run = subtitle.add_run("Project Documentation | Data Engineering, Analytics, Forecasting, Machine Learning, and Streamlit BI")
    run.font.size = Pt(11)
    run.font.color.rgb = MUTED

    meta = doc.add_table(rows=4, cols=2)
    meta.alignment = WD_TABLE_ALIGNMENT.LEFT
    meta.style = "Table Grid"
    set_table_width(meta)
    widths = [2200, 7160]
    rows = [
        ("Project Type", "End-to-end e-commerce analytics and forecasting platform"),
        ("Prepared On", date.today().isoformat()),
        ("Primary Audience", "Data Analyst, BI Analyst, Power BI Developer, and analytics engineering portfolio reviewers"),
        ("Repository", str(PROJECT_ROOT)),
    ]
    for row, values in zip(meta.rows, rows):
        for idx, value in enumerate(values):
            cell = row.cells[idx]
            cell.text = value
            set_cell_width(cell, widths[idx])
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if idx == 0:
                set_cell_shading(cell, HEADER_FILL)
                cell.paragraphs[0].runs[0].bold = True


def add_callout(doc, title, body):
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    set_table_width(table)
    cell = table.cell(0, 0)
    set_cell_shading(cell, CALLOUT_FILL)
    set_cell_margins(cell, top=120, bottom=120)
    p = cell.paragraphs[0]
    r = p.add_run(title)
    r.bold = True
    r.font.color.rgb = DARK_BLUE
    p.add_run(f" {body}")


def add_bullets(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def add_numbered(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Number")


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    set_table_width(table)
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    for idx, header in enumerate(headers):
        cell = hdr.cells[idx]
        cell.text = header
        set_cell_shading(cell, HEADER_FILL)
        set_cell_margins(cell)
        cell.paragraphs[0].runs[0].bold = True
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        if widths:
            set_cell_width(cell, widths[idx])
    for row_values in rows:
        row = table.add_row()
        for idx, value in enumerate(row_values):
            cell = row.cells[idx]
            cell.text = str(value)
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if widths:
                set_cell_width(cell, widths[idx])
    return table


def fmt_int(value):
    return f"{int(value):,}"


def fmt_money(value):
    return f"${float(value):,.0f}"


def fmt_pct(value):
    return f"{float(value) * 100:.1f}%"


def load_project_results():
    with (DOCS_DIR / "generation_manifest.json").open("r", encoding="utf-8") as f:
        manifest = json.load(f)
    with (PROJECT_ROOT / "outputs" / "reports" / "model_summary.json").open("r", encoding="utf-8") as f:
        model_summary = json.load(f)
    inventory = pd.read_csv(AUDIT_DIR / "data_inventory.csv")
    rules = pd.read_csv(AUDIT_DIR / "business_rule_validation.csv")
    kpis = pd.read_csv(GOLD_DIR / "executive_kpis.csv").iloc[0]
    forecast = pd.read_csv(GOLD_DIR / "sales_forecast.csv")
    churn_metrics = pd.read_csv(PROJECT_ROOT / "outputs" / "models" / "churn_model_metrics.csv")
    return manifest, model_summary, inventory, rules, kpis, forecast, churn_metrics


def build_document():
    manifest, model_summary, inventory, rules, kpis, forecast, churn_metrics = load_project_results()
    doc = Document()
    style_document(doc)
    add_title(doc)

    doc.add_heading("1. Executive Summary", level=1)
    doc.add_paragraph(
        "This project is an end-to-end enterprise e-commerce analytics platform designed to demonstrate practical data engineering, "
        "business intelligence, data-quality validation, feature engineering, predictive modeling, forecasting, and dashboarding skills."
    )
    add_callout(
        doc,
        "Project outcome:",
        "The project now includes generated enterprise-scale raw data, data audit outputs, business-ready gold datasets, churn prediction, sales forecasting, inventory recommendations, and a Streamlit executive dashboard.",
    )

    doc.add_heading("2. Business Problem", level=1)
    doc.add_paragraph(
        "The hypothetical e-commerce company wants to understand customer behavior, increase sales, reduce churn, optimize inventory, "
        "forecast future demand, and improve marketing campaign decisions."
    )
    add_bullets(
        doc,
        [
            "Identify high-value customers and customer segments.",
            "Detect customers who are likely to stop purchasing.",
            "Track sales trends by month, category, region, and campaign.",
            "Find products with high return rates or inventory gaps.",
            "Provide decision-ready KPIs through an interactive dashboard.",
        ],
    )

    doc.add_heading("3. Technology Stack", level=1)
    add_table(
        doc,
        ["Layer", "Technology", "How It Is Used"],
        [
            ("Data Generation", "Python, Faker", "Creates realistic relational e-commerce datasets with controlled data-quality issues."),
            ("Data Audit", "Python, CSV profiling", "Checks schema, row counts, keys, foreign keys, duplicate rows, nulls, date ranges, and business rules."),
            ("ETL", "PySpark script", "Optional silver-layer ETL for schema conversion, duplicate removal, parquet output, and rejected records."),
            ("Analytics Layer", "Pandas, NumPy", "Builds gold tables such as customer 360, sales summaries, campaign performance, and inventory recommendations."),
            ("Machine Learning", "Scikit-learn", "Trains churn classification models and produces customer churn risk scores."),
            ("Forecasting", "Linear Regression + seasonality", "Creates a six-month sales forecast for executive planning."),
            ("Dashboard", "Streamlit, Plotly", "Provides interactive KPI, trend, segment, churn, inventory, campaign, and data-quality views."),
            ("Documentation", "Word DOCX", "Summarizes project scope, methodology, results, technologies, and run instructions."),
        ],
        widths=[1800, 2100, 5460],
    )

    doc.add_heading("4. Data Architecture", level=1)
    doc.add_paragraph("The project follows a layered data architecture similar to a bronze, silver, and gold analytics model.")
    add_numbered(
        doc,
        [
            "Raw layer: synthetic source CSVs are generated and stored under data/raw.",
            "Audit layer: generated files are profiled and validated before downstream analysis.",
            "Silver layer: optional PySpark ETL script cleans and conforms raw data into parquet tables.",
            "Gold layer: pandas feature engineering creates analytical datasets for BI and modeling.",
            "Consumption layer: Streamlit dashboard reads gold datasets and model outputs.",
        ],
    )

    doc.add_heading("5. Generated Datasets", level=1)
    doc.add_paragraph(
        f"The portfolio profile generated {manifest['total_rows']:,} original rows across the main warehouse tables, covering "
        f"{manifest['date_range']['start']} through {manifest['date_range']['end']}."
    )
    important_tables = [
        ("Customers", "dim_customers.csv"),
        ("Products", "dim_products.csv"),
        ("Orders", "fact_orders.csv"),
        ("Order Items", "fact_order_items.csv"),
        ("Payments", "fact_payments.csv"),
        ("Shipping", "fact_shipping.csv"),
        ("Inventory", "fact_inventory.csv"),
        ("Website Clickstream", "fact_website_clicks.csv"),
        ("Reviews", "fact_product_reviews.csv"),
        ("Customer Support", "fact_customer_support.csv"),
    ]
    inventory_map = dict(zip(inventory["file_name"], inventory["row_count"]))
    add_table(
        doc,
        ["Dataset", "File", "Rows"],
        [(name, file_name, fmt_int(inventory_map.get(file_name, 0))) for name, file_name in important_tables],
        widths=[2200, 3900, 3260],
    )

    doc.add_heading("6. Data Audit and Validation", level=1)
    doc.add_paragraph(
        "Before EDA or modeling, the project validates whether the generated files are structurally correct and relationally consistent."
    )
    passed_fk = len(rules[(rules["status"] == "PASS") & (rules["severity"] == "Critical")])
    failed_rules = rules[rules["status"] == "FAIL"]
    add_callout(
        doc,
        "Audit result:",
        f"{len(rules)} business rules were checked. All critical foreign-key relationship checks passed, and {len(failed_rules)} controlled dirty-data checks failed as expected for cleaning practice.",
    )
    add_table(
        doc,
        ["Failed Rule", "Table", "Failures", "Failure Rate"],
        [
            (row["rule"], row["table_name"], fmt_int(row["failures"]), f"{row['failure_rate_pct']}%")
            for _, row in failed_rules.iterrows()
        ],
        widths=[4500, 2200, 1300, 1360],
    )
    doc.add_paragraph(
        "These failures are intentional and create a realistic cleaning workload: invalid quantities, payment mismatches, invalid delivery dates, invalid return dates, negative stock, and invalid review ratings."
    )

    doc.add_heading("7. Feature Engineering and Gold Layer", level=1)
    doc.add_paragraph("The gold layer converts transactional data into business-ready analytical datasets.")
    add_bullets(
        doc,
        [
            "Customer 360 with recency, frequency, monetary value, average order value, tenure, return rate, support tickets, ratings, and churn label.",
            "Sales summaries by month, product category, product, and region.",
            "Campaign performance with revenue, orders, budget, discount, and ROAS.",
            "Inventory recommendations using recent demand and current stock position.",
            "Product quality watchlist using return counts and return rate.",
        ],
    )
    add_table(
        doc,
        ["Gold Dataset", "Purpose"],
        [
            ("executive_kpis.csv", "Single-row KPI layer for top-level dashboard metrics."),
            ("customer_360.csv", "Customer-level analytical dataset for segmentation and churn modeling."),
            ("monthly_sales.csv", "Monthly time series for trend analysis and forecasting."),
            ("campaign_performance.csv", "Marketing campaign effectiveness analysis."),
            ("inventory_recommendations.csv", "Demand-informed inventory action list."),
            ("churn_predictions.csv", "Customer-level churn probabilities and risk bands."),
        ],
        widths=[3300, 6060],
    )

    doc.add_heading("8. Business KPI Results", level=1)
    add_table(
        doc,
        ["KPI", "Value"],
        [
            ("Total Revenue", fmt_money(kpis["total_revenue"])),
            ("Total Orders", fmt_int(kpis["total_orders"])),
            ("Total Customers", fmt_int(kpis["total_customers"])),
            ("Active Customers", fmt_int(kpis["active_customers"])),
            ("Average Order Value", fmt_money(kpis["average_order_value"])),
            ("Return Rate", fmt_pct(kpis["return_rate"])),
            ("Churn Rate", fmt_pct(kpis["churn_rate"])),
            ("Support Tickets", fmt_int(kpis["support_tickets"])),
        ],
        widths=[3600, 5760],
    )

    doc.add_heading("9. Predictive Modeling", level=1)
    doc.add_paragraph(
        "The machine-learning portion is intentionally focused. It demonstrates predictive capability while keeping the project aligned with Data Analyst, BI Analyst, and Power BI Developer roles."
    )
    add_table(
        doc,
        ["Model", "Accuracy", "Precision", "Recall", "F1 Score", "ROC-AUC"],
        [
            (
                row["model"],
                f"{row['accuracy']:.3f}",
                f"{row['precision']:.3f}",
                f"{row['recall']:.3f}",
                f"{row['f1_score']:.3f}",
                f"{row['roc_auc']:.3f}",
            )
            for _, row in churn_metrics.iterrows()
        ],
        widths=[2500, 1372, 1372, 1372, 1372, 1372],
    )
    doc.add_paragraph(
        f"The best churn model was {model_summary['best_churn_model']}. It produces customer-level churn probabilities and risk bands that can be used for retention targeting."
    )

    doc.add_heading("10. Sales Forecasting", level=1)
    metrics = model_summary["sales_forecast_metrics"]
    doc.add_paragraph(
        f"The forecasting layer uses {metrics['model']} to generate a six-month revenue forecast. Model performance was MAE {fmt_money(metrics['mae'])}, RMSE {fmt_money(metrics['rmse'])}, and MAPE {metrics['mape']:.2f}%."
    )
    add_table(
        doc,
        ["Forecast Month", "Forecast Revenue", "Model"],
        [(row["month"], fmt_money(row["forecast_revenue"]), row["model"]) for _, row in forecast.iterrows()],
        widths=[2400, 2600, 4360],
    )

    doc.add_heading("11. Streamlit Dashboard", level=1)
    doc.add_paragraph("The dashboard is built with Streamlit and Plotly and reads from the curated gold datasets.")
    add_bullets(
        doc,
        [
            "Executive KPIs: revenue, orders, customers, AOV, return rate, and churn rate.",
            "Sales tab: monthly trend, top categories, six-month forecast, and regional performance.",
            "Customers tab: RFM segment revenue and customer mix.",
            "Churn tab: churn risk bands, revenue at risk, retention priority list, and model metrics.",
            "Inventory tab: stock actions and largest stock gaps.",
            "Campaigns tab: spend vs revenue and top ROAS campaigns.",
            "Data Quality tab: failed validation checks, data inventory, and product quality watchlist.",
        ],
    )

    doc.add_heading("12. How to Run the Project", level=1)
    doc.add_paragraph("Run the full pipeline from the project root:")
    p = doc.add_paragraph()
    run = p.add_run("powershell -ExecutionPolicy Bypass -File scripts\\run_pipeline.ps1")
    run.font.name = "Consolas"
    run.font.size = Pt(10)
    doc.add_paragraph("Launch the dashboard:")
    p = doc.add_paragraph()
    run = p.add_run("powershell -ExecutionPolicy Bypass -File scripts\\run_dashboard.ps1")
    run.font.name = "Consolas"
    run.font.size = Pt(10)
    doc.add_paragraph("Dashboard URL:")
    p = doc.add_paragraph()
    run = p.add_run("http://127.0.0.1:8501")
    run.font.name = "Consolas"
    run.font.size = Pt(10)
    doc.add_paragraph(
        "PySpark is provided as an optional silver ETL path. It is separated into requirements-spark.txt because the local Spark wheel is large and needs enough free disk space."
    )

    doc.add_heading("13. Portfolio Skills Demonstrated", level=1)
    add_bullets(
        doc,
        [
            "Data generation and enterprise schema design.",
            "Relational data modeling with dimensions and facts.",
            "Data-quality auditing and business-rule validation.",
            "ETL design and optional PySpark processing.",
            "Feature engineering for customer, product, campaign, inventory, and forecasting use cases.",
            "Classification modeling, model evaluation, and customer scoring.",
            "Time-series forecasting baseline with business interpretation.",
            "Interactive BI dashboarding with Streamlit and Plotly.",
            "Clean project organization, reproducible scripts, and documentation.",
        ],
    )

    doc.add_heading("14. Business Recommendations", level=1)
    add_bullets(
        doc,
        [
            "Prioritize high-probability churn customers with strong historical monetary value for retention campaigns.",
            "Use the inventory recommendation table to increase stock for products with high recent demand and positive stock gaps.",
            "Investigate products with high return rates before increasing marketing spend or replenishment volume.",
            "Compare campaign ROAS and discount levels to identify campaigns that generate revenue without unnecessary margin erosion.",
            "Refresh the data audit after each pipeline run and track failed validation checks as data-quality KPIs.",
        ],
    )

    doc.add_paragraph()
    closing = doc.add_paragraph()
    closing.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = closing.add_run("End of Project Documentation")
    run.font.color.rgb = MUTED
    run.italic = True

    doc.save(OUTPUT_DOCX)
    print(OUTPUT_DOCX)


if __name__ == "__main__":
    build_document()

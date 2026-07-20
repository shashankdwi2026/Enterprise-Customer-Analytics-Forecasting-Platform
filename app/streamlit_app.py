from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_DIR = PROJECT_ROOT / "data" / "gold"
AUDIT_DIR = PROJECT_ROOT / "docs" / "audit"
MODEL_DIR = PROJECT_ROOT / "outputs" / "models"


st.set_page_config(page_title="Enterprise Customer Analytics", page_icon="📊", layout="wide")

st.markdown(
    """
    <style>
    .main .block-container {padding-top: 1.4rem; max-width: 1440px;}
    h1, h2, h3 {letter-spacing: 0;}
    [data-testid="stMetricValue"] {font-size: 1.8rem;}
    .status-card {
        border: 1px solid #d8dee9;
        border-radius: 8px;
        padding: 14px 16px;
        background: #ffffff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_csv(path):
    return pd.read_csv(path)


def require_gold_file(name):
    path = GOLD_DIR / name
    if not path.exists():
        st.error(f"Missing `{name}`. Run the project pipeline first.")
        st.stop()
    return load_csv(path)


def money(value):
    return f"${value:,.0f}"


def pct(value):
    return f"{value * 100:.1f}%"


st.title("Enterprise Customer Analytics & Forecasting Platform")
st.caption("Executive view across sales, customers, churn risk, inventory, campaigns, and data quality.")

executive = require_gold_file("executive_kpis.csv").iloc[0]
monthly_sales = require_gold_file("monthly_sales.csv")
category_sales = require_gold_file("category_sales.csv")
region_sales = require_gold_file("region_sales.csv")
customer_segments = require_gold_file("customer_segments.csv")
churn_predictions = require_gold_file("churn_predictions.csv")
sales_forecast = require_gold_file("sales_forecast.csv")
inventory = require_gold_file("inventory_recommendations.csv")
campaigns = require_gold_file("campaign_performance.csv")
product_quality = require_gold_file("product_quality.csv")

metric_cols = st.columns(6)
metric_cols[0].metric("Revenue", money(executive["total_revenue"]))
metric_cols[1].metric("Orders", f"{int(executive['total_orders']):,}")
metric_cols[2].metric("Customers", f"{int(executive['total_customers']):,}")
metric_cols[3].metric("AOV", money(executive["average_order_value"]))
metric_cols[4].metric("Return Rate", pct(executive["return_rate"]))
metric_cols[5].metric("Churn Rate", pct(executive["churn_rate"]))

tab_sales, tab_customers, tab_churn, tab_inventory, tab_campaigns, tab_quality = st.tabs(
    ["Sales", "Customers", "Churn", "Inventory", "Campaigns", "Data Quality"]
)

with tab_sales:
    left, right = st.columns([1.5, 1])
    with left:
        fig = px.line(monthly_sales, x="month", y="revenue", markers=True, title="Monthly Sales Trend")
        fig.update_layout(yaxis_tickprefix="$", xaxis_title="", yaxis_title="Revenue")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        top_categories = category_sales.head(10)
        fig = px.bar(top_categories, x="revenue", y="category_name", orientation="h", title="Top Categories by Revenue")
        fig.update_layout(yaxis_title="", xaxis_title="Revenue", xaxis_tickprefix="$", yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

    forecast_fig = px.bar(sales_forecast, x="month", y="forecast_revenue", title="Six-Month Sales Forecast")
    forecast_fig.update_layout(yaxis_tickprefix="$", xaxis_title="", yaxis_title="Forecast Revenue")
    st.plotly_chart(forecast_fig, use_container_width=True)

    st.dataframe(region_sales.head(15), use_container_width=True, hide_index=True)

with tab_customers:
    left, right = st.columns([1.2, 1])
    with left:
        fig = px.bar(customer_segments, x="rfm_segment", y="revenue", color="loyalty_tier", title="Revenue by Customer Segment")
        fig.update_layout(yaxis_tickprefix="$", xaxis_title="", yaxis_title="Revenue")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        segment_counts = customer_segments.groupby("rfm_segment", as_index=False)["customers"].sum()
        fig = px.pie(segment_counts, names="rfm_segment", values="customers", title="Customer Mix by RFM Segment")
        st.plotly_chart(fig, use_container_width=True)
    st.dataframe(customer_segments.sort_values("revenue", ascending=False), use_container_width=True, hide_index=True)

with tab_churn:
    risk_counts = churn_predictions.groupby("churn_risk_band", as_index=False).agg(customers=("customer_id", "count"), revenue_at_risk=("monetary_value", "sum"))
    left, right = st.columns([1, 1])
    with left:
        fig = px.bar(risk_counts, x="churn_risk_band", y="customers", color="churn_risk_band", title="Customers by Churn Risk")
        fig.update_layout(xaxis_title="", yaxis_title="Customers", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        fig = px.bar(risk_counts, x="churn_risk_band", y="revenue_at_risk", color="churn_risk_band", title="Revenue at Risk")
        fig.update_layout(xaxis_title="", yaxis_title="Revenue", yaxis_tickprefix="$", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Highest Priority Retention List")
    st.dataframe(
        churn_predictions.sort_values(["churn_probability", "monetary_value"], ascending=[False, False]).head(100),
        use_container_width=True,
        hide_index=True,
    )

    metrics_path = MODEL_DIR / "churn_model_metrics.csv"
    if metrics_path.exists():
        st.subheader("Model Performance")
        st.dataframe(load_csv(metrics_path), use_container_width=True, hide_index=True)

with tab_inventory:
    action_summary = inventory.groupby("action", as_index=False).agg(products=("product_id", "count"), total_stock_gap=("stock_gap", "sum"))
    left, right = st.columns([1, 1.2])
    with left:
        fig = px.bar(action_summary, x="action", y="products", color="action", title="Inventory Actions")
        fig.update_layout(xaxis_title="", yaxis_title="Products", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        high_gap = inventory.sort_values("stock_gap", ascending=False).head(20)
        fig = px.bar(high_gap, x="stock_gap", y="product_name", orientation="h", title="Largest Stock Gaps")
        fig.update_layout(yaxis_title="", xaxis_title="Units", yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    st.dataframe(inventory.head(100), use_container_width=True, hide_index=True)

with tab_campaigns:
    left, right = st.columns([1.3, 1])
    with left:
        fig = px.scatter(campaigns, x="budget", y="revenue", size="orders", color="campaign_type", hover_name="campaign_name", title="Campaign Spend vs Revenue")
        fig.update_layout(xaxis_tickprefix="$", yaxis_tickprefix="$")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        fig = px.bar(campaigns.sort_values("roas", ascending=False).head(10), x="roas", y="campaign_name", orientation="h", title="Top Campaigns by ROAS")
        fig.update_layout(yaxis_title="", xaxis_title="ROAS", yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    st.dataframe(campaigns.sort_values("revenue", ascending=False).head(50), use_container_width=True, hide_index=True)

with tab_quality:
    inventory_audit_path = AUDIT_DIR / "data_inventory.csv"
    rules_path = AUDIT_DIR / "business_rule_validation.csv"
    if inventory_audit_path.exists() and rules_path.exists():
        data_inventory = load_csv(inventory_audit_path)
        rules = load_csv(rules_path)
        c1, c2, c3 = st.columns(3)
        c1.metric("Tables Found", f"{(data_inventory['exists'] == 'yes').sum()} / {len(data_inventory)}")
        c2.metric("Business Rules", f"{len(rules):,}")
        c3.metric("Failed Rules", f"{(rules['status'] == 'FAIL').sum():,}")
        st.subheader("Failed Validation Checks")
        st.dataframe(rules[rules["status"] == "FAIL"], use_container_width=True, hide_index=True)
        st.subheader("Data Inventory")
        st.dataframe(data_inventory[["business_name", "file_name", "row_count", "column_count", "duplicate_primary_keys", "file_size_mb", "recommended_processing"]], use_container_width=True, hide_index=True)
    else:
        st.info("Audit outputs are not available yet.")

    st.subheader("Product Quality Watchlist")
    st.dataframe(product_quality.sort_values(["return_rate", "returns"], ascending=[False, False]).head(50), use_container_width=True, hide_index=True)


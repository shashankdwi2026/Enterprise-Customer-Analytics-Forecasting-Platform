import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.project_paths import GOLD_DIR, RAW_DIR, REPORT_DIR, ensure_project_dirs


ANALYSIS_END_DATE = pd.Timestamp("2026-06-30")
CHURN_DAYS = 120


def read_csv(name, parse_dates=None):
    return pd.read_csv(RAW_DIR / name, parse_dates=parse_dates or [], low_memory=False)


def write_csv(df, name):
    path = GOLD_DIR / name
    df.to_csv(path, index=False)
    print(f"Gold dataset written: {path} ({len(df):,} rows)")


def build_clean_inputs():
    customers = read_csv("dim_customers.csv", ["join_date"]).drop_duplicates("customer_id")
    products = read_csv("dim_products.csv", ["launch_date"]).drop_duplicates("product_id")
    categories = read_csv("dim_categories.csv").drop_duplicates("category_id")
    locations = read_csv("dim_locations.csv").drop_duplicates("location_id")
    campaigns = read_csv("dim_marketing_campaigns.csv", ["start_date", "end_date"]).drop_duplicates("campaign_id")
    orders = read_csv("fact_orders.csv", ["order_date"]).drop_duplicates("order_id")
    order_items = read_csv("fact_order_items.csv").drop_duplicates("order_item_id")
    payments = read_csv("fact_payments.csv", ["payment_date"]).drop_duplicates("payment_id")
    shipping = read_csv("fact_shipping.csv", ["ship_date", "estimated_delivery_date", "actual_delivery_date"]).drop_duplicates("shipment_id")
    returns = read_csv("fact_returns.csv", ["return_date"]).drop_duplicates("return_id")
    reviews = read_csv("fact_product_reviews.csv", ["review_date"]).drop_duplicates("review_id")
    inventory = read_csv("fact_inventory.csv", ["snapshot_date"]).drop_duplicates("inventory_id")
    support_path = RAW_DIR / "fact_customer_support.csv"
    support = read_csv("fact_customer_support.csv", ["ticket_created_date", "ticket_closed_date"]) if support_path.exists() else pd.DataFrame()

    orders = orders[(orders["order_date"] <= ANALYSIS_END_DATE) & (orders["order_status"].isin(["Completed", "Pending"]))]
    order_items = order_items[(pd.to_numeric(order_items["quantity"], errors="coerce") > 0)]
    order_items["quantity"] = pd.to_numeric(order_items["quantity"], errors="coerce")
    order_items["line_total"] = pd.to_numeric(order_items["line_total"], errors="coerce")
    order_items["unit_price"] = pd.to_numeric(order_items["unit_price"], errors="coerce")
    order_items["discount_pct"] = pd.to_numeric(order_items["discount_pct"], errors="coerce")

    products["selling_price"] = pd.to_numeric(products["selling_price"], errors="coerce")
    inventory["stock_on_hand"] = pd.to_numeric(inventory["stock_on_hand"], errors="coerce")
    reviews["rating"] = pd.to_numeric(reviews["rating"], errors="coerce")
    payments["amount"] = pd.to_numeric(payments["amount"], errors="coerce")

    return {
        "customers": customers,
        "products": products,
        "categories": categories,
        "locations": locations,
        "campaigns": campaigns,
        "orders": orders,
        "order_items": order_items,
        "payments": payments,
        "shipping": shipping,
        "returns": returns,
        "reviews": reviews,
        "inventory": inventory,
        "support": support,
    }


def build_gold():
    ensure_project_dirs()
    data = build_clean_inputs()
    customers = data["customers"]
    products = data["products"]
    categories = data["categories"]
    locations = data["locations"]
    campaigns = data["campaigns"]
    orders = data["orders"]
    order_items = data["order_items"]
    payments = data["payments"]
    shipping = data["shipping"]
    returns = data["returns"]
    reviews = data["reviews"]
    inventory = data["inventory"]
    support = data["support"]

    order_items_enriched = (
        order_items.merge(orders[["order_id", "customer_id", "order_date", "campaign_id", "location_id"]], on="order_id", how="inner")
        .merge(products[["product_id", "category_id", "product_name", "selling_price"]], on="product_id", how="left", suffixes=("", "_product"))
        .merge(categories[["category_id", "category_name"]], on="category_id", how="left")
    )
    order_items_enriched["month"] = order_items_enriched["order_date"].dt.to_period("M").astype(str)

    monthly_sales = (
        order_items_enriched.groupby("month", as_index=False)
        .agg(revenue=("line_total", "sum"), units_sold=("quantity", "sum"), orders=("order_id", "nunique"), customers=("customer_id", "nunique"))
        .sort_values("month")
    )
    monthly_sales["average_order_value"] = monthly_sales["revenue"] / monthly_sales["orders"]
    write_csv(monthly_sales, "monthly_sales.csv")

    category_sales = (
        order_items_enriched.groupby("category_name", as_index=False)
        .agg(revenue=("line_total", "sum"), units_sold=("quantity", "sum"), orders=("order_id", "nunique"))
        .sort_values("revenue", ascending=False)
    )
    write_csv(category_sales, "category_sales.csv")

    region_sales = (
        order_items_enriched.merge(locations[["location_id", "region", "state", "city"]], on="location_id", how="left")
        .groupby(["region", "state"], as_index=False)
        .agg(revenue=("line_total", "sum"), orders=("order_id", "nunique"), customers=("customer_id", "nunique"))
        .sort_values("revenue", ascending=False)
    )
    write_csv(region_sales, "region_sales.csv")

    product_sales = (
        order_items_enriched.groupby(["product_id", "product_name", "category_name"], as_index=False)
        .agg(revenue=("line_total", "sum"), units_sold=("quantity", "sum"), orders=("order_id", "nunique"))
        .sort_values("revenue", ascending=False)
    )
    write_csv(product_sales, "product_performance.csv")

    returns_summary = returns.groupby("product_id", as_index=False).agg(returns=("return_id", "count"), refund_amount=("refund_amount", "sum"))
    product_quality = product_sales.merge(returns_summary, on="product_id", how="left")
    product_quality[["returns", "refund_amount"]] = product_quality[["returns", "refund_amount"]].fillna(0)
    product_quality["return_rate"] = product_quality["returns"] / product_quality["orders"].replace(0, np.nan)
    write_csv(product_quality.sort_values("return_rate", ascending=False), "product_quality.csv")

    latest_inventory = inventory[inventory["snapshot_date"] == inventory["snapshot_date"].max()].copy()
    demand_30d = order_items_enriched[order_items_enriched["order_date"] >= ANALYSIS_END_DATE - pd.Timedelta(days=30)]
    demand_30d = demand_30d.groupby("product_id", as_index=False).agg(last_30d_units=("quantity", "sum"))
    inventory_recommendations = (
        latest_inventory.merge(products[["product_id", "product_name", "category_id"]], on="product_id", how="left")
        .merge(categories[["category_id", "category_name"]], on="category_id", how="left")
        .merge(demand_30d, on="product_id", how="left")
    )
    inventory_recommendations["last_30d_units"] = inventory_recommendations["last_30d_units"].fillna(0)
    inventory_recommendations["recommended_stock_next_month"] = np.ceil(inventory_recommendations["last_30d_units"] * 1.15).astype(int)
    inventory_recommendations["stock_gap"] = inventory_recommendations["recommended_stock_next_month"] - inventory_recommendations["stock_on_hand"].fillna(0)
    inventory_recommendations["action"] = np.select(
        [inventory_recommendations["stock_gap"] > 50, inventory_recommendations["stock_gap"] > 0, inventory_recommendations["stock_gap"] < -100],
        ["Increase Stock", "Monitor", "Reduce Overstock"],
        default="Stable",
    )
    write_csv(inventory_recommendations.sort_values("stock_gap", ascending=False), "inventory_recommendations.csv")

    campaign_perf = (
        orders[orders["campaign_id"].notna() & (orders["campaign_id"] != "")]
        .merge(campaigns, on="campaign_id", how="left")
        .groupby(["campaign_id", "campaign_name", "campaign_type", "target_segment"], as_index=False)
        .agg(orders=("order_id", "nunique"), revenue=("total_amount", "sum"), budget=("budget", "max"), avg_discount=("discount_pct", "mean"))
    )
    campaign_perf["roas"] = campaign_perf["revenue"] / campaign_perf["budget"].replace(0, np.nan)
    write_csv(campaign_perf.sort_values("revenue", ascending=False), "campaign_performance.csv")

    customer_orders = (
        orders.merge(order_items.groupby("order_id", as_index=False).agg(valid_order_revenue=("line_total", "sum")), on="order_id", how="left")
        .groupby("customer_id", as_index=False)
        .agg(
            first_order_date=("order_date", "min"),
            last_order_date=("order_date", "max"),
            frequency=("order_id", "nunique"),
            monetary_value=("valid_order_revenue", "sum"),
            average_order_value=("valid_order_revenue", "mean"),
        )
    )
    customer_orders["recency_days"] = (ANALYSIS_END_DATE - customer_orders["last_order_date"]).dt.days
    customer_orders["customer_tenure_days"] = (ANALYSIS_END_DATE - customer_orders["first_order_date"]).dt.days

    customer_returns = returns.groupby("customer_id", as_index=False).agg(return_count=("return_id", "count"), refund_amount=("refund_amount", "sum"))
    customer_reviews = reviews[(reviews["rating"] >= 1) & (reviews["rating"] <= 5)].groupby("customer_id", as_index=False).agg(avg_rating=("rating", "mean"), review_count=("review_id", "count"))
    customer_support = (
        support.groupby("customer_id", as_index=False).agg(support_tickets=("support_ticket_id", "count"), avg_satisfaction=("satisfaction_score", "mean"))
        if not support.empty
        else pd.DataFrame(columns=["customer_id", "support_tickets", "avg_satisfaction"])
    )
    customer_360 = (
        customers.merge(customer_orders, on="customer_id", how="left")
        .merge(customer_returns, on="customer_id", how="left")
        .merge(customer_reviews, on="customer_id", how="left")
        .merge(customer_support, on="customer_id", how="left")
    )
    for col in ["frequency", "monetary_value", "average_order_value", "return_count", "refund_amount", "review_count", "support_tickets"]:
        customer_360[col] = customer_360[col].fillna(0)
    customer_360["return_rate"] = customer_360["return_count"] / customer_360["frequency"].replace(0, np.nan)
    customer_360["return_rate"] = customer_360["return_rate"].fillna(0)
    customer_360["recency_days"] = customer_360["recency_days"].fillna(9999)
    customer_360["customer_tenure_days"] = customer_360["customer_tenure_days"].fillna(0)
    customer_360["churn_label"] = (customer_360["recency_days"] > CHURN_DAYS).astype(int)
    customer_360["rfm_segment"] = pd.cut(
        customer_360["monetary_value"].rank(pct=True),
        bins=[0, 0.5, 0.8, 0.95, 1.0],
        labels=["Low Value", "Core", "High Value", "VIP"],
        include_lowest=True,
    ).astype(str)
    write_csv(customer_360, "customer_360.csv")

    segment_summary = (
        customer_360.groupby(["rfm_segment", "loyalty_tier"], as_index=False)
        .agg(customers=("customer_id", "nunique"), revenue=("monetary_value", "sum"), avg_recency=("recency_days", "mean"), churn_rate=("churn_label", "mean"))
        .sort_values("revenue", ascending=False)
    )
    write_csv(segment_summary, "customer_segments.csv")

    executive_kpis = pd.DataFrame(
        [
            {
                "total_revenue": float(order_items_enriched["line_total"].sum()),
                "total_orders": int(orders["order_id"].nunique()),
                "total_customers": int(customers["customer_id"].nunique()),
                "active_customers": int(customer_360[customer_360["frequency"] > 0]["customer_id"].nunique()),
                "average_order_value": float(order_items_enriched["line_total"].sum() / orders["order_id"].nunique()),
                "return_rate": float(len(returns) / max(len(order_items), 1)),
                "churn_rate": float(customer_360["churn_label"].mean()),
                "support_tickets": int(len(support)),
            }
        ]
    )
    write_csv(executive_kpis, "executive_kpis.csv")

    summary = {
        "gold_build_completed": pd.Timestamp.now().isoformat(),
        "gold_tables": sorted(path.name for path in GOLD_DIR.glob("*.csv")),
    }
    (REPORT_DIR / "gold_layer_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    build_gold()


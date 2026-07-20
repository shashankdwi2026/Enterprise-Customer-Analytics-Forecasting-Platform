from pyspark.sql import SparkSession
from pyspark.sql.functions import col, current_timestamp, lit, to_date

from src.project_paths import RAW_DIR, REJECTED_DIR, SILVER_DIR, ensure_project_dirs


TABLE_KEYS = {
    "dim_customers": "customer_id",
    "dim_categories": "category_id",
    "dim_date": "date_id",
    "dim_devices": "device_id",
    "dim_locations": "location_id",
    "dim_marketing_campaigns": "campaign_id",
    "dim_payment_methods": "payment_method_id",
    "dim_products": "product_id",
    "dim_shipping_methods": "shipping_method_id",
    "dim_suppliers": "supplier_id",
    "fact_orders": "order_id",
    "fact_order_items": "order_item_id",
    "fact_payments": "payment_id",
    "fact_shipping": "shipment_id",
    "fact_returns": "return_id",
    "fact_inventory": "inventory_id",
    "fact_website_clicks": "click_id",
    "fact_product_reviews": "review_id",
    "fact_customer_support": "support_ticket_id",
}


NUMERIC_COLUMNS = {
    "dim_customers": ["age", "income", "is_email_subscribed"],
    "dim_products": ["cost_price", "selling_price", "is_active", "product_rating_baseline"],
    "dim_marketing_campaigns": ["discount_pct", "budget"],
    "fact_orders": ["subtotal", "discount_amount", "tax_amount", "shipping_fee", "total_amount"],
    "fact_order_items": ["quantity", "unit_price", "discount_pct", "line_total"],
    "fact_payments": ["amount"],
    "fact_shipping": ["shipping_cost"],
    "fact_returns": ["refund_amount"],
    "fact_inventory": ["stock_on_hand", "reorder_point", "units_ordered_from_supplier", "stockout_flag"],
    "fact_product_reviews": ["rating"],
    "fact_customer_support": ["satisfaction_score", "first_response_hours", "resolution_hours"],
}

DATE_COLUMNS = {
    "dim_customers": ["join_date"],
    "dim_products": ["launch_date"],
    "dim_date": ["date"],
    "dim_marketing_campaigns": ["start_date", "end_date"],
    "fact_orders": ["order_date"],
    "fact_payments": ["payment_date"],
    "fact_shipping": ["ship_date", "estimated_delivery_date", "actual_delivery_date"],
    "fact_returns": ["return_date"],
    "fact_inventory": ["snapshot_date"],
    "fact_website_clicks": ["event_date"],
    "fact_product_reviews": ["review_date"],
    "fact_customer_support": ["ticket_created_date", "ticket_closed_date"],
}


def clean_table(spark, table_name):
    path = RAW_DIR / f"{table_name}.csv"
    if not path.exists():
        print(f"Skipping missing table: {table_name}")
        return
    df = spark.read.option("header", True).option("multiLine", False).csv(str(path))
    df = df.dropDuplicates()
    key = TABLE_KEYS[table_name]
    rejected = df.filter(col(key).isNull() | (col(key) == ""))
    clean = df.filter(col(key).isNotNull() & (col(key) != "")).dropDuplicates([key])

    for column_name in NUMERIC_COLUMNS.get(table_name, []):
        if column_name in clean.columns:
            clean = clean.withColumn(column_name, col(column_name).cast("double"))
    for column_name in DATE_COLUMNS.get(table_name, []):
        if column_name in clean.columns:
            clean = clean.withColumn(column_name, to_date(col(column_name)))

    clean = clean.withColumn("_ingested_at", current_timestamp()).withColumn("_source_file", lit(path.name))
    clean.write.mode("overwrite").parquet(str(SILVER_DIR / table_name))

    if rejected.count() > 0:
        rejected.write.mode("overwrite").option("header", True).csv(str(REJECTED_DIR / f"{table_name}_missing_key"))

    print(f"Silver table written: {table_name} ({clean.count():,} rows)")


def main():
    ensure_project_dirs()
    spark = (
        SparkSession.builder.appName("enterprise_customer_analytics_silver_etl")
        .master("local[*]")
        .config("spark.sql.shuffle.partitions", "8")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    for table in TABLE_KEYS:
        clean_table(spark, table)
    spark.stop()


if __name__ == "__main__":
    main()

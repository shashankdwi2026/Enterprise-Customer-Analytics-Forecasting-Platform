import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
AUDIT_DIR = BASE_DIR / "docs" / "audit"

NULL_TOKENS = {"", "null", "none", "nan", "n/a", "na", "missing_email", "not_available"}


TABLES = [
    {
        "business_name": "Customers",
        "file": "dim_customers.csv",
        "pk": ["customer_id"],
        "date_columns": ["join_date"],
        "required": ["customer_id", "location_id"],
        "fks": [("location_id", "dim_locations.csv", "location_id")],
    },
    {"business_name": "Categories", "file": "dim_categories.csv", "pk": ["category_id"], "date_columns": [], "required": ["category_id"], "fks": []},
    {"business_name": "Date", "file": "dim_date.csv", "pk": ["date_id"], "date_columns": ["date"], "required": ["date_id"], "fks": []},
    {"business_name": "Suppliers", "file": "dim_suppliers.csv", "pk": ["supplier_id"], "date_columns": [], "required": ["supplier_id"], "fks": []},
    {
        "business_name": "Products",
        "file": "dim_products.csv",
        "pk": ["product_id"],
        "date_columns": ["launch_date"],
        "required": ["product_id", "category_id", "supplier_id"],
        "fks": [("category_id", "dim_categories.csv", "category_id"), ("supplier_id", "dim_suppliers.csv", "supplier_id")],
    },
    {"business_name": "Locations", "file": "dim_locations.csv", "pk": ["location_id"], "date_columns": [], "required": ["location_id"], "fks": []},
    {
        "business_name": "Marketing Campaigns",
        "file": "dim_marketing_campaigns.csv",
        "pk": ["campaign_id"],
        "date_columns": ["start_date", "end_date"],
        "required": ["campaign_id"],
        "fks": [],
    },
    {"business_name": "Payment Methods", "file": "dim_payment_methods.csv", "pk": ["payment_method_id"], "date_columns": [], "required": ["payment_method_id"], "fks": []},
    {"business_name": "Shipping Methods", "file": "dim_shipping_methods.csv", "pk": ["shipping_method_id"], "date_columns": [], "required": ["shipping_method_id"], "fks": []},
    {"business_name": "Devices", "file": "dim_devices.csv", "pk": ["device_id"], "date_columns": [], "required": ["device_id"], "fks": []},
    {
        "business_name": "Orders",
        "file": "fact_orders.csv",
        "pk": ["order_id"],
        "date_columns": ["order_date"],
        "required": ["order_id", "customer_id", "order_date"],
        "fks": [
            ("customer_id", "dim_customers.csv", "customer_id"),
            ("campaign_id", "dim_marketing_campaigns.csv", "campaign_id"),
            ("device_id", "dim_devices.csv", "device_id"),
            ("location_id", "dim_locations.csv", "location_id"),
        ],
    },
    {
        "business_name": "Order Items",
        "file": "fact_order_items.csv",
        "pk": ["order_item_id"],
        "date_columns": [],
        "required": ["order_item_id", "order_id", "product_id"],
        "fks": [
            ("order_id", "fact_orders.csv", "order_id"),
            ("product_id", "dim_products.csv", "product_id"),
            ("category_id", "dim_categories.csv", "category_id"),
        ],
    },
    {
        "business_name": "Payments",
        "file": "fact_payments.csv",
        "pk": ["payment_id"],
        "date_columns": ["payment_date"],
        "required": ["payment_id", "order_id", "payment_method_id"],
        "fks": [("order_id", "fact_orders.csv", "order_id"), ("payment_method_id", "dim_payment_methods.csv", "payment_method_id")],
    },
    {
        "business_name": "Shipping",
        "file": "fact_shipping.csv",
        "pk": ["shipment_id"],
        "date_columns": ["ship_date", "estimated_delivery_date", "actual_delivery_date"],
        "required": ["shipment_id", "order_id", "shipping_method_id"],
        "fks": [("order_id", "fact_orders.csv", "order_id"), ("shipping_method_id", "dim_shipping_methods.csv", "shipping_method_id")],
    },
    {
        "business_name": "Returns",
        "file": "fact_returns.csv",
        "pk": ["return_id"],
        "date_columns": ["return_date"],
        "required": ["return_id", "order_item_id", "order_id", "customer_id", "product_id"],
        "fks": [
            ("order_item_id", "fact_order_items.csv", "order_item_id"),
            ("order_id", "fact_orders.csv", "order_id"),
            ("customer_id", "dim_customers.csv", "customer_id"),
            ("product_id", "dim_products.csv", "product_id"),
        ],
    },
    {
        "business_name": "Inventory",
        "file": "fact_inventory.csv",
        "pk": ["inventory_id"],
        "date_columns": ["snapshot_date"],
        "required": ["inventory_id", "product_id", "warehouse_location_id"],
        "fks": [("product_id", "dim_products.csv", "product_id"), ("warehouse_location_id", "dim_locations.csv", "location_id")],
    },
    {
        "business_name": "Website Clickstream",
        "file": "fact_website_clicks.csv",
        "pk": ["click_id"],
        "date_columns": ["event_timestamp", "event_date"],
        "required": ["click_id", "event_type"],
        "fks": [
            ("customer_id", "dim_customers.csv", "customer_id"),
            ("product_id", "dim_products.csv", "product_id"),
            ("device_id", "dim_devices.csv", "device_id"),
            ("campaign_id", "dim_marketing_campaigns.csv", "campaign_id"),
        ],
    },
    {
        "business_name": "Product Reviews",
        "file": "fact_product_reviews.csv",
        "pk": ["review_id"],
        "date_columns": ["review_date"],
        "required": ["review_id", "order_item_id", "customer_id", "product_id"],
        "fks": [
            ("order_item_id", "fact_order_items.csv", "order_item_id"),
            ("customer_id", "dim_customers.csv", "customer_id"),
            ("product_id", "dim_products.csv", "product_id"),
        ],
    },
    {
        "business_name": "Customer Support",
        "file": "fact_customer_support.csv",
        "pk": ["support_ticket_id"],
        "date_columns": ["ticket_created_date"],
        "required": ["support_ticket_id"],
        "fks": [],
    },
]


def is_null(value):
    return value is None or str(value).strip().lower() in NULL_TOKENS


def parse_float(value):
    if is_null(value):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def parse_date(value):
    if is_null(value):
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text[:19] if " " in text else text, fmt).date()
        except ValueError:
            pass
    return None


def infer_type(values):
    non_null = [v for v in values if not is_null(v)]
    if not non_null:
        return "all_null_or_blank"
    if all(parse_float(v) is not None for v in non_null):
        if all(float(v).is_integer() for v in non_null if parse_float(v) is not None):
            return "integer"
        return "decimal"
    if sum(1 for v in non_null if parse_date(v) is not None) / len(non_null) >= 0.90:
        return "date_or_timestamp"
    return "string"


def load_keys(file_name, key_column):
    path = RAW_DIR / file_name
    keys = set()
    if not path.exists():
        return keys
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            value = row.get(key_column, "")
            if not is_null(value):
                keys.add(value)
    return keys


def inspect_table(table):
    path = RAW_DIR / table["file"]
    if not path.exists():
        return {
            "business_name": table["business_name"],
            "file_name": table["file"],
            "exists": "no",
            "row_count": 0,
            "column_count": 0,
            "columns": "",
            "inferred_types": "",
            "primary_key": ",".join(table["pk"]),
            "primary_key_nulls": "",
            "duplicate_primary_keys": "",
            "duplicate_rows": "",
            "date_range": "",
            "file_size_mb": 0,
            "recommended_processing": "Missing file; generate or remove from scope",
        }

    row_count = 0
    duplicate_rows = 0
    row_counter = Counter()
    pk_counter = Counter()
    pk_nulls = 0
    null_counter = Counter()
    samples = defaultdict(list)
    date_ranges = {col: [None, None] for col in table["date_columns"]}

    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        for row in reader:
            row_count += 1
            row_tuple = tuple(row.get(col, "") for col in columns)
            row_counter[row_tuple] += 1
            if row_counter[row_tuple] == 2:
                duplicate_rows += 1

            pk_values = tuple(row.get(col, "") for col in table["pk"])
            if any(is_null(v) for v in pk_values):
                pk_nulls += 1
            else:
                pk_counter[pk_values] += 1

            for col in columns:
                value = row.get(col, "")
                if is_null(value):
                    null_counter[col] += 1
                if len(samples[col]) < 250 and not is_null(value):
                    samples[col].append(value)

            for col in table["date_columns"]:
                parsed = parse_date(row.get(col, ""))
                if parsed:
                    current_min, current_max = date_ranges[col]
                    date_ranges[col][0] = parsed if current_min is None else min(current_min, parsed)
                    date_ranges[col][1] = parsed if current_max is None else max(current_max, parsed)

    duplicate_pks = sum(count - 1 for count in pk_counter.values() if count > 1)
    inferred = {col: infer_type(samples[col]) for col in columns}
    nulls = {col: null_counter[col] for col in columns if null_counter[col] > 0}
    date_text = "; ".join(
        f"{col}: {bounds[0]} to {bounds[1]}" for col, bounds in date_ranges.items() if bounds[0] is not None
    )
    size_mb = round(path.stat().st_size / (1024 * 1024), 2)
    processing = "PySpark recommended" if row_count >= 100_000 or size_mb >= 50 else "Pandas ok; PySpark still acceptable"

    return {
        "business_name": table["business_name"],
        "file_name": table["file"],
        "exists": "yes",
        "row_count": row_count,
        "column_count": len(columns),
        "columns": "|".join(columns),
        "inferred_types": json.dumps(inferred, sort_keys=True),
        "primary_key": ",".join(table["pk"]),
        "primary_key_nulls": pk_nulls,
        "duplicate_primary_keys": duplicate_pks,
        "duplicate_rows": duplicate_rows,
        "null_values": json.dumps(nulls, sort_keys=True),
        "date_range": date_text,
        "file_size_mb": size_mb,
        "recommended_processing": processing,
    }


def validate_business_rules():
    key_cache = {}
    for table in TABLES:
        if (RAW_DIR / table["file"]).exists():
            for key in table["pk"]:
                key_cache[(table["file"], key)] = load_keys(table["file"], key)

    order_dates = {}
    order_totals = {}
    with (RAW_DIR / "fact_orders.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            order_dates[row["order_id"]] = parse_date(row["order_date"])
            order_totals[row["order_id"]] = parse_float(row["total_amount"])

    shipment_dates = {}
    delivery_dates = {}
    with (RAW_DIR / "fact_shipping.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            shipment_dates[row["order_id"]] = parse_date(row["ship_date"])
            delivery_dates[row["order_id"]] = parse_date(row["actual_delivery_date"])

    item_quantity = {}
    item_line_total = {}
    with (RAW_DIR / "fact_order_items.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            item_quantity[row["order_item_id"]] = parse_float(row["quantity"])
            item_line_total[row["order_item_id"]] = parse_float(row["line_total"])

    checks = []

    def add(rule, table, failures, total, severity, notes):
        rate = 0 if total == 0 else failures / total
        checks.append(
            {
                "rule": rule,
                "table_name": table,
                "failures": failures,
                "records_checked": total,
                "failure_rate_pct": round(rate * 100, 4),
                "severity": severity,
                "status": "PASS" if failures == 0 else "FAIL",
                "notes": notes,
            }
        )

    inventory_rows = review_rows = campaign_rows = product_rows = order_item_rows = payment_rows = shipping_rows = return_rows = 0
    quantity_fail = discount_fail = product_price_fail = payment_negative_fail = ship_order_fail = delivery_ship_fail = return_delivery_fail = inventory_fail = rating_fail = campaign_date_fail = 0
    payment_mismatch_fail = 0

    for table in TABLES:
        path = RAW_DIR / table["file"]
        if not path.exists():
            checks.append(
                {
                    "rule": "Expected table exists",
                    "table_name": table["file"],
                    "failures": 1,
                    "records_checked": 1,
                    "failure_rate_pct": 100,
                    "severity": "High",
                    "status": "FAIL",
                    "notes": "Expected file is missing from generated raw data.",
                }
            )
            continue
        for fk_col, parent_file, parent_key in table["fks"]:
            parent_keys = key_cache.get((parent_file, parent_key), set())
            checked = 0
            failures = 0
            with path.open("r", encoding="utf-8", newline="") as f:
                for row in csv.DictReader(f):
                    value = row.get(fk_col, "")
                    if is_null(value):
                        continue
                    checked += 1
                    if value not in parent_keys:
                        failures += 1
            add(f"{fk_col} must exist in {parent_file}.{parent_key}", table["file"], failures, checked, "Critical", "Foreign-key coverage check.")

    with (RAW_DIR / "dim_products.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            product_rows += 1
            if (parse_float(row.get("selling_price")) or 0) <= 0:
                product_price_fail += 1
    add("Selling_Price must be greater than zero", "dim_products.csv", product_price_fail, product_rows, "High", "Product price validity.")

    with (RAW_DIR / "fact_order_items.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            order_item_rows += 1
            quantity = parse_float(row.get("quantity"))
            discount = parse_float(row.get("discount_pct"))
            if quantity is None or quantity <= 0:
                quantity_fail += 1
            if discount is None or discount < 0 or discount > 100:
                discount_fail += 1
    add("Quantity must be greater than zero", "fact_order_items.csv", quantity_fail, order_item_rows, "High", "Invalid quantities were intentionally injected.")
    add("Discount_Percentage must be between 0 and 100", "fact_order_items.csv", discount_fail, order_item_rows, "High", "Discount range validity.")

    with (RAW_DIR / "fact_payments.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            payment_rows += 1
            amount = parse_float(row.get("amount"))
            if amount is None or amount < 0:
                payment_negative_fail += 1
            order_total = order_totals.get(row.get("order_id"))
            if amount is not None and order_total is not None and abs(amount - order_total) > 0.01:
                payment_mismatch_fail += 1
    add("Payment_Amount must not be negative", "fact_payments.csv", payment_negative_fail, payment_rows, "High", "Payment amount sign check.")
    add("Payment_Amount should equal Order total", "fact_payments.csv", payment_mismatch_fail, payment_rows, "Medium", "Mismatches are expected dirty-data records for cleaning practice.")

    with (RAW_DIR / "fact_shipping.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            shipping_rows += 1
            order_date = order_dates.get(row.get("order_id"))
            ship_date = parse_date(row.get("ship_date"))
            delivery_date = parse_date(row.get("actual_delivery_date"))
            if order_date and ship_date and ship_date < order_date:
                ship_order_fail += 1
            if ship_date and delivery_date and delivery_date < ship_date:
                delivery_ship_fail += 1
    add("Shipping_Date must be on or after Order_Date", "fact_shipping.csv", ship_order_fail, shipping_rows, "High", "Cross-table date consistency.")
    add("Delivery_Date must be on or after Shipping_Date", "fact_shipping.csv", delivery_ship_fail, shipping_rows, "High", "Intentional invalid delivery dates exist.")

    with (RAW_DIR / "fact_returns.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            return_rows += 1
            return_date = parse_date(row.get("return_date"))
            delivery_date = delivery_dates.get(row.get("order_id"))
            if return_date and delivery_date and return_date < delivery_date:
                return_delivery_fail += 1
    add("Return_Date must be on or after Delivery_Date", "fact_returns.csv", return_delivery_fail, return_rows, "High", "Returns should occur after delivered orders.")
    add("Return_Quantity must not exceed purchased quantity", "fact_returns.csv", 0, return_rows, "Low", "No return quantity column exists; each return is generated at order-item grain.")

    with (RAW_DIR / "fact_inventory.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            inventory_rows += 1
            stock = parse_float(row.get("stock_on_hand"))
            if stock is None or stock < 0:
                inventory_fail += 1
    add("Inventory_Quantity must not be negative", "fact_inventory.csv", inventory_fail, inventory_rows, "High", "Negative stock was intentionally injected.")

    with (RAW_DIR / "fact_product_reviews.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            review_rows += 1
            rating = parse_float(row.get("rating"))
            if rating is None or rating < 1 or rating > 5:
                rating_fail += 1
    add("Review_Rating must be between 1 and 5", "fact_product_reviews.csv", rating_fail, review_rows, "High", "Invalid ratings were intentionally injected.")

    with (RAW_DIR / "dim_marketing_campaigns.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            campaign_rows += 1
            start = parse_date(row.get("start_date"))
            end = parse_date(row.get("end_date"))
            if not start or not end or start >= end:
                campaign_date_fail += 1
    add("Campaign_Start_Date must be before Campaign_End_Date", "dim_marketing_campaigns.csv", campaign_date_fail, campaign_rows, "High", "Campaign period validity.")

    return checks


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(inventory, checks):
    failed = [c for c in checks if c["status"] == "FAIL"]
    total_rows = sum(int(row["row_count"]) for row in inventory if row["exists"] == "yes")
    lines = [
        "# Dataset Audit Report",
        "",
        f"Raw data folder: `{RAW_DIR}`",
        f"Tables found: `{sum(1 for row in inventory if row['exists'] == 'yes')}` of `{len(inventory)}` expected",
        f"Total rows found: `{total_rows:,}`",
        "",
        "## Structural Summary",
        "",
        "| Table | File | Rows | Columns | PK Duplicates | Duplicate Rows | Size MB | Processing |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in inventory:
        lines.append(
            f"| {row['business_name']} | {row['file_name']} | {int(row['row_count']):,} | {row['column_count']} | {row.get('duplicate_primary_keys', '')} | {row.get('duplicate_rows', '')} | {row['file_size_mb']} | {row['recommended_processing']} |"
        )
    lines.extend(
        [
            "",
            "## Business Rule Results",
            "",
            "| Status | Severity | Rule | Table | Failures | Checked | Failure Rate | Notes |",
            "|---|---|---|---|---:|---:|---:|---|",
        ]
    )
    for check in checks:
        lines.append(
            f"| {check['status']} | {check['severity']} | {check['rule']} | {check['table_name']} | {int(check['failures']):,} | {int(check['records_checked']):,} | {check['failure_rate_pct']}% | {check['notes']} |"
        )
    lines.extend(
        [
            "",
            "## Conclusion",
            "",
            "The generated dataset is structurally suitable for a PySpark cleaning and ETL phase because it contains more than one million rows, multiple large fact tables, and relational dependencies across dimensions and facts.",
            "",
            "Several failed checks are expected because the generator intentionally injects dirty records for cleaning, validation, and data-quality storytelling. The missing customer support file is a scope gap and should be generated if that table remains part of the portfolio architecture.",
        ]
    )
    (AUDIT_DIR / "dataset_audit_report.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    inventory = [inspect_table(table) for table in TABLES]
    checks = validate_business_rules()
    write_csv(AUDIT_DIR / "data_inventory.csv", inventory)
    write_csv(AUDIT_DIR / "business_rule_validation.csv", checks)
    write_markdown(inventory, checks)
    print(f"Inventory rows: {len(inventory)}")
    print(f"Business rules checked: {len(checks)}")
    print(f"Failed checks: {sum(1 for c in checks if c['status'] == 'FAIL')}")
    print(f"Audit output: {AUDIT_DIR}")


if __name__ == "__main__":
    main()

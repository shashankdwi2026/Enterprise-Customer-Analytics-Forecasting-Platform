import argparse
import csv
import json
import math
import random
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from faker import Faker


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
DOCS_DIR = BASE_DIR / "docs"

START_DATE = date(2023, 1, 1)
END_DATE = date(2026, 6, 30)

PROFILES = {
    "starter": {
        "customers": 25_000,
        "products": 2_000,
        "orders": 80_000,
        "clicks": 180_000,
        "inventory_days": 10,
        "review_rate": 0.20,
        "return_rate": 0.11,
    },
    "portfolio": {
        "customers": 60_000,
        "products": 4_000,
        "orders": 200_000,
        "clicks": 500_000,
        "inventory_days": 30,
        "review_rate": 0.22,
        "return_rate": 0.12,
    },
    "large": {
        "customers": 100_000,
        "products": 8_000,
        "orders": 500_000,
        "clicks": 1_000_000,
        "inventory_days": 45,
        "review_rate": 0.20,
        "return_rate": 0.12,
    },
}

CATEGORIES = [
    ("CAT001", "Electronics", 0.16, 1.25),
    ("CAT002", "Fashion", 0.24, 1.10),
    ("CAT003", "Home & Kitchen", 0.12, 1.00),
    ("CAT004", "Beauty", 0.09, 0.90),
    ("CAT005", "Sports", 0.08, 1.05),
    ("CAT006", "Books", 0.05, 0.75),
    ("CAT007", "Toys", 0.07, 1.15),
    ("CAT008", "Grocery", 0.06, 0.70),
    ("CAT009", "Furniture", 0.05, 1.35),
    ("CAT010", "Automotive", 0.04, 1.20),
    ("CAT011", "Pet Supplies", 0.04, 0.85),
]

US_LOCATIONS = [
    ("LOC001", "New York", "NY", "Northeast"),
    ("LOC002", "Los Angeles", "CA", "West"),
    ("LOC003", "Chicago", "IL", "Midwest"),
    ("LOC004", "Houston", "TX", "South"),
    ("LOC005", "Phoenix", "AZ", "West"),
    ("LOC006", "Philadelphia", "PA", "Northeast"),
    ("LOC007", "San Antonio", "TX", "South"),
    ("LOC008", "San Diego", "CA", "West"),
    ("LOC009", "Dallas", "TX", "South"),
    ("LOC010", "San Jose", "CA", "West"),
    ("LOC011", "Austin", "TX", "South"),
    ("LOC012", "Jacksonville", "FL", "South"),
    ("LOC013", "Columbus", "OH", "Midwest"),
    ("LOC014", "Charlotte", "NC", "South"),
    ("LOC015", "Seattle", "WA", "West"),
    ("LOC016", "Denver", "CO", "West"),
    ("LOC017", "Boston", "MA", "Northeast"),
    ("LOC018", "Nashville", "TN", "South"),
    ("LOC019", "Detroit", "MI", "Midwest"),
    ("LOC020", "Atlanta", "GA", "South"),
]

PAYMENT_METHODS = [
    ("PAYM001", "Credit Card", 0.42),
    ("PAYM002", "Debit Card", 0.24),
    ("PAYM003", "PayPal", 0.14),
    ("PAYM004", "Buy Now Pay Later", 0.08),
    ("PAYM005", "Gift Card", 0.05),
    ("PAYM006", "Wallet", 0.07),
]

SHIPPING_METHODS = [
    ("SHIPM001", "Standard", 5, 0.48),
    ("SHIPM002", "Two-Day", 2, 0.26),
    ("SHIPM003", "Express", 1, 0.12),
    ("SHIPM004", "Same-Day", 0, 0.05),
    ("SHIPM005", "Economy", 7, 0.09),
]

DEVICES = [
    ("DEV001", "Mobile App", 0.44),
    ("DEV002", "Mobile Web", 0.25),
    ("DEV003", "Desktop", 0.24),
    ("DEV004", "Tablet", 0.07),
]

CLICK_EVENTS = [
    ("page_view", 0.40),
    ("product_view", 0.25),
    ("search", 0.12),
    ("add_to_cart", 0.09),
    ("checkout_start", 0.05),
    ("purchase", 0.03),
    ("wishlist", 0.03),
    ("support_click", 0.02),
    ("ad_click", 0.01),
]


@dataclass
class Product:
    product_id: str
    category_id: str
    category_name: str
    brand: str
    cost_price: float
    selling_price: float
    launch_date: date
    return_risk: float
    demand_score: float


def weighted_choice(items):
    values = [x[0] for x in items]
    weights = [x[-1] for x in items]
    return random.choices(values, weights=weights, k=1)[0]


def random_date(start, end):
    days = (end - start).days
    return start + timedelta(days=random.randint(0, days))


def seasonality_factor(day):
    holiday = 1.0
    if day.month in (11, 12):
        holiday += 0.45
    if day.month in (6, 7):
        holiday += 0.15
    weekly = 1.08 if day.weekday() in (5, 6) else 1.0
    trend = 1.0 + ((day - START_DATE).days / max((END_DATE - START_DATE).days, 1)) * 0.35
    return holiday * weekly * trend


def maybe_bad_email(email, issue_rate):
    if random.random() > issue_rate:
        return email
    return random.choice(["missing_email", "invalid-email", email.replace("@", ""), ""])


def maybe_bad_phone(phone, issue_rate):
    if random.random() > issue_rate:
        return phone
    return random.choice(["0000", "not_available", "", "123"])


def write_csv(path, fieldnames, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def reset_output(clean):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    if clean:
        for csv_file in RAW_DIR.glob("*.csv"):
            csv_file.unlink()


def build_dimensions(fake, profile):
    categories = [
        {
            "category_id": category_id,
            "category_name": name,
            "target_margin_pct": round(random.uniform(0.18, 0.48), 3),
            "base_return_rate": round(min(0.30, 0.04 + share * risk), 3),
        }
        for category_id, name, share, risk in CATEGORIES
    ]
    write_csv(RAW_DIR / "dim_categories.csv", categories[0].keys(), categories)

    locations = [
        {
            "location_id": location_id,
            "city": city,
            "state": state,
            "region": region,
            "country": "USA",
        }
        for location_id, city, state, region in US_LOCATIONS
    ]
    write_csv(RAW_DIR / "dim_locations.csv", locations[0].keys(), locations)

    suppliers = []
    for i in range(1, 151):
        suppliers.append(
            {
                "supplier_id": f"SUP{i:04d}",
                "supplier_name": fake.company(),
                "supplier_region": random.choice(["North America", "Asia Pacific", "Europe", "Latin America"]),
                "quality_rating": round(random.uniform(3.2, 5.0), 2),
                "average_lead_time_days": random.randint(4, 35),
            }
        )
    write_csv(RAW_DIR / "dim_suppliers.csv", suppliers[0].keys(), suppliers)

    date_rows = []
    current = START_DATE
    while current <= END_DATE:
        date_rows.append(
            {
                "date_id": current.strftime("%Y%m%d"),
                "date": current.isoformat(),
                "year": current.year,
                "quarter": math.ceil(current.month / 3),
                "month": current.month,
                "month_name": current.strftime("%B"),
                "week_of_year": int(current.strftime("%U")),
                "day_of_week": current.strftime("%A"),
                "is_weekend": int(current.weekday() >= 5),
                "is_holiday_season": int(current.month in (11, 12)),
            }
        )
        current += timedelta(days=1)
    write_csv(RAW_DIR / "dim_date.csv", date_rows[0].keys(), date_rows)

    payment_rows = [
        {"payment_method_id": pid, "payment_method": name, "expected_share": share}
        for pid, name, share in PAYMENT_METHODS
    ]
    write_csv(RAW_DIR / "dim_payment_methods.csv", payment_rows[0].keys(), payment_rows)

    shipping_rows = [
        {
            "shipping_method_id": sid,
            "shipping_method": name,
            "expected_delivery_days": days,
            "expected_share": share,
        }
        for sid, name, days, share in SHIPPING_METHODS
    ]
    write_csv(RAW_DIR / "dim_shipping_methods.csv", shipping_rows[0].keys(), shipping_rows)

    device_rows = [
        {"device_id": did, "device_type": name, "expected_share": share}
        for did, name, share in DEVICES
    ]
    write_csv(RAW_DIR / "dim_devices.csv", device_rows[0].keys(), device_rows)

    campaign_rows = []
    campaign_types = ["Email", "Paid Search", "Social", "Affiliate", "Loyalty", "Retargeting"]
    for i in range(1, 121):
        start = random_date(START_DATE, END_DATE - timedelta(days=30))
        duration = random.randint(7, 45)
        discount = random.choice([0, 5, 10, 12, 15, 20, 25, 30])
        campaign_rows.append(
            {
                "campaign_id": f"CAMP{i:04d}",
                "campaign_name": f"{random.choice(['Spring', 'Summer', 'Holiday', 'Flash', 'Loyalty', 'Clearance'])} {random.choice(campaign_types)} {i}",
                "campaign_type": random.choice(campaign_types),
                "start_date": start.isoformat(),
                "end_date": (start + timedelta(days=duration)).isoformat(),
                "target_segment": random.choice(["New", "Active", "At Risk", "High Value", "Bargain Seekers"]),
                "discount_pct": discount,
                "budget": round(random.uniform(8_000, 250_000), 2),
            }
        )
    write_csv(RAW_DIR / "dim_marketing_campaigns.csv", campaign_rows[0].keys(), campaign_rows)

    return locations, suppliers, campaign_rows


def generate_customers(fake, count, locations):
    loyalty_weights = [("Bronze", 0.52), ("Silver", 0.26), ("Gold", 0.15), ("Platinum", 0.07)]
    customer_ids = []
    customer_segments = {}
    path = RAW_DIR / "dim_customers.csv"
    fields = [
        "customer_id",
        "first_name",
        "last_name",
        "gender",
        "age",
        "income",
        "email",
        "phone",
        "location_id",
        "join_date",
        "loyalty_tier",
        "acquisition_channel",
        "is_email_subscribed",
    ]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i in range(1, count + 1):
            customer_id = f"CUST{i:07d}"
            age = random.randint(18, 78)
            income = max(18_000, int(random.gauss(78_000, 32_000)))
            loyalty = weighted_choice(loyalty_weights)
            row = {
                "customer_id": customer_id,
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "gender": random.choice(["Female", "Male", "Non-Binary", "Prefer Not To Say"]),
                "age": age if random.random() > 0.006 else random.choice([15, 101, ""]),
                "income": income if random.random() > 0.008 else random.choice([-5000, "", 9999999]),
                "email": maybe_bad_email(fake.email(), 0.012),
                "phone": maybe_bad_phone(fake.phone_number(), 0.01),
                "location_id": random.choice(locations)["location_id"],
                "join_date": random_date(date(2020, 1, 1), END_DATE).isoformat(),
                "loyalty_tier": loyalty,
                "acquisition_channel": random.choice(["Organic", "Paid Search", "Social", "Referral", "Affiliate", "Email"]),
                "is_email_subscribed": random.choice([1, 1, 1, 0]),
            }
            writer.writerow(row)
            customer_ids.append(customer_id)
            customer_segments[customer_id] = loyalty

            if random.random() < 0.002:
                writer.writerow(row)

    return customer_ids, customer_segments


def generate_products(fake, count, suppliers):
    products = []
    fields = [
        "product_id",
        "sku",
        "product_name",
        "category_id",
        "brand",
        "supplier_id",
        "cost_price",
        "selling_price",
        "launch_date",
        "is_active",
        "product_rating_baseline",
    ]
    with (RAW_DIR / "dim_products.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i in range(1, count + 1):
            category_id, category_name, _, category_risk = random.choices(
                CATEGORIES, weights=[c[2] for c in CATEGORIES], k=1
            )[0]
            cost = round(random.uniform(4, 450), 2)
            margin = random.uniform(1.22, 2.65)
            selling = round(cost * margin, 2)
            if random.random() < 0.005:
                selling = round(cost * random.uniform(0.60, 0.95), 2)
            product = Product(
                product_id=f"PROD{i:06d}",
                category_id=category_id,
                category_name=category_name,
                brand=fake.company().split()[0],
                cost_price=cost,
                selling_price=selling,
                launch_date=random_date(date(2021, 1, 1), END_DATE),
                return_risk=random.uniform(0.02, 0.12) * category_risk,
                demand_score=random.lognormvariate(0.3, 1.0),
            )
            products.append(product)
            writer.writerow(
                {
                    "product_id": product.product_id,
                    "sku": f"SKU-{i:06d}",
                    "product_name": f"{product.brand} {category_name} Item {i}",
                    "category_id": product.category_id,
                    "brand": product.brand,
                    "supplier_id": random.choice(suppliers)["supplier_id"],
                    "cost_price": product.cost_price,
                    "selling_price": product.selling_price,
                    "launch_date": product.launch_date.isoformat(),
                    "is_active": int(random.random() > 0.04),
                    "product_rating_baseline": round(random.uniform(3.1, 4.9), 2),
                }
            )
    return products


def generate_orders(profile, customer_ids, customer_segments, products, campaigns):
    orders = []
    order_items = []
    daily_sales = defaultdict(float)
    category_product_map = defaultdict(list)
    for product in products:
        category_product_map[product.category_id].append(product)

    product_weights = [p.demand_score for p in products]
    payment_ids = [(pid, share) for pid, _, share in PAYMENT_METHODS]
    shipping_ids = [(sid, share) for sid, _, _, share in SHIPPING_METHODS]
    device_ids = [(did, share) for did, _, share in DEVICES]
    campaign_ids = [c["campaign_id"] for c in campaigns]

    order_fields = [
        "order_id",
        "customer_id",
        "order_date",
        "date_id",
        "order_status",
        "campaign_id",
        "device_id",
        "location_id",
        "subtotal",
        "discount_amount",
        "tax_amount",
        "shipping_fee",
        "total_amount",
    ]
    item_fields = [
        "order_item_id",
        "order_id",
        "product_id",
        "category_id",
        "quantity",
        "unit_price",
        "discount_pct",
        "line_total",
    ]

    with (RAW_DIR / "fact_orders.csv").open("w", newline="", encoding="utf-8") as order_f, (
        RAW_DIR / "fact_order_items.csv"
    ).open("w", newline="", encoding="utf-8") as item_f:
        order_writer = csv.DictWriter(order_f, fieldnames=order_fields)
        item_writer = csv.DictWriter(item_f, fieldnames=item_fields)
        order_writer.writeheader()
        item_writer.writeheader()

        item_id = 1
        for i in range(1, profile["orders"] + 1):
            order_id = f"ORD{i:09d}"
            customer_id = random.choice(customer_ids)
            order_date = random_date(START_DATE, END_DATE)
            factor = seasonality_factor(order_date)
            if random.random() < 0.015:
                order_date = END_DATE + timedelta(days=random.randint(1, 60))
            campaign_id = random.choice(campaign_ids) if random.random() < 0.32 else ""
            device_id = weighted_choice(device_ids)
            shipping_method_id = weighted_choice(shipping_ids)
            payment_method_id = weighted_choice(payment_ids)
            item_count = min(8, max(1, int(random.expovariate(0.55))))
            subtotal = 0.0
            discount_amount = 0.0
            items_for_order = []

            for _ in range(item_count):
                product = random.choices(products, weights=product_weights, k=1)[0]
                qty = random.choices([1, 2, 3, 4, 5, -1], weights=[0.58, 0.25, 0.10, 0.04, 0.02, 0.01], k=1)[0]
                unit_price = product.selling_price
                discount_pct = random.choices(
                    [0, 5, 10, 15, 20, 25, 30, 60], weights=[0.46, 0.12, 0.16, 0.12, 0.07, 0.04, 0.02, 0.01], k=1
                )[0]
                line_total = round(qty * unit_price * (1 - discount_pct / 100), 2)
                subtotal += max(line_total, 0)
                discount_amount += max(qty, 0) * unit_price * discount_pct / 100
                item_row = {
                    "order_item_id": f"OI{item_id:010d}",
                    "order_id": order_id,
                    "product_id": product.product_id,
                    "category_id": product.category_id,
                    "quantity": qty,
                    "unit_price": unit_price,
                    "discount_pct": discount_pct,
                    "line_total": line_total,
                }
                item_writer.writerow(item_row)
                item_id += 1
                items_for_order.append((item_row, product, order_date))
                if qty > 0:
                    daily_sales[order_date.isoformat()] += line_total * factor

            tax_amount = round(subtotal * random.uniform(0.04, 0.095), 2)
            shipping_fee = round(random.choice([0, 4.99, 6.99, 9.99, 14.99]), 2)
            total_amount = round(subtotal + tax_amount + shipping_fee, 2)
            status = random.choices(
                ["Completed", "Completed", "Completed", "Cancelled", "Pending"], weights=[0.82, 0.06, 0.03, 0.06, 0.03], k=1
            )[0]
            order = {
                "order_id": order_id,
                "customer_id": customer_id,
                "order_date": order_date.isoformat(),
                "date_id": order_date.strftime("%Y%m%d"),
                "order_status": status,
                "campaign_id": campaign_id,
                "device_id": device_id,
                "location_id": f"LOC{random.randint(1, 20):03d}",
                "subtotal": round(subtotal, 2),
                "discount_amount": round(discount_amount, 2),
                "tax_amount": tax_amount,
                "shipping_fee": shipping_fee,
                "total_amount": total_amount,
            }
            order_writer.writerow(order)
            orders.append((order, shipping_method_id, payment_method_id, customer_segments[customer_id], items_for_order))

            if random.random() < 0.0015:
                order_writer.writerow(order)

    return orders, order_items, daily_sales


def generate_payments_and_shipping(orders):
    payment_fields = [
        "payment_id",
        "order_id",
        "payment_method_id",
        "payment_date",
        "payment_status",
        "amount",
        "currency",
    ]
    shipping_fields = [
        "shipment_id",
        "order_id",
        "shipping_method_id",
        "ship_date",
        "estimated_delivery_date",
        "actual_delivery_date",
        "shipping_status",
        "shipping_cost",
    ]
    method_days = {sid: days for sid, _, days, _ in SHIPPING_METHODS}
    with (RAW_DIR / "fact_payments.csv").open("w", newline="", encoding="utf-8") as pay_f, (
        RAW_DIR / "fact_shipping.csv"
    ).open("w", newline="", encoding="utf-8") as ship_f:
        pay_writer = csv.DictWriter(pay_f, fieldnames=payment_fields)
        ship_writer = csv.DictWriter(ship_f, fieldnames=shipping_fields)
        pay_writer.writeheader()
        ship_writer.writeheader()
        for i, (order, shipping_method_id, payment_method_id, _, _) in enumerate(orders, start=1):
            order_date = datetime.fromisoformat(order["order_date"]).date()
            total = float(order["total_amount"])
            currency = random.choices(["USD", "USD", "USD", "EUR", "US Dollars"], weights=[0.94, 0.02, 0.01, 0.02, 0.01], k=1)[0]
            pay_writer.writerow(
                {
                    "payment_id": f"PMT{i:09d}",
                    "order_id": order["order_id"],
                    "payment_method_id": payment_method_id,
                    "payment_date": (order_date + timedelta(days=random.choice([0, 0, 1, 2]))).isoformat(),
                    "payment_status": random.choices(["Paid", "Failed", "Refunded", "Pending"], [0.90, 0.035, 0.04, 0.025], k=1)[0],
                    "amount": total if random.random() > 0.006 else round(total * random.uniform(0.4, 1.4), 2),
                    "currency": currency,
                }
            )
            base_days = method_days[shipping_method_id]
            ship_date = order_date + timedelta(days=random.choice([0, 1, 1, 2]))
            estimated = ship_date + timedelta(days=base_days)
            delay = random.choices([0, 1, 2, 3, 5, 8], weights=[0.62, 0.18, 0.10, 0.05, 0.03, 0.02], k=1)[0]
            actual = estimated + timedelta(days=delay)
            if random.random() < 0.007:
                actual = order_date - timedelta(days=random.randint(1, 4))
            ship_writer.writerow(
                {
                    "shipment_id": f"SHP{i:09d}",
                    "order_id": order["order_id"],
                    "shipping_method_id": shipping_method_id,
                    "ship_date": ship_date.isoformat(),
                    "estimated_delivery_date": estimated.isoformat(),
                    "actual_delivery_date": actual.isoformat(),
                    "shipping_status": random.choices(["Delivered", "In Transit", "Lost", "Returned"], [0.88, 0.06, 0.01, 0.05], k=1)[0],
                    "shipping_cost": order["shipping_fee"],
                }
            )


def generate_returns_and_reviews(orders, profile):
    return_fields = [
        "return_id",
        "order_item_id",
        "order_id",
        "customer_id",
        "product_id",
        "return_date",
        "return_reason",
        "refund_amount",
        "return_status",
    ]
    review_fields = [
        "review_id",
        "order_item_id",
        "customer_id",
        "product_id",
        "review_date",
        "rating",
        "review_title",
        "review_text",
        "sentiment",
    ]
    return_reasons = ["Damaged", "Wrong Size", "Late Delivery", "Not As Described", "Changed Mind", "Defective"]
    review_titles = ["Great value", "Could be better", "Exactly what I needed", "Quality issue", "Fast delivery"]
    with (RAW_DIR / "fact_returns.csv").open("w", newline="", encoding="utf-8") as ret_f, (
        RAW_DIR / "fact_product_reviews.csv"
    ).open("w", newline="", encoding="utf-8") as rev_f:
        ret_writer = csv.DictWriter(ret_f, fieldnames=return_fields)
        rev_writer = csv.DictWriter(rev_f, fieldnames=review_fields)
        ret_writer.writeheader()
        rev_writer.writeheader()
        ret_id = 1
        rev_id = 1
        for order, _, _, loyalty, items in orders:
            customer_id = order["customer_id"]
            order_date = datetime.fromisoformat(order["order_date"]).date()
            loyalty_adjustment = {"Bronze": 1.10, "Silver": 1.00, "Gold": 0.90, "Platinum": 0.82}[loyalty]
            for item, product, _ in items:
                qty = int(item["quantity"])
                if qty <= 0:
                    continue
                return_probability = min(0.55, profile["return_rate"] * product.return_risk * loyalty_adjustment * 2.8)
                if random.random() < return_probability:
                    return_date = order_date + timedelta(days=random.randint(2, 45))
                    ret_writer.writerow(
                        {
                            "return_id": f"RET{ret_id:08d}",
                            "order_item_id": item["order_item_id"],
                            "order_id": item["order_id"],
                            "customer_id": customer_id,
                            "product_id": item["product_id"],
                            "return_date": return_date.isoformat(),
                            "return_reason": random.choice(return_reasons),
                            "refund_amount": item["line_total"],
                            "return_status": random.choice(["Approved", "Approved", "Rejected", "Pending"]),
                        }
                    )
                    ret_id += 1
                if random.random() < profile["review_rate"]:
                    rating = random.choices([1, 2, 3, 4, 5], weights=[0.05, 0.08, 0.16, 0.34, 0.37], k=1)[0]
                    sentiment = "Positive" if rating >= 4 else "Neutral" if rating == 3 else "Negative"
                    rev_writer.writerow(
                        {
                            "review_id": f"REV{rev_id:09d}",
                            "order_item_id": item["order_item_id"],
                            "customer_id": customer_id,
                            "product_id": item["product_id"],
                            "review_date": (order_date + timedelta(days=random.randint(3, 60))).isoformat(),
                            "rating": rating if random.random() > 0.005 else random.choice([0, 6, ""]),
                            "review_title": random.choice(review_titles),
                            "review_text": random.choice(
                                [
                                    "Useful product and delivery met expectations.",
                                    "The product worked well for the price.",
                                    "Packaging could improve but item was acceptable.",
                                    "I had an issue and support resolved it.",
                                    "Quality did not match the listing.",
                                ]
                            ),
                            "sentiment": sentiment,
                        }
                    )
                    rev_id += 1


def generate_inventory(products, profile):
    fields = [
        "inventory_id",
        "snapshot_date",
        "product_id",
        "warehouse_location_id",
        "stock_on_hand",
        "reorder_point",
        "units_ordered_from_supplier",
        "stockout_flag",
    ]
    snapshot_dates = [END_DATE - timedelta(days=i) for i in range(profile["inventory_days"])]
    with (RAW_DIR / "fact_inventory.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        inv_id = 1
        for snap in snapshot_dates:
            for product in products:
                reorder_point = int(20 + product.demand_score * random.uniform(4, 20))
                stock = max(0, int(random.gauss(reorder_point * 2.5, reorder_point)))
                if random.random() < 0.015:
                    stock = -random.randint(1, 20)
                writer.writerow(
                    {
                        "inventory_id": f"INV{inv_id:010d}",
                        "snapshot_date": snap.isoformat(),
                        "product_id": product.product_id,
                        "warehouse_location_id": f"LOC{random.randint(1, 20):03d}",
                        "stock_on_hand": stock,
                        "reorder_point": reorder_point,
                        "units_ordered_from_supplier": max(0, reorder_point * 3 - stock) if stock >= 0 else 0,
                        "stockout_flag": int(stock <= 0),
                    }
                )
                inv_id += 1


def generate_clickstream(profile, customer_ids, products):
    fields = [
        "click_id",
        "session_id",
        "customer_id",
        "event_timestamp",
        "event_date",
        "event_type",
        "product_id",
        "device_id",
        "traffic_source",
        "campaign_id",
        "page_url",
    ]
    device_ids = [(did, share) for did, _, share in DEVICES]
    event_types = [(event, share) for event, share in CLICK_EVENTS]
    traffic_sources = ["Organic", "Paid Search", "Social", "Email", "Direct", "Affiliate"]
    with (RAW_DIR / "fact_website_clicks.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i in range(1, profile["clicks"] + 1):
            event_date = random_date(START_DATE, END_DATE)
            timestamp = datetime.combine(event_date, datetime.min.time()) + timedelta(
                seconds=random.randint(0, 86_399)
            )
            event_type = weighted_choice(event_types)
            product = random.choice(products) if event_type in {"product_view", "add_to_cart", "purchase", "wishlist"} else None
            writer.writerow(
                {
                    "click_id": f"CLK{i:010d}",
                    "session_id": f"SES{random.randint(1, max(1, profile['clicks'] // 5)):010d}",
                    "customer_id": random.choice(customer_ids) if random.random() < 0.72 else "",
                    "event_timestamp": timestamp.isoformat(sep=" "),
                    "event_date": event_date.isoformat(),
                    "event_type": event_type,
                    "product_id": product.product_id if product else "",
                    "device_id": weighted_choice(device_ids),
                    "traffic_source": random.choice(traffic_sources),
                    "campaign_id": f"CAMP{random.randint(1, 120):04d}" if random.random() < 0.18 else "",
                    "page_url": random.choice(["/home", "/search", "/product", "/cart", "/checkout", "/support"]),
                }
            )


def write_data_dictionary():
    dictionary = [
        ("dim_customers", "customer_id", "Primary customer key"),
        ("dim_customers", "loyalty_tier", "Bronze, Silver, Gold, or Platinum customer tier"),
        ("dim_products", "product_id", "Primary product key"),
        ("dim_products", "cost_price", "Supplier cost before discounts and taxes"),
        ("dim_products", "selling_price", "Listed sales price"),
        ("fact_orders", "order_id", "Primary order key"),
        ("fact_orders", "campaign_id", "Nullable marketing campaign key"),
        ("fact_order_items", "line_total", "Quantity times unit price after item discount"),
        ("fact_payments", "payment_status", "Paid, Failed, Refunded, or Pending"),
        ("fact_shipping", "actual_delivery_date", "Actual delivery date; some intentional invalid values exist"),
        ("fact_returns", "refund_amount", "Returned item refund amount"),
        ("fact_inventory", "stock_on_hand", "Inventory available on a snapshot date"),
        ("fact_website_clicks", "event_type", "Customer or anonymous website event"),
        ("fact_product_reviews", "rating", "Customer rating; some invalid ratings are injected"),
    ]
    write_csv(
        DOCS_DIR / "data_dictionary.csv",
        ["table_name", "column_name", "description"],
        [{"table_name": t, "column_name": c, "description": d} for t, c, d in dictionary],
    )


def write_quality_issues(profile):
    issues = [
        ("dim_customers", "duplicate customer rows", "About 0.2% duplicated rows"),
        ("dim_customers", "invalid emails and phone numbers", "About 1% dirty contact fields"),
        ("dim_customers", "age and income outliers", "A small number of impossible values"),
        ("dim_products", "negative margin products", "Some selling prices are below cost"),
        ("fact_orders", "future dates", "Some orders occur after the configured max date"),
        ("fact_orders", "duplicate order rows", "About 0.15% duplicated rows"),
        ("fact_order_items", "negative quantities", "Small number of invalid order-item quantities"),
        ("fact_payments", "payment amount mismatch", "Some payment amounts differ from order totals"),
        ("fact_payments", "currency inconsistency", "USD, EUR, and text variants are mixed"),
        ("fact_shipping", "delivery before order", "Some actual delivery dates precede order dates"),
        ("fact_inventory", "negative stock", "Some stock counts are intentionally invalid"),
        ("fact_product_reviews", "invalid ratings", "Ratings of 0, 6, and blanks are injected"),
    ]
    write_csv(
        DOCS_DIR / "data_quality_issues.csv",
        ["table_name", "issue_type", "notes"],
        [{"table_name": t, "issue_type": i, "notes": n} for t, i, n in issues],
    )


def count_rows():
    counts = {}
    for path in sorted(RAW_DIR.glob("*.csv")):
        with path.open("r", encoding="utf-8", newline="") as f:
            counts[path.name] = max(0, sum(1 for _ in f) - 1)
    return counts


def write_manifest(profile_name, profile, counts):
    manifest = {
        "project": "Enterprise Customer Analytics & Forecasting Platform",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "profile": profile_name,
        "date_range": {"start": START_DATE.isoformat(), "end": END_DATE.isoformat()},
        "configured_profile": profile,
        "row_counts": counts,
        "total_rows": sum(counts.values()),
    }
    (DOCS_DIR / "generation_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def generate(profile_name, seed, clean):
    random.seed(seed)
    fake = Faker("en_US")
    Faker.seed(seed)
    profile = PROFILES[profile_name]

    reset_output(clean)
    locations, suppliers, campaigns = build_dimensions(fake, profile)
    customer_ids, customer_segments = generate_customers(fake, profile["customers"], locations)
    products = generate_products(fake, profile["products"], suppliers)
    orders, _, _ = generate_orders(profile, customer_ids, customer_segments, products, campaigns)
    generate_payments_and_shipping(orders)
    generate_returns_and_reviews(orders, profile)
    generate_inventory(products, profile)
    generate_clickstream(profile, customer_ids, products)
    write_data_dictionary()
    write_quality_issues(profile)
    counts = count_rows()
    write_manifest(profile_name, profile, counts)
    return counts


def main():
    parser = argparse.ArgumentParser(description="Generate enterprise e-commerce analytics datasets.")
    parser.add_argument("--profile", choices=PROFILES.keys(), default="portfolio")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--clean", action="store_true", help="Remove existing raw CSVs before generation.")
    args = parser.parse_args()

    counts = generate(args.profile, args.seed, args.clean)
    print("Generated datasets:")
    for name, rows in counts.items():
        print(f"  {name}: {rows:,} rows")
    print(f"Total rows: {sum(counts.values()):,}")
    print(f"Raw data: {RAW_DIR}")
    print(f"Docs: {DOCS_DIR}")


if __name__ == "__main__":
    main()

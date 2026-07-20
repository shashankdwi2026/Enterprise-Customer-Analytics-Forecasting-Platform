import csv
import random
from datetime import datetime, timedelta

from faker import Faker

from src.project_paths import RAW_DIR


def read_column(path, column):
    values = []
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            value = row.get(column)
            if value:
                values.append(value)
    return values


def main():
    random.seed(42)
    fake = Faker("en_US")
    Faker.seed(42)
    output = RAW_DIR / "fact_customer_support.csv"
    customers = read_column(RAW_DIR / "dim_customers.csv", "customer_id")
    orders = []
    with (RAW_DIR / "fact_orders.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            orders.append((row["order_id"], row["customer_id"], row["order_date"]))

    issue_types = [
        ("Delivery Delay", 0.26),
        ("Return Request", 0.20),
        ("Payment Issue", 0.14),
        ("Product Defect", 0.16),
        ("Account Help", 0.10),
        ("Order Change", 0.08),
        ("Website Issue", 0.06),
    ]
    channels = ["Email", "Chat", "Phone", "Social", "Web Form"]
    statuses = ["Resolved", "Resolved", "Resolved", "Open", "Escalated", "Closed"]
    priorities = ["Low", "Medium", "High", "Urgent"]
    weights = [weight for _, weight in issue_types]
    types = [name for name, _ in issue_types]

    fields = [
        "support_ticket_id",
        "customer_id",
        "order_id",
        "ticket_created_date",
        "ticket_closed_date",
        "issue_type",
        "channel",
        "priority",
        "status",
        "satisfaction_score",
        "first_response_hours",
        "resolution_hours",
    ]
    row_count = 75_000
    with output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i in range(1, row_count + 1):
            if random.random() < 0.78:
                order_id, customer_id, order_date = random.choice(orders)
                created = datetime.fromisoformat(order_date) + timedelta(days=random.randint(0, 45))
            else:
                customer_id = random.choice(customers)
                order_id = ""
                created = fake.date_time_between(start_date="-3y", end_date="now")
            resolution_hours = max(1, int(random.lognormvariate(2.5, 0.8)))
            status = random.choice(statuses)
            closed = "" if status in {"Open", "Escalated"} else (created + timedelta(hours=resolution_hours)).date().isoformat()
            satisfaction = random.choices([1, 2, 3, 4, 5, ""], weights=[0.04, 0.07, 0.18, 0.36, 0.32, 0.03], k=1)[0]
            writer.writerow(
                {
                    "support_ticket_id": f"TICK{i:09d}",
                    "customer_id": customer_id,
                    "order_id": order_id,
                    "ticket_created_date": created.date().isoformat(),
                    "ticket_closed_date": closed,
                    "issue_type": random.choices(types, weights=weights, k=1)[0],
                    "channel": random.choice(channels),
                    "priority": random.choices(priorities, weights=[0.32, 0.43, 0.20, 0.05], k=1)[0],
                    "status": status,
                    "satisfaction_score": satisfaction,
                    "first_response_hours": round(random.uniform(0.2, 18), 2),
                    "resolution_hours": resolution_hours if closed else "",
                }
            )
    print(f"Generated {row_count:,} support tickets: {output}")


if __name__ == "__main__":
    main()


"""Generate synthetic data for the Allia Health Group technical exercise.

Outputs three CSV files to the data/ directory:
    - customers.csv   (75 rows)
    - orders.csv      (300+ rows, includes intentional imperfections)
    - subscriptions.csv (100 rows)

Intentional imperfections (documented in assumptions.md):
    1. Duplicate order row (O0006 appears twice)
    2. ~5 customers have null country
    3. One order has a negative amount (-10.00)
    4. One order references a non-existent customer (C999)
    5. One subscription has end_date before start_date (S100)
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

from faker import Faker

SEED = 42
random.seed(SEED)
fake = Faker()
fake.seed_instance(SEED)

OUTPUT_DIR = Path("data")
OUTPUT_DIR.mkdir(exist_ok=True)

COUNTRIES = ["GB", "US", "IE", "AU", "CA"]
PRODUCTS = [
    "Vitamin D3 Supplement",
    "Monthly Wellness Box",
    "Omega-3 Fish Oil",
    "Probiotic Daily Blend",
    "Collagen Peptides Powder",
]
ORDER_STATUSES = ["completed", "cancelled", "refunded"]
SUB_STATUSES = ["active", "cancelled", "expired"]
MONTHLY_PRICES = [9.99, 19.99, 29.99, 49.99]

# Customers whose country will be null (imperfection #2)
NULL_COUNTRY_INDICES = {10, 23, 45, 58, 71}

NUM_CUSTOMERS = 75
NUM_ORDERS = 300
NUM_SUBSCRIPTIONS = 100

DATA_START = date(2022, 1, 1)
DATA_END = date(2025, 3, 31)


def random_date(start: date, end: date) -> date:
    """Return a random date between start and end (inclusive)."""
    delta = max((end - start).days, 0)
    return start + timedelta(days=random.randint(0, delta))


def generate_customers() -> list[dict]:
    """Generate 75 customer records with realistic fields."""
    customers = []
    for i in range(1, NUM_CUSTOMERS + 1):
        country = random.choice(COUNTRIES) if i not in NULL_COUNTRY_INDICES else None
        customers.append({
            "customer_id": f"C{i:03d}",
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": fake.email(),
            "created_at": random_date(DATA_START, date(2024, 12, 31)).isoformat(),
            "country": country,
        })
    return customers


def generate_orders(customers: list[dict]) -> list[dict]:
    """Generate 300+ order records, including intentional imperfections."""
    customer_ids = [c["customer_id"] for c in customers]
    customer_created = {
        c["customer_id"]: date.fromisoformat(c["created_at"]) for c in customers
    }

    orders: list[dict] = []
    order_num = 1

    # Generate base orders (leave room for 3 imperfection rows)
    for _ in range(NUM_ORDERS - 2):
        cid = random.choice(customer_ids)
        created = customer_created[cid]
        order_date = random_date(created, DATA_END)

        orders.append({
            "order_id": f"O{order_num:04d}",
            "customer_id": cid,
            "order_date": order_date.isoformat(),
            "product_name": random.choice(PRODUCTS),
            "amount": round(random.uniform(10.0, 200.0), 2),
            "status": random.choices(ORDER_STATUSES, weights=[70, 20, 10])[0],
        })
        order_num += 1

    # Imperfection 1: exact duplicate of order O0006 (same order_id and all fields)
    duplicate = orders[5].copy()
    orders.append(duplicate)

    # Imperfection 3: order with a negative amount (data entry error)
    orders.append({
        "order_id": f"O{order_num:04d}",
        "customer_id": random.choice(customer_ids),
        "order_date": date(2024, 6, 15).isoformat(),
        "product_name": "Vitamin D3 Supplement",
        "amount": -10.00,
        "status": "completed",
    })
    order_num += 1

    # Imperfection 4: order referencing a non-existent customer
    orders.append({
        "order_id": f"O{order_num:04d}",
        "customer_id": "C999",
        "order_date": date(2024, 8, 20).isoformat(),
        "product_name": "Omega-3 Fish Oil",
        "amount": 45.00,
        "status": "completed",
    })

    return orders


def generate_subscriptions(customers: list[dict]) -> list[dict]:
    """Generate 100 subscription records, including one with inconsistent dates."""
    customer_ids = [c["customer_id"] for c in customers]
    customer_created = {
        c["customer_id"]: date.fromisoformat(c["created_at"]) for c in customers
    }

    subscriptions: list[dict] = []

    for sub_num in range(1, NUM_SUBSCRIPTIONS + 1):
        cid = random.choice(customer_ids)
        created = customer_created[cid]
        start = random_date(created, DATA_END)
        status = random.choices(SUB_STATUSES, weights=[40, 35, 25])[0]

        if status == "active":
            end_date = None
        elif status == "cancelled":
            end_date = random_date(start, DATA_END)
        else:  # expired
            end_date = random_date(start, min(DATA_END, date(2024, 12, 31)))

        subscriptions.append({
            "subscription_id": f"S{sub_num:03d}",
            "customer_id": cid,
            "start_date": start.isoformat(),
            "end_date": end_date.isoformat() if end_date else None,
            "monthly_price": random.choice(MONTHLY_PRICES),
            "status": status,
        })

    # Imperfection 5: patch S100 — end_date before start_date (impossible date range)
    subscriptions[-1] = {
        "subscription_id": f"S{NUM_SUBSCRIPTIONS:03d}",
        "customer_id": "C001",
        "start_date": date(2024, 6, 1).isoformat(),
        "end_date": date(2024, 3, 1).isoformat(),  # 3 months before start_date
        "monthly_price": 19.99,
        "status": "expired",
    }

    return subscriptions


def write_csv(rows: list[dict], path: Path) -> None:
    """Write a list of dicts to a CSV file."""
    if not rows:
        return
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    """Generate all three datasets and write to data/."""
    customers = generate_customers()
    orders = generate_orders(customers)
    subscriptions = generate_subscriptions(customers)

    write_csv(customers, OUTPUT_DIR / "customers.csv")
    write_csv(orders, OUTPUT_DIR / "orders.csv")
    write_csv(subscriptions, OUTPUT_DIR / "subscriptions.csv")

    print(f"customers.csv    → {len(customers)} rows")
    print(f"orders.csv       → {len(orders)} rows (includes duplicates/imperfections)")
    print(f"subscriptions.csv → {len(subscriptions)} rows")


if __name__ == "__main__":
    main()

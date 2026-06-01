"""Deterministic sample-data generation for demos and tests (PRD sample-data command)."""

from __future__ import annotations

import csv
import random
from pathlib import Path

_SEED = 42


def _write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def generate_ecommerce(out_dir: Path) -> list[Path]:
    """Generate orders/customers/payments CSVs with intentional quality issues."""
    rng = random.Random(_SEED)
    statuses = ["pending", "paid", "refunded", "cancelled"]
    orders: list[list] = []
    payments: list[list] = []
    for i in range(1, 201):
        oid = f"ORD-{i:04d}"
        status = rng.choice(statuses)
        email = f"cust{i}@example.com" if rng.random() > 0.1 else "not-an-email"
        total = round(rng.uniform(5, 500), 2)
        if rng.random() < 0.05:  # inject negative revenue
            total = -total
        cust = f"CUST-{rng.randint(1, 80):04d}" if rng.random() > 0.05 else ""  # missing ids
        date = f"2026-{rng.randint(1, 5):02d}-{rng.randint(1, 28):02d}"
        if rng.random() < 0.03:  # future date
            date = "2099-01-01"
        payment_id = f"PAY-{i:04d}" if status == "paid" and rng.random() > 0.15 else ""
        orders.append([oid, cust, email, total, date, status, payment_id])
        if payment_id:
            payments.append([payment_id, oid, total])
    # inject a duplicate order id
    orders.append(list(orders[0]))

    customers = []
    for c in range(1, 81):
        customers.append([f"CUST-{c:04d}", f"Customer {c}", f"cust{c}@example.com"])

    paths = []
    p = out_dir / "orders.csv"
    _write_csv(
        p,
        [
            "order_id",
            "customer_id",
            "customer_email",
            "order_total",
            "order_date",
            "status",
            "payment_id",
        ],
        orders,
    )
    paths.append(p)
    p = out_dir / "customers.csv"
    _write_csv(p, ["customer_id", "name", "email"], customers)
    paths.append(p)
    p = out_dir / "payments.csv"
    _write_csv(p, ["payment_id", "order_id", "amount"], payments)
    paths.append(p)
    return paths


def generate(domain: str, out_dir: Path) -> list[Path]:
    if domain == "ecommerce":
        return generate_ecommerce(out_dir)
    raise ValueError(f"Sample data not available for domain '{domain}'. Try 'ecommerce'.")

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


def generate_crm(out_dir: Path) -> list[Path]:
    rng = random.Random(_SEED)
    statuses = ["new", "contacted", "qualified", "won", "lost"]
    rows: list[list] = []
    for i in range(1, 151):
        lid = f"LEAD-{i:04d}"
        status = rng.choice(statuses)
        email = f"lead{i}@example.com" if rng.random() > 0.12 else "bad-email"
        phone = f"+1555{rng.randint(1000000, 9999999)}" if rng.random() > 0.2 else ""
        created = f"2026-{rng.randint(1, 5):02d}-{rng.randint(1, 28):02d}"
        # won leads sometimes missing account_id (business-rule violation)
        account = f"ACC-{i:04d}" if status == "won" and rng.random() > 0.3 else ""
        rows.append([lid, email, phone, status, created, account])
    rows.append(list(rows[0]))  # duplicate lead id
    p = out_dir / "leads.csv"
    _write_csv(p, ["lead_id", "email", "phone", "status", "created_at", "account_id"], rows)
    return [p]


def generate_finance(out_dir: Path) -> list[Path]:
    rng = random.Random(_SEED)
    statuses = ["draft", "sent", "paid", "overdue", "void"]
    rows: list[list] = []
    for i in range(1, 151):
        iid = f"INV-{i:04d}"
        status = rng.choice(statuses)
        amount = round(rng.uniform(50, 5000), 2)
        if rng.random() < 0.04:
            amount = -amount  # negative amount
        inv_date = f"2026-{rng.randint(1, 5):02d}-{rng.randint(10, 28):02d}"
        # due_date sometimes before invoice_date (integrity violation)
        due = f"2026-{rng.randint(1, 5):02d}-{rng.randint(1, 9):02d}"
        payment_id = f"PAY-{i:04d}" if status == "paid" and rng.random() > 0.2 else ""
        cust = f"CUST-{rng.randint(1, 60):04d}"
        rows.append([iid, cust, amount, inv_date, due, status, payment_id])
    rows.append(list(rows[0]))  # duplicate invoice id
    p = out_dir / "invoices.csv"
    _write_csv(
        p,
        ["invoice_id", "customer_id", "amount", "invoice_date", "due_date", "status", "payment_id"],
        rows,
    )
    return [p]


def generate_inventory(out_dir: Path) -> list[Path]:
    rng = random.Random(_SEED)
    rows: list[list] = []
    for i in range(1, 121):
        sku = f"SKU-{i:05d}"
        name = f"Product {i}" if rng.random() > 0.05 else ""  # missing required name
        qty = rng.randint(-5, 500)  # negative stock
        reorder = rng.randint(0, 50)
        counted = f"2026-{rng.randint(1, 5):02d}-{rng.randint(1, 28):02d}"
        if rng.random() < 0.03:
            counted = "2099-01-01"  # future date
        rows.append([sku, name, qty, reorder, counted])
    rows.append(list(rows[0]))  # duplicate sku
    p = out_dir / "inventory.csv"
    _write_csv(
        p, ["sku", "product_name", "quantity_on_hand", "reorder_level", "last_counted_at"], rows
    )
    return [p]


_GENERATORS = {
    "ecommerce": generate_ecommerce,
    "crm": generate_crm,
    "finance": generate_finance,
    "inventory": generate_inventory,
}


def generate(domain: str, out_dir: Path) -> list[Path]:
    if domain not in _GENERATORS:
        raise ValueError(
            f"Sample data not available for domain '{domain}'. "
            f"Choose one of: {', '.join(_GENERATORS)}."
        )
    return _GENERATORS[domain](out_dir)

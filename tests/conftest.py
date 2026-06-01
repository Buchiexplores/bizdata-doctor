"""Shared fixtures."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def clean_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "order_id": ["A1", "A2", "A3"],
            "customer_id": ["C1", "C2", "C3"],
            "customer_email": ["a@x.com", "b@x.com", "c@x.com"],
            "order_total": ["10.0", "20.5", "5.0"],
            "order_date": ["2026-01-01", "2026-01-02", "2026-01-03"],
            "status": ["paid", "pending", "paid"],
            "payment_id": ["P1", "P2", "P3"],
        }
    )


@pytest.fixture
def dirty_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "order_id": ["A1", "A1", "A3", "A4"],  # duplicate key
            "customer_id": ["C1", "C2", "C3", "C4"],
            "customer_email": ["a@x.com", "bad-email", "", "d@x.com"],  # invalid + missing
            "order_total": ["10.0", "-5.0", "20.0", "30.0"],  # negative
            "order_date": ["2026-01-01", "2099-01-01", "2026-01-03", "2026-01-04"],  # future
            "status": ["paid", "paid", "pending", "paid"],
            "payment_id": ["P1", "", "", ""],  # paid w/o payment_id
        }
    )


@pytest.fixture
def csv_path(tmp_path: Path, dirty_df: pd.DataFrame) -> str:
    p = tmp_path / "orders.csv"
    dirty_df.to_csv(p, index=False)
    return str(p)

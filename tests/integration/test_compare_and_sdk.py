"""Integration tests for compare/reconciliation and the public SDK."""

from __future__ import annotations

import pandas as pd
import pytest

import bizdata_doctor as bdd
from bizdata_doctor.compare.reconciler import compare_datasets


@pytest.mark.integration
def test_sdk_scan_dataset(csv_path):
    result = bdd.scan_dataset(csv_path, business_domain="ecommerce")
    assert 0 <= result.health_score.score <= 100
    assert result.findings


@pytest.mark.integration
def test_compare_detects_missing_and_amount_mismatch():
    left = pd.DataFrame({"order_id": ["1", "2", "3"], "amt": ["10", "20", "30"]})
    right = pd.DataFrame({"order_id": ["1", "2"], "amt": ["10", "25"]})
    result = compare_datasets(
        left,
        right,
        left_key="order_id",
        right_key="order_id",
        left_amount="amt",
        right_amount="amt",
    )
    assert result.summary.missing_from_right == 1
    assert result.summary.amount_mismatches == 1


@pytest.mark.integration
def test_ai_disabled_uses_templated_summary_no_network(csv_path):
    """With AI disabled, summary is deterministic and requires no provider."""
    result = bdd.scan_dataset(csv_path, include_ai_summary=False)
    assert result.ai_summary is None
    assert result.metadata.ai_provider is None

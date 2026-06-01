"""Tests for baseline drift detection (PRD F-CHK-5)."""

from __future__ import annotations

import pandas as pd
import pytest

from bizdata_doctor import scan_dataframe
from bizdata_doctor.core.baseline import diff_against_baseline, load_baseline, save_baseline


@pytest.fixture
def base_result():
    df = pd.DataFrame({"id": ["1", "2", "3"], "amount": ["10", "20", "30"]})
    return scan_dataframe(df, name="t", business_domain="generic")


@pytest.mark.unit
def test_no_drift_for_identical(base_result):
    df = pd.DataFrame({"id": ["1", "2", "3"], "amount": ["10", "20", "30"]})
    cur = scan_dataframe(df, name="t")
    assert diff_against_baseline(cur, base_result) == []


@pytest.mark.unit
def test_detects_added_and_removed_columns(base_result):
    df = pd.DataFrame({"id": ["1", "2", "3"], "new_col": ["a", "b", "c"]})
    cur = scan_dataframe(df, name="t")
    ids = {f.id for f in diff_against_baseline(cur, base_result)}
    assert "schema_drift.columns_added" in ids
    assert "schema_drift.columns_removed" in ids


@pytest.mark.unit
def test_detects_volume_change(base_result):
    df = pd.DataFrame({"id": [str(i) for i in range(100)], "amount": ["1"] * 100})
    cur = scan_dataframe(df, name="t")
    ids = {f.id for f in diff_against_baseline(cur, base_result)}
    assert "anomaly.volume_change" in ids


@pytest.mark.unit
def test_save_and_load_roundtrip(tmp_path, base_result):
    p = tmp_path / "baseline.json"
    save_baseline(base_result, p)
    loaded = load_baseline(p)
    assert loaded.dataset.row_count == base_result.dataset.row_count


@pytest.mark.integration
def test_scan_with_baseline_emits_drift(tmp_path):
    import bizdata_doctor as bdd

    old = tmp_path / "old.csv"
    old.write_text("id,amount\n1,10\n2,20\n3,30\n")
    base = bdd.scan_dataset(str(old))
    bp = tmp_path / "baseline.json"
    save_baseline(base, bp)

    new = tmp_path / "new.csv"
    new.write_text("id,total\n1,10\n")  # renamed column + fewer rows
    result = bdd.scan_dataset(str(new), baseline_path=str(bp))
    ids = {f.id for f in result.findings}
    assert "schema_drift.columns_removed" in ids

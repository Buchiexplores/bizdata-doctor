"""Unit tests for the check engine and individual detectors."""

from __future__ import annotations

import pandas as pd
import pytest

from bizdata_doctor.checks.base import ScanContext, load_all_checks, run_all
from bizdata_doctor.core.models import Status
from bizdata_doctor.rules.parser import load_rule_pack

load_all_checks()


def _ids(findings) -> set[str]:
    return {f.id for f in findings}


@pytest.mark.unit
def test_clean_data_has_no_failures(clean_df):
    rules = load_rule_pack("ecommerce")
    findings = run_all(ScanContext(df=clean_df, name="orders", rules=rules))
    fails = [f for f in findings if f.status == Status.FAIL]
    assert fails == [], f"unexpected failures: {[f.id for f in fails]}"


@pytest.mark.unit
def test_dirty_data_detects_core_issues(dirty_df):
    rules = load_rule_pack("ecommerce")
    findings = run_all(ScanContext(df=dirty_df, name="orders", rules=rules))
    ids = _ids(findings)
    assert "uniqueness.duplicate_key" in ids
    assert "validity.invalid_email" in ids
    assert "validity.out_of_range" in ids
    assert "timeliness.future_dates" in ids
    assert any(i.startswith("business_rule.") for i in ids)


@pytest.mark.unit
def test_missing_required_column():
    df = pd.DataFrame({"customer_email": ["a@x.com"]})
    rules = load_rule_pack("ecommerce")
    findings = run_all(ScanContext(df=df, name="orders", rules=rules))
    assert "completeness.required_column_missing" in _ids(findings)


@pytest.mark.unit
def test_check_fault_isolation_does_not_abort(monkeypatch):
    """A check raising must produce an ERROR finding, not crash the run."""
    from bizdata_doctor.checks import base

    def boom(ctx):
        raise RuntimeError("intentional")

    monkeypatch.setattr(base, "CHECKS", [boom])
    findings = base.run_all(ScanContext(df=pd.DataFrame({"a": [1]}), name="x"))
    assert any(f.status == Status.ERROR for f in findings)


@pytest.mark.unit
def test_privacy_detects_sensitive_column():
    df = pd.DataFrame({"password": ["x"], "ok": ["y"]})
    findings = run_all(ScanContext(df=df, name="creds"))
    assert "privacy.sensitive_column" in _ids(findings)

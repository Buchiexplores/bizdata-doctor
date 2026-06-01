"""Unit tests for report renderers, rules parsing/inference."""

from __future__ import annotations

import json

import pytest

from bizdata_doctor import scan_dataframe
from bizdata_doctor.reports import render
from bizdata_doctor.rules.infer import infer_ruleset_dict
from bizdata_doctor.rules.parser import RulesError, parse_rules, validate_rules_file


@pytest.mark.unit
def test_json_report_has_schema_and_validates(dirty_df):
    result = scan_dataframe(dirty_df, name="orders", business_domain="ecommerce")
    data = json.loads(render(result, "json"))
    assert data["$schema"]
    assert data["metadata"]["schema_version"] == "1.0"
    assert "health_score" in data


@pytest.mark.unit
def test_sarif_structure(dirty_df):
    result = scan_dataframe(dirty_df, name="orders", business_domain="ecommerce")
    sarif = json.loads(render(result, "sarif"))
    assert sarif["version"] == "2.1.0"
    assert sarif["runs"][0]["tool"]["driver"]["name"] == "bizdata-doctor"


@pytest.mark.unit
def test_junit_marks_failures(dirty_df):
    result = scan_dataframe(dirty_df, name="orders", business_domain="ecommerce")
    xml = render(result, "junit")
    assert "<testsuite" in xml and 'failures="' in xml


@pytest.mark.unit
def test_markdown_and_html_render(dirty_df):
    result = scan_dataframe(dirty_df, name="orders", business_domain="ecommerce")
    assert "# BizDataDoctor Report" in render(result, "md")
    assert "<html" in render(result, "html")


@pytest.mark.unit
def test_rules_reject_unknown_keys():
    with pytest.raises(RulesError):
        parse_rules("dataset: x\nbogus_key: true\n")


@pytest.mark.unit
def test_validate_rules_file_ok(tmp_path):
    p = tmp_path / "r.yml"
    p.write_text("business_domain: generic\nthresholds:\n  max_null_percentage: 0.1\n")
    ok, errors, _ = validate_rules_file(str(p))
    assert ok and not errors


@pytest.mark.unit
def test_infer_rules_marks_primary_key():
    import pandas as pd

    df = pd.DataFrame({"order_id": ["A", "B", "C"], "total": ["1", "2", "3"]})
    inferred = infer_ruleset_dict(df, "orders")
    assert inferred["primary_key"] == "order_id"
    assert inferred["columns"]["order_id"]["unique"] is True

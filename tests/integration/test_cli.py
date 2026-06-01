"""Integration tests for the CLI (exit-code contract, formats)."""

from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

from bizdata_doctor.cli.main import app

runner = CliRunner()


@pytest.mark.integration
def test_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.stdout.strip()


@pytest.mark.integration
def test_doctor_gate_fails_on_critical(csv_path):
    result = runner.invoke(app, ["doctor", csv_path, "-d", "ecommerce", "--fail-on", "critical"])
    assert result.exit_code == 1  # gate failed


@pytest.mark.integration
def test_doctor_gate_passes_when_none(csv_path):
    result = runner.invoke(app, ["doctor", csv_path, "-d", "ecommerce", "--fail-on", "none"])
    assert result.exit_code == 0


@pytest.mark.integration
def test_doctor_json_output(csv_path):
    result = runner.invoke(
        app, ["doctor", csv_path, "-d", "ecommerce", "--fail-on", "none", "--format", "json"]
    )
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["health_score"]["score"] <= 100


@pytest.mark.integration
def test_source_error_exit_code():
    result = runner.invoke(app, ["doctor", "/nonexistent/file.csv"])
    assert result.exit_code == 3


@pytest.mark.integration
def test_invalid_fail_on_is_usage_error(csv_path):
    result = runner.invoke(app, ["doctor", csv_path, "--fail-on", "bogus"])
    assert result.exit_code == 2


@pytest.mark.integration
def test_infer_outputs_yaml(csv_path):
    result = runner.invoke(app, ["infer", csv_path, "-d", "ecommerce"])
    assert result.exit_code == 0
    assert "schema_version" in result.stdout


@pytest.mark.integration
def test_sample_data_and_scan(tmp_path):
    out = tmp_path / "ec"
    r1 = runner.invoke(app, ["sample-data", "--type", "ecommerce", "-o", str(out)])
    assert r1.exit_code == 0
    assert (out / "orders.csv").exists()
    r2 = runner.invoke(app, ["doctor", str(out / "orders.csv"), "--fail-on", "none"])
    assert r2.exit_code == 0


@pytest.mark.integration
def test_rules_list():
    result = runner.invoke(app, ["rules", "list"])
    assert result.exit_code == 0
    assert "ecommerce" in result.stdout

"""Additional CLI coverage: validate, compare, profile, output files."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from bizdata_doctor.cli.main import app

runner = CliRunner()


@pytest.mark.integration
def test_profile_command(csv_path):
    result = runner.invoke(app, ["profile", csv_path])
    assert result.exit_code == 0
    assert "row_count" in result.stdout


@pytest.mark.integration
def test_validate_with_rules(tmp_path, csv_path):
    rules = tmp_path / "r.yml"
    rules.write_text(
        "business_domain: ecommerce\nprimary_key: order_id\n"
        "columns:\n  order_id:\n    type: string\n    unique: true\n"
    )
    result = runner.invoke(app, ["validate", csv_path, "--rules", str(rules), "--fail-on", "none"])
    assert result.exit_code == 0


@pytest.mark.integration
def test_validate_bad_rules_is_usage_error(tmp_path, csv_path):
    rules = tmp_path / "bad.yml"
    rules.write_text("columns:\n  x:\n    bogus_field: 1\n")
    result = runner.invoke(app, ["validate", csv_path, "--rules", str(rules)])
    assert result.exit_code == 2


@pytest.mark.integration
def test_doctor_writes_output_file(tmp_path, csv_path):
    out = tmp_path / "r.json"
    result = runner.invoke(
        app,
        ["doctor", csv_path, "--fail-on", "none", "--format", "json", "-o", str(out)],
    )
    assert result.exit_code == 0
    assert out.exists() and out.read_text().strip().startswith("{")


@pytest.mark.integration
def test_compare_command(tmp_path):
    left = tmp_path / "l.csv"
    right = tmp_path / "r.csv"
    left.write_text("order_id,amt\n1,10\n2,20\n3,30\n")
    right.write_text("order_id,amt\n1,10\n2,25\n")
    result = runner.invoke(
        app,
        [
            "compare",
            str(left),
            str(right),
            "--left-key",
            "order_id",
            "--right-key",
            "order_id",
            "--left-amount",
            "amt",
            "--right-amount",
            "amt",
        ],
    )
    assert result.exit_code == 1  # findings present
    assert "missing_from_right" in result.stdout


@pytest.mark.integration
def test_compare_bad_key_usage_error(tmp_path):
    left = tmp_path / "l.csv"
    right = tmp_path / "r.csv"
    left.write_text("a\n1\n")
    right.write_text("a\n1\n")
    result = runner.invoke(
        app, ["compare", str(left), str(right), "--left-key", "nope", "--right-key", "a"]
    )
    assert result.exit_code == 2

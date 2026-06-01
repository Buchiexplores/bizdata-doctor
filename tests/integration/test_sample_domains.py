"""Verify every sample-data domain generates and scans end-to-end."""

from __future__ import annotations

import pytest

import bizdata_doctor as bdd
from bizdata_doctor.cli.sample_data import generate


@pytest.mark.integration
@pytest.mark.parametrize(
    "domain,filename",
    [
        ("ecommerce", "orders.csv"),
        ("crm", "leads.csv"),
        ("finance", "invoices.csv"),
        ("inventory", "inventory.csv"),
    ],
)
def test_domain_generates_and_scans(tmp_path, domain, filename):
    generate(domain, tmp_path)
    assert (tmp_path / filename).exists()
    result = bdd.scan_dataset(str(tmp_path / filename), business_domain=domain, suppress=False)
    assert 0 <= result.health_score.score <= 100
    # Each domain seeds intentional issues, so findings should be present.
    assert result.findings


@pytest.mark.unit
def test_unknown_domain_raises(tmp_path):
    with pytest.raises(ValueError, match="not available"):
        generate("bogus", tmp_path)

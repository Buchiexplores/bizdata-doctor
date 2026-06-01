"""Unit tests for deterministic health scoring."""

from __future__ import annotations

import pytest

from bizdata_doctor.core.models import Dimension, Finding, Severity, Status
from bizdata_doctor.core.scoring import compute_health_score


def _finding(sev: Severity, pct: float, status=Status.FAIL) -> Finding:
    return Finding(
        id="x.y",
        dimension=Dimension.VALIDITY,
        severity=sev,
        status=status,
        message="m",
        affected_pct=pct,
    )


@pytest.mark.unit
def test_perfect_score_with_no_findings():
    assert compute_health_score([]).score == 100


@pytest.mark.unit
def test_passing_findings_do_not_deduct():
    score = compute_health_score([_finding(Severity.CRITICAL, 1.0, status=Status.PASS)])
    assert score.score == 100


@pytest.mark.unit
def test_critical_outweighs_low():
    crit = compute_health_score([_finding(Severity.CRITICAL, 1.0)]).score
    low = compute_health_score([_finding(Severity.LOW, 1.0)]).score
    assert crit < low


@pytest.mark.unit
def test_score_is_bounded_and_deterministic():
    findings = [_finding(Severity.CRITICAL, 1.0) for _ in range(20)]
    s1 = compute_health_score(findings)
    s2 = compute_health_score(findings)
    assert 0 <= s1.score <= 100
    assert s1.score == s2.score == 0
    assert s1.status == "Unsafe"


@pytest.mark.unit
def test_band_labels():
    from bizdata_doctor.core.models import HealthScore

    assert HealthScore.band_for(95) == "Excellent"
    assert HealthScore.band_for(85) == "Good"
    assert HealthScore.band_for(75) == "Needs Attention"
    assert HealthScore.band_for(60) == "Risky"
    assert HealthScore.band_for(10) == "Unsafe"

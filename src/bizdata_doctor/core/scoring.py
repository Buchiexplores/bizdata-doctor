"""Transparent, deterministic health scoring (PRD §7.6, §24).

Score = 100 minus capped per-finding deductions. Weighting is by severity and by
the share of rows affected, so a critical issue touching many rows hurts most.
The formula is documented and stable within a major version (PRD NFR-Compat-2).
"""

from __future__ import annotations

from .models import Deduction, Finding, HealthScore, Severity, Status

# Maximum points a single finding of each severity can remove.
SEVERITY_MAX_POINTS: dict[Severity, int] = {
    Severity.CRITICAL: 30,
    Severity.HIGH: 18,
    Severity.MEDIUM: 10,
    Severity.LOW: 4,
    Severity.INFO: 0,
}
# Floor so a present-but-tiny issue still registers.
SEVERITY_MIN_POINTS: dict[Severity, int] = {
    Severity.CRITICAL: 12,
    Severity.HIGH: 6,
    Severity.MEDIUM: 3,
    Severity.LOW: 1,
    Severity.INFO: 0,
}


def _points_for(finding: Finding) -> int:
    if finding.status not in (Status.FAIL, Status.WARN):
        return 0
    lo = SEVERITY_MIN_POINTS[finding.severity]
    hi = SEVERITY_MAX_POINTS[finding.severity]
    # Scale between floor and ceiling by affected share (warn counts at half weight).
    share = min(max(finding.affected_pct, 0.0), 1.0)
    weight = 0.5 if finding.status == Status.WARN else 1.0
    return round((lo + (hi - lo) * share) * weight)


def compute_health_score(findings: list[Finding]) -> HealthScore:
    deductions: list[Deduction] = []
    for f in findings:
        pts = _points_for(f)
        if pts > 0:
            deductions.append(Deduction(reason=f.message, points=pts))
    total = min(sum(d.points for d in deductions), 100)
    score = max(0, 100 - total)
    deductions.sort(key=lambda d: d.points, reverse=True)
    return HealthScore(score=score, status=HealthScore.band_for(score), deductions=deductions)

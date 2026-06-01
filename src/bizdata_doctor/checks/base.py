"""Check engine: context, registry, and fault-isolated execution (PRD §7.3)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import pandas as pd

from ..core.models import Dimension, Finding, Severity, Status
from ..rules.models import RuleSet

CheckFn = Callable[["ScanContext"], list[Finding]]

# Global registry of check functions. Each may emit zero or more findings.
CHECKS: list[CheckFn] = []


def register(fn: CheckFn) -> CheckFn:
    """Register a check function so the engine runs it."""
    CHECKS.append(fn)
    return fn


@dataclass
class ScanContext:
    """Everything a check needs. Immutable from a check's perspective."""

    df: pd.DataFrame
    name: str
    rules: RuleSet | None = None
    business_domain: str = "generic"
    redact: bool = True
    max_samples: int = 5
    extra: dict = field(default_factory=dict)

    @property
    def row_count(self) -> int:
        return int(len(self.df))


def pct(part: int, whole: int) -> float:
    return round(part / whole, 4) if whole else 0.0


def make_finding(
    *,
    check_id: str,
    dimension: Dimension,
    severity: Severity,
    message: str,
    affected_count: int,
    total: int,
    column: str | None = None,
    samples: list[str] | None = None,
    business_impact: str | None = None,
    recommended_fix: str | None = None,
    status: Status = Status.FAIL,
) -> Finding:
    return Finding(
        id=check_id,
        dimension=dimension,
        severity=severity,
        status=status,
        message=message,
        column=column,
        affected_count=affected_count,
        affected_pct=pct(affected_count, total),
        sample_values=samples or [],
        business_impact=business_impact,
        recommended_fix=recommended_fix,
    )


def run_all(ctx: ScanContext) -> list[Finding]:
    """Run every registered check with per-check fault isolation (PRD F-CHK-6)."""
    findings: list[Finding] = []
    for fn in CHECKS:
        try:
            findings.extend(fn(ctx))
        except Exception as exc:  # noqa: BLE001 - one check must never abort the scan
            findings.append(
                Finding(
                    id=f"{getattr(fn, '__name__', 'unknown')}.error",
                    dimension=Dimension.ANOMALY,
                    severity=Severity.INFO,
                    status=Status.ERROR,
                    message=f"Check '{getattr(fn, '__name__', '?')}' failed: {exc}",
                )
            )
    return findings


def load_all_checks() -> None:
    """Import check modules so their @register decorators run."""
    from . import (  # noqa: F401
        completeness,
        consistency,
        integrity,
        privacy,
        timeliness,
        uniqueness,
        validity,
    )

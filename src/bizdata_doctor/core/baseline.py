"""Baselines & drift detection (PRD F-CHK-5, UC5).

A baseline is a previously saved scan result (JSON). Comparing a fresh scan to it surfaces:
- schema drift (added/removed columns, type changes),
- volume anomalies (row-count swings beyond a tolerance),
- score regressions.

These are emitted as ordinary Findings so they flow through scoring, reports, and the gate.
"""

from __future__ import annotations

import json
from pathlib import Path

from .models import Dimension, Finding, ScanResult, Severity, Status


class BaselineError(Exception):
    """Raised when a baseline file cannot be read/parsed (maps to CLI exit code 2)."""


def load_baseline(path: str | Path) -> ScanResult:
    p = Path(path)
    if not p.exists():
        raise BaselineError(f"Baseline file not found: {path}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return ScanResult.model_validate(data)
    except Exception as exc:  # noqa: BLE001
        raise BaselineError(f"Invalid baseline: {exc}") from exc


def save_baseline(result: ScanResult, path: str | Path) -> None:
    from ..reports.json_report import render_json

    Path(path).write_text(render_json(result), encoding="utf-8")


def diff_against_baseline(
    current: ScanResult, baseline: ScanResult, *, volume_tolerance: float = 0.2
) -> list[Finding]:
    """Compare ``current`` to ``baseline`` and return drift findings."""
    findings: list[Finding] = []

    cur_cols = {c.name: c for c in current.dataset.columns}
    base_cols = {c.name: c for c in baseline.dataset.columns}

    added = sorted(set(cur_cols) - set(base_cols))
    removed = sorted(set(base_cols) - set(cur_cols))

    if added:
        findings.append(
            Finding(
                id="schema_drift.columns_added",
                dimension=Dimension.CONSISTENCY,
                severity=Severity.MEDIUM,
                status=Status.WARN,
                message=f"New column(s) since baseline: {', '.join(added)}.",
                affected_count=len(added),
                business_impact="New columns may indicate an upstream schema change.",
                recommended_fix="Confirm the schema change is intended; update rules/contracts.",
            )
        )
    if removed:
        findings.append(
            Finding(
                id="schema_drift.columns_removed",
                dimension=Dimension.CONSISTENCY,
                severity=Severity.HIGH,
                status=Status.FAIL,
                message=f"Column(s) removed since baseline: {', '.join(removed)}.",
                affected_count=len(removed),
                business_impact="Removed columns break downstream reports/joins.",
                recommended_fix="Restore the columns or update dependents.",
            )
        )

    for name in sorted(set(cur_cols) & set(base_cols)):
        if cur_cols[name].inferred_type != base_cols[name].inferred_type:
            findings.append(
                Finding(
                    id="schema_drift.type_changed",
                    dimension=Dimension.CONSISTENCY,
                    severity=Severity.HIGH,
                    status=Status.FAIL,
                    column=name,
                    message=(
                        f"Column '{name}' type changed: "
                        f"{base_cols[name].inferred_type} -> {cur_cols[name].inferred_type}."
                    ),
                    business_impact="Type changes can silently corrupt downstream logic.",
                    recommended_fix=f"Investigate the source of the type change in '{name}'.",
                )
            )

    base_rows = baseline.dataset.row_count
    cur_rows = current.dataset.row_count
    if base_rows > 0:
        change = abs(cur_rows - base_rows) / base_rows
        if change > volume_tolerance:
            findings.append(
                Finding(
                    id="anomaly.volume_change",
                    dimension=Dimension.ANOMALY,
                    severity=Severity.MEDIUM,
                    status=Status.WARN,
                    message=(
                        f"Row count changed {change:.0%} vs baseline "
                        f"({base_rows:,} -> {cur_rows:,})."
                    ),
                    affected_count=abs(cur_rows - base_rows),
                    business_impact="Large volume swings can signal partial loads or duplication.",
                    recommended_fix="Verify the extract is complete and deduplicated.",
                )
            )

    if current.health_score.score < baseline.health_score.score:
        findings.append(
            Finding(
                id="anomaly.score_regression",
                dimension=Dimension.ANOMALY,
                severity=Severity.LOW,
                status=Status.WARN,
                message=(
                    f"Health score dropped {baseline.health_score.score} -> "
                    f"{current.health_score.score} vs baseline."
                ),
                business_impact="Data quality regressed compared to the last accepted run.",
                recommended_fix="Review new findings introduced since the baseline.",
            )
        )

    return findings

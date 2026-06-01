"""Completeness checks (PRD §22.1): missing values, empty columns/rows, required fields."""

from __future__ import annotations

import pandas as pd

from ..core.models import Dimension, Finding, Severity, Status
from .base import ScanContext, make_finding, pct, register


def null_mask(series: pd.Series) -> pd.Series:
    """Treat NaN/None and blank strings as missing, regardless of dtype."""
    base = series.isna()
    if not pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_datetime64_any_dtype(
        series
    ):
        blank = series.astype("string").str.strip().eq("")
        base = base | blank.fillna(False)
    return base


@register
def null_rate(ctx: ScanContext) -> list[Finding]:
    findings: list[Finding] = []
    total = ctx.row_count
    if total == 0:
        return findings
    thr = ctx.rules.thresholds.max_null_percentage if ctx.rules else None
    for col in ctx.df.columns:
        nulls = int(null_mask(ctx.df[col]).sum())
        if nulls == 0:
            continue
        ratio = pct(nulls, total)
        if thr is not None:
            if ratio <= thr:
                continue
            severity = Severity.HIGH
        elif ratio >= 0.5:
            severity = Severity.HIGH
        elif ratio >= 0.2:
            severity = Severity.MEDIUM
        else:
            severity = Severity.LOW
        findings.append(
            make_finding(
                check_id="completeness.null_rate",
                dimension=Dimension.COMPLETENESS,
                severity=severity,
                column=col,
                affected_count=nulls,
                total=total,
                message=f"Column '{col}' is missing {ratio:.1%} of values.",
                business_impact="Missing values skew aggregates and can break joins or imports.",
                recommended_fix=f"Backfill or drop rows where '{col}' is empty, or mark it optional.",
                status=Status.FAIL if severity.rank >= Severity.MEDIUM.rank else Status.WARN,
            )
        )
    return findings


@register
def empty_columns(ctx: ScanContext) -> list[Finding]:
    findings = []
    total = ctx.row_count
    for col in ctx.df.columns:
        if total == 0 or int(null_mask(ctx.df[col]).sum()) == total:
            findings.append(
                make_finding(
                    check_id="completeness.empty_column",
                    dimension=Dimension.COMPLETENESS,
                    severity=Severity.MEDIUM,
                    column=col,
                    affected_count=total,
                    total=total or 1,
                    message=f"Column '{col}' is entirely empty.",
                    business_impact="Empty columns add noise and may indicate a broken export.",
                    recommended_fix=f"Remove '{col}' or populate it before use.",
                )
            )
    return findings


@register
def required_columns(ctx: ScanContext) -> list[Finding]:
    if not ctx.rules:
        return []
    findings = []
    present = set(ctx.df.columns)
    for name, rule in ctx.rules.columns.items():
        if rule.required and name not in present:
            findings.append(
                make_finding(
                    check_id="completeness.required_column_missing",
                    dimension=Dimension.COMPLETENESS,
                    severity=Severity.CRITICAL,
                    column=name,
                    affected_count=ctx.row_count,
                    total=ctx.row_count or 1,
                    message=f"Required column '{name}' is missing from the dataset.",
                    business_impact="Downstream reports/pipelines depending on this column will fail.",
                    recommended_fix=f"Add the '{name}' column to the export.",
                )
            )
    return findings


@register
def empty_rows(ctx: ScanContext) -> list[Finding]:
    total = ctx.row_count
    if total == 0 or ctx.df.shape[1] == 0:
        return []
    mask = pd.concat([null_mask(ctx.df[c]) for c in ctx.df.columns], axis=1).all(axis=1)
    empty = int(mask.sum())
    if empty == 0:
        return []
    return [
        make_finding(
            check_id="completeness.empty_rows",
            dimension=Dimension.COMPLETENESS,
            severity=Severity.MEDIUM,
            affected_count=empty,
            total=total,
            message=f"{empty} fully empty row(s) found.",
            business_impact="Empty rows inflate counts and distort metrics.",
            recommended_fix="Drop fully empty rows during cleaning.",
        )
    ]

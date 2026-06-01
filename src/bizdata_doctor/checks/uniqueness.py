"""Uniqueness checks (PRD §22.3): duplicate keys, rows, and id-like columns."""

from __future__ import annotations

from ..core.models import Dimension, Finding, Severity
from .base import ScanContext, make_finding, register
from .completeness import null_mask

_ID_TOKENS = ("_id", "id", "email", "sku")


def _duplicate_count(series) -> int:
    s = series[~null_mask(series)]
    return int(s.duplicated().sum())


def _unique_required(ctx: ScanContext) -> set[str]:
    cols: set[str] = set()
    if ctx.rules:
        if ctx.rules.primary_key:
            cols.add(ctx.rules.primary_key)
        cols.update(name for name, r in ctx.rules.columns.items() if r.unique)
    return cols


@register
def duplicate_primary_key(ctx: ScanContext) -> list[Finding]:
    findings = []
    for col in _unique_required(ctx):
        if col not in ctx.df.columns:
            continue
        dups = _duplicate_count(ctx.df[col])
        if dups:
            findings.append(
                make_finding(
                    check_id="uniqueness.duplicate_key",
                    dimension=Dimension.UNIQUENESS,
                    severity=Severity.CRITICAL,
                    column=col,
                    affected_count=dups,
                    total=ctx.row_count,
                    message=f"Key column '{col}' has {dups} duplicate value(s).",
                    business_impact="Duplicate keys double-count records and break joins/reconciliation.",
                    recommended_fix=f"Deduplicate on '{col}' and enforce a unique constraint.",
                )
            )
    return findings


@register
def duplicate_rows(ctx: ScanContext) -> list[Finding]:
    if ctx.row_count == 0:
        return []
    dups = int(ctx.df.duplicated().sum())
    if not dups:
        return []
    thr = ctx.rules.thresholds.max_duplicate_percentage if ctx.rules else 0.0
    ratio = dups / ctx.row_count
    if ratio <= thr:
        return []
    return [
        make_finding(
            check_id="uniqueness.duplicate_rows",
            dimension=Dimension.UNIQUENESS,
            severity=Severity.HIGH,
            affected_count=dups,
            total=ctx.row_count,
            message=f"{dups} fully duplicate row(s) found ({ratio:.1%}).",
            business_impact="Duplicate rows inflate counts and revenue.",
            recommended_fix="Drop exact duplicate rows during ingestion.",
        )
    ]


@register
def duplicate_id_columns(ctx: ScanContext) -> list[Finding]:
    findings = []
    required = _unique_required(ctx)
    for col in ctx.df.columns:
        if col in required:
            continue  # already covered with higher severity
        low = col.lower()
        if not (low.endswith("_id") or low == "id" or "email" in low or "sku" in low):
            continue
        dups = _duplicate_count(ctx.df[col])
        if dups:
            findings.append(
                make_finding(
                    check_id="uniqueness.duplicate_id",
                    dimension=Dimension.UNIQUENESS,
                    severity=Severity.MEDIUM,
                    column=col,
                    affected_count=dups,
                    total=ctx.row_count,
                    message=f"Identifier-like column '{col}' has {dups} duplicate value(s).",
                    business_impact="Duplicated identifiers may indicate accidental repeats.",
                    recommended_fix=f"Confirm whether '{col}' should be unique and deduplicate.",
                )
            )
    return findings

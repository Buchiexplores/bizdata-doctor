"""Timeliness checks (PRD §22.5): future dates and stale data."""

from __future__ import annotations

import pandas as pd

from ..core.models import Dimension, Finding, Severity
from ..utils.dates import to_datetime
from .base import ScanContext, make_finding, register


def _date_columns(ctx: ScanContext) -> list[str]:
    cols = []
    for col in ctx.df.columns:
        if (
            ctx.rules
            and col in ctx.rules.columns
            and ctx.rules.columns[col].type == "date"
            or "date" in col.lower()
            or col.lower().endswith("_at")
        ):
            cols.append(col)
    return cols


@register
def future_dates(ctx: ScanContext) -> list[Finding]:
    findings = []
    now = pd.Timestamp.now()
    for col in _date_columns(ctx):
        parsed = to_datetime(ctx.df[col])
        count = int((parsed > now).sum())
        if count:
            findings.append(
                make_finding(
                    check_id="timeliness.future_dates",
                    dimension=Dimension.TIMELINESS,
                    severity=Severity.HIGH,
                    column=col,
                    affected_count=count,
                    total=ctx.row_count,
                    message=f"Column '{col}' has {count} date(s) in the future.",
                    business_impact="Future-dated records distort time-series and recognition.",
                    recommended_fix=f"Investigate clock/timezone issues or bad entries in '{col}'.",
                )
            )
    return findings


@register
def stale_data(ctx: ScanContext) -> list[Finding]:
    """Flag datasets whose most recent date is very old (default: > 365 days)."""
    findings: list[Finding] = []
    now = pd.Timestamp.now()
    threshold_days = int(ctx.extra.get("stale_after_days", 365))
    for col in _date_columns(ctx):
        parsed = to_datetime(ctx.df[col])
        if parsed.notna().sum() == 0:
            continue
        latest = parsed.max()
        age = (now - latest).days
        if age > threshold_days:
            findings.append(
                make_finding(
                    check_id="timeliness.stale_data",
                    dimension=Dimension.TIMELINESS,
                    severity=Severity.MEDIUM,
                    column=col,
                    affected_count=ctx.row_count,
                    total=ctx.row_count,
                    message=f"Most recent '{col}' is {age} days old.",
                    business_impact="Stale data leads to decisions based on outdated information.",
                    recommended_fix=f"Confirm the export is current; refresh the source for '{col}'.",
                )
            )
    return findings

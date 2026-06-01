"""Validity checks (PRD §22.2): formats, ranges, enums, types."""

from __future__ import annotations

import pandas as pd

from ..core.models import Dimension, Finding, Severity
from ..utils.dates import to_datetime
from ..utils.patterns import is_email, is_phone, is_url
from .base import ScanContext, make_finding, register
from .completeness import null_mask

_AMOUNT_TOKENS = ("amount", "total", "price", "revenue", "cost", "qty", "quantity", "balance")
_FORMAT_VALIDATORS = {"email": is_email, "phone": is_phone, "url": is_url}


def non_null_str(series: pd.Series) -> pd.Series:
    s = series[~null_mask(series)]
    return s.astype("string").str.strip()


def _infer_format(col: str) -> str | None:
    low = col.lower()
    if "email" in low:
        return "email"
    if "url" in low or "website" in low:
        return "url"
    if "phone" in low or "mobile" in low:
        return "phone"
    return None


def _date_validity_series(values: pd.Series) -> pd.Series:
    parsed = to_datetime(values)
    return parsed.notna()


@register
def invalid_format(ctx: ScanContext) -> list[Finding]:
    findings = []
    for col in ctx.df.columns:
        fmt = None
        if ctx.rules and col in ctx.rules.columns:
            fmt = ctx.rules.columns[col].type
        if fmt not in _FORMAT_VALIDATORS and fmt != "date":
            fmt = _infer_format(col)
        if not fmt:
            continue
        values = non_null_str(ctx.df[col])
        if values.empty:
            continue
        if fmt == "date":
            valid_mask = _date_validity_series(values)
        elif fmt in _FORMAT_VALIDATORS:
            valid_mask = values.map(_FORMAT_VALIDATORS[fmt])
        else:
            continue
        invalid = values[~valid_mask]
        if len(invalid) == 0:
            continue
        findings.append(
            make_finding(
                check_id=f"validity.invalid_{fmt}",
                dimension=Dimension.VALIDITY,
                severity=Severity.HIGH,
                column=col,
                affected_count=int(len(invalid)),
                total=ctx.row_count,
                samples=[] if ctx.redact else invalid.head(ctx.max_samples).tolist(),
                message=f"Column '{col}' has {len(invalid)} value(s) that are not a valid {fmt}.",
                business_impact=f"Invalid {fmt}s break communications, imports, and matching.",
                recommended_fix=f"Standardize or remove malformed {fmt} values in '{col}'.",
            )
        )
    return findings


@register
def out_of_range(ctx: ScanContext) -> list[Finding]:
    if not ctx.rules:
        return []
    findings = []
    for col, rule in ctx.rules.columns.items():
        if col not in ctx.df.columns or (rule.min is None and rule.max is None):
            continue
        numeric = pd.to_numeric(ctx.df[col], errors="coerce")
        mask = pd.Series(False, index=numeric.index)
        if rule.min is not None:
            mask |= numeric < rule.min
        if rule.max is not None:
            mask |= numeric > rule.max
        count = int(mask.sum())
        if count:
            findings.append(
                make_finding(
                    check_id="validity.out_of_range",
                    dimension=Dimension.VALIDITY,
                    severity=Severity.HIGH,
                    column=col,
                    affected_count=count,
                    total=ctx.row_count,
                    message=f"Column '{col}' has {count} value(s) outside [{rule.min}, {rule.max}].",
                    business_impact="Out-of-range values usually signal bad data entry or unit errors.",
                    recommended_fix=f"Investigate and correct outliers in '{col}'.",
                )
            )
    return findings


@register
def invalid_enum(ctx: ScanContext) -> list[Finding]:
    if not ctx.rules:
        return []
    findings = []
    for col, rule in ctx.rules.columns.items():
        if col not in ctx.df.columns or not rule.allowed_values:
            continue
        allowed = {str(v) for v in rule.allowed_values}
        values = non_null_str(ctx.df[col])
        invalid = values[~values.isin(allowed)]
        if len(invalid):
            findings.append(
                make_finding(
                    check_id="validity.invalid_enum",
                    dimension=Dimension.VALIDITY,
                    severity=Severity.MEDIUM,
                    column=col,
                    affected_count=int(len(invalid)),
                    total=ctx.row_count,
                    samples=invalid.unique()[: ctx.max_samples].tolist(),
                    message=f"Column '{col}' has values outside its allowed set.",
                    business_impact="Unexpected categories break segmentation and reporting.",
                    recommended_fix=f"Map values in '{col}' to one of: {sorted(allowed)}.",
                )
            )
    return findings


@register
def unexpected_negatives(ctx: ScanContext) -> list[Finding]:
    findings = []
    for col in ctx.df.columns:
        low = col.lower()
        if not any(tok in low for tok in _AMOUNT_TOKENS):
            continue
        if ctx.rules and col in ctx.rules.columns and ctx.rules.columns[col].min is not None:
            continue  # handled by out_of_range
        numeric = pd.to_numeric(ctx.df[col], errors="coerce")
        count = int((numeric < 0).sum())
        if count:
            findings.append(
                make_finding(
                    check_id="validity.unexpected_negative",
                    dimension=Dimension.VALIDITY,
                    severity=Severity.HIGH,
                    column=col,
                    affected_count=count,
                    total=ctx.row_count,
                    message=f"Column '{col}' has {count} negative value(s) where positive is expected.",
                    business_impact="Negative amounts/quantities corrupt revenue and inventory totals.",
                    recommended_fix=f"Verify sign conventions and correct negatives in '{col}'.",
                )
            )
    return findings

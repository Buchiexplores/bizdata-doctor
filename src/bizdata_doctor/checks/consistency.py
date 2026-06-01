"""Consistency checks (PRD §22.4) and YAML business-rule evaluation."""

from __future__ import annotations

from ..core.models import Dimension, Finding, Severity
from .base import ScanContext, make_finding, register
from .completeness import null_mask
from .validity import non_null_str


@register
def inconsistent_casing(ctx: ScanContext) -> list[Finding]:
    findings = []
    for col in ctx.df.columns:
        values = non_null_str(ctx.df[col])
        if values.empty:
            continue
        distinct = values.unique()
        if len(distinct) > 50:  # skip high-cardinality (likely free text/ids)
            continue
        lowered: dict[str, set[str]] = {}
        for v in distinct:
            lowered.setdefault(v.lower(), set()).add(v)
        clashes = {k: v for k, v in lowered.items() if len(v) > 1}
        if clashes:
            sample = next(iter(clashes.values()))
            findings.append(
                make_finding(
                    check_id="consistency.inconsistent_casing",
                    dimension=Dimension.CONSISTENCY,
                    severity=Severity.LOW,
                    column=col,
                    affected_count=len(clashes),
                    total=ctx.row_count,
                    samples=sorted(sample),
                    message=f"Column '{col}' mixes casing for {len(clashes)} category value(s).",
                    business_impact="Casing variants split groups in reports and segmentation.",
                    recommended_fix=f"Normalize casing in '{col}' (e.g., title- or lower-case).",
                )
            )
    return findings


@register
def business_rules(ctx: ScanContext) -> list[Finding]:
    if not ctx.rules or not ctx.rules.business_rules:
        return []
    findings = []
    df = ctx.df
    for rule in ctx.rules.business_rules:
        when, then = rule.when, rule.then
        if when.column not in df.columns or then.column not in df.columns:
            continue
        if when.equals is not None:
            subset = df[df[when.column].astype("string").str.strip() == str(when.equals)]
        else:
            subset = df[~null_mask(df[when.column])]
        if then.required:
            violating = subset[null_mask(subset[then.column])]
            count = int(len(violating))
            if count:
                findings.append(
                    make_finding(
                        check_id=f"business_rule.{rule.name}",
                        dimension=Dimension.BUSINESS_RULE,
                        severity=rule.severity,
                        column=then.column,
                        affected_count=count,
                        total=ctx.row_count,
                        message=(
                            f"Business rule '{rule.name}' violated: {count} row(s) where "
                            f"{when.column}={when.equals} but '{then.column}' is missing."
                        ),
                        business_impact="Business invariant broken; downstream logic may be wrong.",
                        recommended_fix=f"Ensure '{then.column}' is populated when the condition holds.",
                    )
                )
    return findings

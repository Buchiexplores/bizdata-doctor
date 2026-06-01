"""Privacy / PII checks (PRD §22 privacy dimension, S-3, S-4)."""

from __future__ import annotations

from ..core.models import Dimension, Finding, Severity, Status
from ..utils.patterns import is_email
from ..utils.sensitive import is_pii_column, is_sensitive_column
from .base import ScanContext, make_finding, register
from .validity import non_null_str


@register
def sensitive_columns(ctx: ScanContext) -> list[Finding]:
    findings = []
    for col in ctx.df.columns:
        if is_sensitive_column(col):
            findings.append(
                make_finding(
                    check_id="privacy.sensitive_column",
                    dimension=Dimension.PRIVACY,
                    severity=Severity.HIGH,
                    column=col,
                    affected_count=ctx.row_count,
                    total=ctx.row_count or 1,
                    message=f"Column '{col}' looks like a secret/sensitive field.",
                    business_impact="Secrets in datasets risk leakage to logs, reports, and AI.",
                    recommended_fix=f"Remove or vault '{col}'; never include it in shared exports.",
                )
            )
    return findings


@register
def pii_columns(ctx: ScanContext) -> list[Finding]:
    findings = []
    for col in ctx.df.columns:
        flagged = is_pii_column(col)
        if not flagged:
            values = non_null_str(ctx.df[col])
            if not values.empty and values.head(50).map(is_email).mean() > 0.8:
                flagged = True
        if flagged and not is_sensitive_column(col):
            findings.append(
                make_finding(
                    check_id="privacy.pii_column",
                    dimension=Dimension.PRIVACY,
                    severity=Severity.LOW,
                    column=col,
                    affected_count=ctx.row_count,
                    total=ctx.row_count or 1,
                    message=f"Column '{col}' likely contains PII.",
                    business_impact="PII carries compliance obligations (GDPR/CCPA).",
                    recommended_fix=f"Confirm '{col}' is needed; mask before sharing or sending to AI.",
                    status=Status.WARN,
                )
            )
    return findings

"""Integrity checks (PRD §22.6): cross-column relationships within a dataset.

Cross-*dataset* integrity (orders vs payments) is handled by the ``compare`` command.
"""

from __future__ import annotations

from ..core.models import Dimension, Finding, Severity
from ..utils.dates import to_datetime
from .base import ScanContext, make_finding, register


def _find(cols: list[str], *candidates: str) -> str | None:
    low = {c.lower(): c for c in cols}
    for cand in candidates:
        if cand in low:
            return low[cand]
    return None


@register
def date_order(ctx: ScanContext) -> list[Finding]:
    """Detect records where an 'end/due' date precedes its 'start/issue' date."""
    findings: list[Finding] = []
    cols = list(ctx.df.columns)
    pairs = [
        (_find(cols, "invoice_date", "issue_date"), _find(cols, "due_date")),
        (_find(cols, "start_date", "created_at"), _find(cols, "end_date", "closed_at")),
        (_find(cols, "order_date"), _find(cols, "ship_date", "delivery_date")),
    ]
    for start, end in pairs:
        if not start or not end:
            continue
        s = to_datetime(ctx.df[start])
        e = to_datetime(ctx.df[end])
        count = int((e < s).sum())
        if count:
            findings.append(
                make_finding(
                    check_id="integrity.date_order",
                    dimension=Dimension.INTEGRITY,
                    severity=Severity.HIGH,
                    column=end,
                    affected_count=count,
                    total=ctx.row_count,
                    message=f"{count} row(s) where '{end}' is before '{start}'.",
                    business_impact="Reversed dates break SLAs, aging reports, and reconciliation.",
                    recommended_fix=f"Correct records where '{end}' precedes '{start}'.",
                )
            )
    return findings

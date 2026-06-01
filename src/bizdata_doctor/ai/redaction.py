"""Build a privacy-safe AI payload — aggregates only, never raw rows (PRD F-AI-2, S-2)."""

from __future__ import annotations

from ..core.models import ScanResult, Status
from ..utils.sensitive import is_pii_column, is_sensitive_column


def build_ai_payload(result: ScanResult, *, allow_row_samples: bool = False) -> dict:
    """Produce the only structure ever sent to an LLM.

    Includes schema, score, and issue summaries. Sample values are stripped unless
    explicitly allowed AND the column is not sensitive/PII.
    """
    columns = []
    for c in result.dataset.columns:
        sensitive = is_sensitive_column(c.name) or is_pii_column(c.name)
        columns.append(
            {
                "name": c.name,
                "type": c.inferred_type,
                "null_pct": c.null_pct,
                "unique_pct": c.unique_pct,
                "sensitive": sensitive,
            }
        )

    findings = []
    for f in result.findings:
        if f.status not in (Status.FAIL, Status.WARN):
            continue
        safe_samples: list[str] = []
        if (
            allow_row_samples
            and f.column
            and not (is_sensitive_column(f.column) or is_pii_column(f.column))
        ):
            safe_samples = f.sample_values[:3]
        findings.append(
            {
                "id": f.id,
                "dimension": f.dimension.value,
                "severity": f.severity.value,
                "message": f.message,
                "column": f.column,
                "affected_pct": f.affected_pct,
                "samples": safe_samples,
            }
        )

    return {
        "dataset": {
            "name": result.dataset.name,
            "rows": result.dataset.row_count,
            "columns": result.dataset.column_count,
        },
        "schema": columns,
        "health_score": {"score": result.health_score.score, "status": result.health_score.status},
        "findings": findings,
    }

"""SARIF 2.1.0 output for GitHub code scanning ingestion (PRD F-OUT, A-2, A-5)."""

from __future__ import annotations

import json

from ..core.models import ScanResult, Severity, Status

# SARIF only has error/warning/note. Map severities onto those levels.
_LEVEL = {
    Severity.CRITICAL: "error",
    Severity.HIGH: "error",
    Severity.MEDIUM: "warning",
    Severity.LOW: "note",
    Severity.INFO: "note",
}


def render_sarif(result: ScanResult, *, tool_version: str) -> str:
    actionable = [f for f in result.findings if f.status in (Status.FAIL, Status.WARN)]
    rule_ids = sorted({f.id for f in actionable})
    rules = [
        {"id": rid, "name": rid, "shortDescription": {"text": rid}}
        for rid in rule_ids
    ]
    sarif_results = [
        {
            "ruleId": f.id,
            "level": _LEVEL[f.severity],
            "message": {"text": f.message},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": result.dataset.name},
                        "region": {"startLine": 1},
                    }
                }
            ],
            "properties": {
                "dimension": f.dimension.value,
                "column": f.column,
                "affected_count": f.affected_count,
            },
        }
        for f in actionable
    ]
    doc = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "bizdata-doctor",
                        "version": tool_version,
                        "informationUri": "https://github.com/okyke/bizdata-doctor",
                        "rules": rules,
                    }
                },
                "results": sarif_results,
            }
        ],
    }
    return json.dumps(doc, indent=2)

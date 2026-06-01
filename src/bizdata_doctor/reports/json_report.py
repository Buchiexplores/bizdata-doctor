"""Canonical JSON report (PRD F-OUT-1). Stable, versioned, diffable."""

from __future__ import annotations

import json

from ..core.models import ScanResult


def render_json(result: ScanResult, *, indent: int = 2, comparable: bool = False) -> str:
    data = result.model_dump(by_alias=True, mode="json")
    if comparable:
        # Drop volatile fields so two runs of the same data diff cleanly (PRD F-OUT-2).
        data.get("metadata", {}).pop("generated_at", None)
        data.get("metadata", {}).pop("source_fingerprint", None)
    return json.dumps(data, indent=indent, sort_keys=False, default=str)

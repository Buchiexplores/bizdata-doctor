"""Finding suppressions / baselines (PRD F-OUT-3).

A ``.bizdataignore`` file (YAML) lists findings to suppress, each with a required reason and
an optional expiry date. Suppressed findings are dropped before scoring so the gate is not
tripped by known/accepted issues — but expired suppressions are ignored (fail-open to visibility).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from .models import Finding


class Suppression(BaseModel):
    id: str  # check id, e.g. "completeness.null_rate"
    column: str | None = None  # optional column scope
    reason: str
    expires: date | None = None

    model_config = {"extra": "forbid"}

    def is_active(self, today: date | None = None) -> bool:
        if self.expires is None:
            return True
        return (today or date.today()) <= self.expires

    def matches(self, finding: Finding) -> bool:
        if finding.id != self.id:
            return False
        return not (self.column is not None and finding.column != self.column)


class SuppressionSet(BaseModel):
    suppressions: list[Suppression] = Field(default_factory=list)

    model_config = {"extra": "forbid"}

    def active(self, today: date | None = None) -> list[Suppression]:
        return [s for s in self.suppressions if s.is_active(today)]


class SuppressionError(Exception):
    """Raised for an invalid .bizdataignore file (maps to CLI exit code 2)."""


def load_suppressions(path: str | Path) -> SuppressionSet:
    p = Path(path)
    if not p.exists():
        raise SuppressionError(f"Suppressions file not found: {path}")
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise SuppressionError("Suppressions file must be a YAML mapping.")
    try:
        return SuppressionSet.model_validate(data)
    except Exception as exc:  # noqa: BLE001
        raise SuppressionError(f"Invalid suppressions: {exc}") from exc


def discover_suppressions(start: Path | None = None) -> SuppressionSet | None:
    """Find a .bizdataignore by walking up from ``start`` (or CWD)."""
    cur = (start or Path.cwd()).resolve()
    for directory in (cur, *cur.parents):
        candidate = directory / ".bizdataignore"
        if candidate.exists():
            return load_suppressions(candidate)
    return None


def apply_suppressions(
    findings: list[Finding], suppressions: SuppressionSet, today: date | None = None
) -> tuple[list[Finding], int]:
    """Return (kept_findings, suppressed_count)."""
    active = suppressions.active(today)
    if not active:
        return findings, 0
    kept: list[Finding] = []
    suppressed = 0
    for f in findings:
        if any(s.matches(f) for s in active):
            suppressed += 1
        else:
            kept.append(f)
    return kept, suppressed

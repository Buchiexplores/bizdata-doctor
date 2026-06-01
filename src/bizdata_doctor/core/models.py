"""Pydantic result models — the canonical, versioned data structures (PRD §6.1, §7.7).

All surfaces (CLI, SDK, MCP) return these models so output stays consistent and diffable.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from .constants import OUTPUT_SCHEMA_URL, OUTPUT_SCHEMA_VERSION, SCORE_BANDS


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

    @property
    def rank(self) -> int:
        order = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
        return order[self.value]


class Status(str, Enum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"
    ERROR = "error"


class Dimension(str, Enum):
    COMPLETENESS = "completeness"
    VALIDITY = "validity"
    UNIQUENESS = "uniqueness"
    CONSISTENCY = "consistency"
    TIMELINESS = "timeliness"
    INTEGRITY = "integrity"
    BUSINESS_RULE = "business_rule"
    ANOMALY = "anomaly"
    PRIVACY = "privacy"


class Finding(BaseModel):
    """A single data-quality finding (PRD F-CHK-4)."""

    id: str = Field(..., description="Stable check id, e.g. 'completeness.null_rate'.")
    dimension: Dimension
    severity: Severity
    status: Status
    message: str
    column: str | None = None
    affected_count: int = 0
    affected_pct: float = 0.0
    sample_values: list[str] = Field(default_factory=list)
    business_impact: str | None = None
    recommended_fix: str | None = None


class ColumnProfile(BaseModel):
    name: str
    dtype: str
    inferred_type: str = "unknown"
    count: int = 0
    null_count: int = 0
    null_pct: float = 0.0
    unique_count: int = 0
    unique_pct: float = 0.0
    min: Any | None = None
    max: Any | None = None
    mean: float | None = None
    top_values: list[tuple[str, int]] = Field(default_factory=list)
    sample_values: list[str] = Field(default_factory=list)


class DatasetProfile(BaseModel):
    name: str
    source_type: str
    row_count: int
    column_count: int
    columns: list[ColumnProfile] = Field(default_factory=list)


class Deduction(BaseModel):
    reason: str
    points: int


class HealthScore(BaseModel):
    score: int = Field(..., ge=0, le=100)
    status: str
    deductions: list[Deduction] = Field(default_factory=list)

    @staticmethod
    def band_for(score: int) -> str:
        for threshold, label in SCORE_BANDS:
            if score >= threshold:
                return label
        return "Unsafe"


class RunMetadata(BaseModel):
    tool_version: str
    schema_version: str = OUTPUT_SCHEMA_VERSION
    business_domain: str = "generic"
    rules_applied: bool = False
    config_hash: str | None = None
    source_fingerprint: str | None = None
    ai_provider: str | None = None
    ai_model: str | None = None
    suppressed_count: int = 0
    generated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class ScanResult(BaseModel):
    """The canonical scan output (PRD §7.7)."""

    schema_url: str = Field(default=OUTPUT_SCHEMA_URL, alias="$schema")
    dataset: DatasetProfile
    health_score: HealthScore
    findings: list[Finding] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    metadata: RunMetadata
    markdown_summary: str | None = None
    ai_summary: str | None = None

    model_config = {"populate_by_name": True}

    def worst_severity(self) -> Severity | None:
        actionable = [f for f in self.findings if f.status in (Status.FAIL, Status.WARN)]
        if not actionable:
            return None
        return max((f.severity for f in actionable), key=lambda s: s.rank)

    def counts_by_severity(self) -> dict[str, int]:
        out: dict[str, int] = {s.value: 0 for s in Severity}
        for f in self.findings:
            if f.status in (Status.FAIL, Status.WARN):
                out[f.severity.value] += 1
        return out


class CompareSummary(BaseModel):
    left_rows: int
    right_rows: int
    missing_from_right: int
    missing_from_left: int
    amount_mismatches: int


class CompareResult(BaseModel):
    summary: CompareSummary
    findings: list[Finding] = Field(default_factory=list)
    markdown_summary: str | None = None

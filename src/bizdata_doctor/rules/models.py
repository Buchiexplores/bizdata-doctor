"""Pydantic models for the declarative YAML rules contract (PRD §7.5)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from ..core.constants import RULES_SCHEMA_VERSION
from ..core.models import Severity


class ColumnRule(BaseModel):
    type: str | None = None  # string|number|integer|email|phone|url|date|boolean|currency
    required: bool = False
    unique: bool = False
    min: float | None = None
    max: float | None = None
    allowed_values: list[Any] | None = None
    no_future_dates: bool = False
    regex: str | None = None

    model_config = {"extra": "forbid"}


class Thresholds(BaseModel):
    max_null_percentage: float = 0.05
    max_duplicate_percentage: float = 0.0

    model_config = {"extra": "forbid"}


class BusinessRuleWhen(BaseModel):
    column: str
    equals: Any | None = None

    model_config = {"extra": "forbid"}


class BusinessRuleThen(BaseModel):
    column: str
    required: bool = False

    model_config = {"extra": "forbid"}


class BusinessRule(BaseModel):
    name: str
    when: BusinessRuleWhen
    then: BusinessRuleThen
    severity: Severity = Severity.HIGH

    model_config = {"extra": "forbid"}


class RuleSet(BaseModel):
    schema_version: str = RULES_SCHEMA_VERSION
    dataset: str | None = None
    description: str | None = None
    business_domain: str = "generic"
    primary_key: str | None = None
    thresholds: Thresholds = Field(default_factory=Thresholds)
    columns: dict[str, ColumnRule] = Field(default_factory=dict)
    business_rules: list[BusinessRule] = Field(default_factory=list)

    model_config = {"extra": "forbid"}

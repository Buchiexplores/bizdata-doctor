"""YAML rules parsing, validation, and domain rule-pack loading (PRD §7.5, F-YAML-2)."""

from __future__ import annotations

from importlib import resources
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from .models import RuleSet


class RulesError(Exception):
    """Raised on invalid rules files (maps to CLI exit code 2)."""


def _safe_load(text: str) -> dict[str, Any]:
    data = yaml.safe_load(text)  # safe_load: never executes arbitrary tags (PRD S-9)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise RulesError("Rules file must be a YAML mapping at the top level.")
    return data


def parse_rules(text: str) -> RuleSet:
    try:
        return RuleSet.model_validate(_safe_load(text))
    except ValidationError as exc:
        raise RulesError(_format_validation_error(exc)) from exc
    except yaml.YAMLError as exc:
        raise RulesError(f"Invalid YAML: {exc}") from exc


def load_rules_file(path: str | Path) -> RuleSet:
    p = Path(path)
    if not p.exists():
        raise RulesError(f"Rules file not found: {path}")
    return parse_rules(p.read_text(encoding="utf-8"))


def validate_rules_file(path: str | Path) -> tuple[bool, list[str], list[str]]:
    """Return (valid, errors, warnings). Warnings catch unknown keys via extra=forbid."""
    errors: list[str] = []
    warnings: list[str] = []
    try:
        load_rules_file(path)
    except RulesError as exc:
        errors.append(str(exc))
    return (not errors, errors, warnings)


def _format_validation_error(exc: ValidationError) -> str:
    parts = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err["loc"])
        parts.append(f"{loc}: {err['msg']}")
    return "Invalid rules: " + "; ".join(parts)


def list_rule_packs() -> list[dict[str, str]]:
    return [
        {"name": "generic", "description": "Baseline checks for any tabular business dataset."},
        {"name": "ecommerce", "description": "Orders, customers, payments, refunds, products."},
        {"name": "crm", "description": "Leads, contacts, accounts, and deal pipelines."},
        {"name": "finance", "description": "Invoices, payments, ledgers, and reconciliation."},
        {"name": "inventory", "description": "SKUs, stock levels, and warehouse movements."},
    ]


def load_rule_pack_text(name: str) -> str:
    try:
        files = resources.files("bizdata_doctor.rules.default_rules")
        return (files / f"{name}.yml").read_text(encoding="utf-8")
    except (FileNotFoundError, ModuleNotFoundError) as exc:
        raise RulesError(f"Unknown rule pack: {name}") from exc


def load_rule_pack(name: str) -> RuleSet:
    return parse_rules(load_rule_pack_text(name))

"""Infer a starter YAML rules file / data contract from a dataset (PRD infer command)."""

from __future__ import annotations

import pandas as pd
import yaml

from ..core.constants import RULES_SCHEMA_VERSION
from ..core.profiler import profile_dataset


def infer_ruleset_dict(df: pd.DataFrame, name: str, business_domain: str = "generic") -> dict:
    profile = profile_dataset(df, name, "inferred")
    columns: dict[str, dict] = {}
    primary_key: str | None = None

    for col in profile.columns:
        rule: dict = {}
        if col.inferred_type in ("integer", "number"):
            rule["type"] = "number"
        elif col.inferred_type in ("email", "url", "phone", "date"):
            rule["type"] = col.inferred_type
        else:
            rule["type"] = "string"

        # Required when observed mostly-complete.
        if col.null_pct <= 0.02:
            rule["required"] = True
        # Unique + PK candidate: fully unique, id-like, no nulls.
        looks_id = col.name.lower().endswith("_id") or col.name.lower() == "id"
        if col.unique_pct >= 0.99 and col.null_count == 0:
            rule["unique"] = True
            if primary_key is None and looks_id:
                primary_key = col.name
        if rule["type"] == "number" and col.min is not None and col.min >= 0:
            rule["min"] = 0
        if col.inferred_type == "date":
            rule["no_future_dates"] = True
        columns[col.name] = rule

    out: dict = {
        "schema_version": RULES_SCHEMA_VERSION,
        "dataset": name,
        "description": f"Inferred starter rules for {name}",
        "business_domain": business_domain,
    }
    if primary_key:
        out["primary_key"] = primary_key
    out["thresholds"] = {"max_null_percentage": 0.05, "max_duplicate_percentage": 0.0}
    out["columns"] = columns
    return out


def infer_rules_yaml(df: pd.DataFrame, name: str, business_domain: str = "generic") -> str:
    return yaml.safe_dump(
        infer_ruleset_dict(df, name, business_domain), sort_keys=False, default_flow_style=False
    )

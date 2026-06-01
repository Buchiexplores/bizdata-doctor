"""Shared service layer — the single engine behind CLI, SDK, and MCP (PRD §6.1, §21.1).

No surface duplicates this logic. Surfaces validate input, enforce policy, call here,
and format the returned models.
"""

from __future__ import annotations

import hashlib
from importlib.metadata import PackageNotFoundError, version

import pandas as pd

from .ai.summarizer import generate_summary
from .checks.base import ScanContext, load_all_checks, run_all
from .compare.reconciler import compare_datasets as _compare
from .connectors.registry import load_dataframe
from .core.models import (
    CompareResult,
    DatasetProfile,
    RunMetadata,
    ScanResult,
)
from .core.profiler import profile_dataset
from .core.scoring import compute_health_score
from .rules.infer import infer_rules_yaml
from .rules.models import RuleSet
from .rules.parser import load_rule_pack, load_rules_file

try:
    TOOL_VERSION = version("bizdata-doctor")
except PackageNotFoundError:  # running from source without install
    TOOL_VERSION = "0.1.0"

# Ensure all check modules are registered exactly once at import time.
load_all_checks()


def _resolve_rules(business_domain: str, rules_path: str | None) -> tuple[RuleSet | None, bool]:
    if rules_path:
        return load_rules_file(rules_path), True
    if business_domain and business_domain != "generic":
        return load_rule_pack(business_domain), True
    return None, False


def _fingerprint(df: pd.DataFrame) -> str:
    h = hashlib.sha256()
    h.update(",".join(map(str, df.columns)).encode())
    h.update(str(df.shape).encode())
    return h.hexdigest()[:16]


def scan_dataframe(
    df: pd.DataFrame,
    *,
    name: str,
    source_type: str = "dataframe",
    business_domain: str = "generic",
    rules: RuleSet | None = None,
    rules_applied: bool = False,
    redact: bool = True,
    include_ai_summary: bool = False,
    allow_row_samples: bool = False,
) -> ScanResult:
    """Core scan path. Pure given inputs (AI summary excepted)."""
    profile = profile_dataset(df, name, source_type)
    ctx = ScanContext(
        df=df,
        name=name,
        rules=rules,
        business_domain=business_domain,
        redact=redact,
    )
    findings = run_all(ctx)
    findings.sort(key=lambda f: (f.severity.rank, f.affected_pct), reverse=True)
    score = compute_health_score(findings)

    recommendations = [
        f.recommended_fix
        for f in findings
        if f.recommended_fix and f.status.value in ("fail", "warn")
    ][:10]

    ai_text = None
    ai_provider = ai_model = None
    if include_ai_summary:
        result_stub = ScanResult(
            dataset=profile,
            health_score=score,
            findings=findings,
            metadata=RunMetadata(tool_version=TOOL_VERSION, business_domain=business_domain),
        )
        ai_text, ai_provider, ai_model = generate_summary(
            result_stub, enabled=True, allow_row_samples=allow_row_samples
        )

    metadata = RunMetadata(
        tool_version=TOOL_VERSION,
        business_domain=business_domain,
        rules_applied=rules_applied,
        source_fingerprint=_fingerprint(df),
        ai_provider=ai_provider,
        ai_model=ai_model,
    )
    return ScanResult(
        dataset=profile,
        health_score=score,
        findings=findings,
        recommendations=list(dict.fromkeys(recommendations)),
        metadata=metadata,
        ai_summary=ai_text,
    )


def scan_dataset(
    source: str,
    *,
    business_domain: str = "generic",
    rules_path: str | None = None,
    sample: int | None = None,
    redact: bool = True,
    include_ai_summary: bool = False,
    allow_row_samples: bool = False,
) -> ScanResult:
    """Load a source and scan it. Raises SourceError / RulesError on bad input."""
    df, source_type = load_dataframe(source, sample=sample)
    rules, applied = _resolve_rules(business_domain, rules_path)
    from .connectors.base import Connector

    return scan_dataframe(
        df,
        name=Connector.dataset_name(source),
        source_type=source_type,
        business_domain=business_domain,
        rules=rules,
        rules_applied=applied,
        redact=redact,
        include_ai_summary=include_ai_summary,
        allow_row_samples=allow_row_samples,
    )


def profile_source(source: str, *, sample: int | None = None) -> DatasetProfile:
    df, source_type = load_dataframe(source, sample=sample)
    from .connectors.base import Connector

    return profile_dataset(df, Connector.dataset_name(source), source_type)


def infer_rules_for_source(
    source: str, *, business_domain: str = "generic", sample: int | None = None
) -> str:
    df, _ = load_dataframe(source, sample=sample)
    from .connectors.base import Connector

    return infer_rules_yaml(df, Connector.dataset_name(source), business_domain)


def compare_sources(
    left_source: str,
    right_source: str,
    *,
    left_key: str,
    right_key: str,
    left_amount: str | None = None,
    right_amount: str | None = None,
    amount_tolerance: float = 0.01,
) -> CompareResult:
    left, _ = load_dataframe(left_source)
    right, _ = load_dataframe(right_source)
    return _compare(
        left,
        right,
        left_key=left_key,
        right_key=right_key,
        left_amount=left_amount,
        right_amount=right_amount,
        amount_tolerance=amount_tolerance,
    )

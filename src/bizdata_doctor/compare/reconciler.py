"""Dataset comparison / reconciliation (PRD §16.4, compare command)."""

from __future__ import annotations

import pandas as pd

from ..core.models import (
    CompareResult,
    CompareSummary,
    Dimension,
    Finding,
    Severity,
    Status,
)


def _key_series(df: pd.DataFrame, key: str) -> pd.Series:
    return df[key].astype("string").str.strip()


def compare_datasets(
    left: pd.DataFrame,
    right: pd.DataFrame,
    *,
    left_key: str,
    right_key: str,
    left_amount: str | None = None,
    right_amount: str | None = None,
    amount_tolerance: float = 0.01,
) -> CompareResult:
    if left_key not in left.columns:
        raise KeyError(f"left_key '{left_key}' not in left dataset")
    if right_key not in right.columns:
        raise KeyError(f"right_key '{right_key}' not in right dataset")

    lkeys = set(_key_series(left, left_key).dropna())
    rkeys = set(_key_series(right, right_key).dropna())
    missing_from_right = lkeys - rkeys
    missing_from_left = rkeys - lkeys

    findings: list[Finding] = []
    if missing_from_right:
        findings.append(
            Finding(
                id="integrity.missing_from_right",
                dimension=Dimension.INTEGRITY,
                severity=Severity.HIGH,
                status=Status.FAIL,
                message=f"{len(missing_from_right)} key(s) in left missing from right.",
                affected_count=len(missing_from_right),
                sample_values=sorted(map(str, missing_from_right))[:5],
                business_impact="Records present on one side only signal sync/reconciliation gaps.",
                recommended_fix="Investigate unmatched records and reconcile the two sources.",
            )
        )
    if missing_from_left:
        findings.append(
            Finding(
                id="integrity.missing_from_left",
                dimension=Dimension.INTEGRITY,
                severity=Severity.HIGH,
                status=Status.FAIL,
                message=f"{len(missing_from_left)} key(s) in right missing from left.",
                affected_count=len(missing_from_left),
                sample_values=sorted(map(str, missing_from_left))[:5],
                business_impact="Records present on one side only signal sync/reconciliation gaps.",
                recommended_fix="Investigate unmatched records and reconcile the two sources.",
            )
        )

    amount_mismatches = 0
    if left_amount and right_amount:
        amount_mismatches = _count_amount_mismatches(
            left, right, left_key, right_key, left_amount, right_amount, amount_tolerance
        )
        if amount_mismatches:
            findings.append(
                Finding(
                    id="integrity.amount_mismatch",
                    dimension=Dimension.INTEGRITY,
                    severity=Severity.CRITICAL,
                    status=Status.FAIL,
                    message=f"{amount_mismatches} matched key(s) have mismatched amounts.",
                    affected_count=amount_mismatches,
                    business_impact="Amount mismatches mean money is unaccounted for.",
                    recommended_fix="Reconcile amounts for matched records.",
                )
            )

    summary = CompareSummary(
        left_rows=int(len(left)),
        right_rows=int(len(right)),
        missing_from_right=len(missing_from_right),
        missing_from_left=len(missing_from_left),
        amount_mismatches=amount_mismatches,
    )
    md = (
        f"Compared {summary.left_rows} left rows vs {summary.right_rows} right rows. "
        f"Missing from right: {summary.missing_from_right}, "
        f"missing from left: {summary.missing_from_left}, "
        f"amount mismatches: {summary.amount_mismatches}."
    )
    return CompareResult(summary=summary, findings=findings, markdown_summary=md)


def _count_amount_mismatches(
    left: pd.DataFrame,
    right: pd.DataFrame,
    left_key: str,
    right_key: str,
    left_amount: str,
    right_amount: str,
    tol: float,
) -> int:
    lhs = pd.DataFrame(
        {"k": _key_series(left, left_key), "a": pd.to_numeric(left[left_amount], errors="coerce")}
    ).dropna(subset=["k"])
    rhs = pd.DataFrame(
        {
            "k": _key_series(right, right_key),
            "a": pd.to_numeric(right[right_amount], errors="coerce"),
        }
    ).dropna(subset=["k"])
    merged = lhs.merge(rhs, on="k", suffixes=("_l", "_r"))
    diff = (merged["a_l"] - merged["a_r"]).abs()
    return int((diff > tol).sum())

"""Tests for finding suppressions / baselines (PRD F-OUT-3)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from bizdata_doctor.core.models import Dimension, Finding, Severity, Status
from bizdata_doctor.core.suppressions import (
    SuppressionError,
    SuppressionSet,
    apply_suppressions,
    load_suppressions,
)


def _f(check_id: str, column: str | None = None) -> Finding:
    return Finding(
        id=check_id,
        dimension=Dimension.VALIDITY,
        severity=Severity.HIGH,
        status=Status.FAIL,
        message="m",
        column=column,
    )


@pytest.mark.unit
def test_suppress_by_id():
    s = SuppressionSet.model_validate(
        {"suppressions": [{"id": "validity.invalid_email", "reason": "legacy data"}]}
    )
    kept, n = apply_suppressions([_f("validity.invalid_email"), _f("uniqueness.duplicate_key")], s)
    assert n == 1
    assert {f.id for f in kept} == {"uniqueness.duplicate_key"}


@pytest.mark.unit
def test_suppress_scoped_by_column():
    s = SuppressionSet.model_validate(
        {"suppressions": [{"id": "completeness.null_rate", "column": "notes", "reason": "ok"}]}
    )
    kept, n = apply_suppressions(
        [_f("completeness.null_rate", "notes"), _f("completeness.null_rate", "email")], s
    )
    assert n == 1
    assert kept[0].column == "email"


@pytest.mark.unit
def test_expired_suppression_is_ignored():
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    s = SuppressionSet.model_validate(
        {"suppressions": [{"id": "validity.invalid_email", "reason": "x", "expires": yesterday}]}
    )
    kept, n = apply_suppressions([_f("validity.invalid_email")], s)
    assert n == 0 and len(kept) == 1


@pytest.mark.unit
def test_load_suppressions_file(tmp_path):
    p = tmp_path / ".bizdataignore"
    p.write_text("suppressions:\n  - id: validity.invalid_email\n    reason: legacy\n")
    s = load_suppressions(p)
    assert len(s.suppressions) == 1


@pytest.mark.unit
def test_invalid_suppressions_raise(tmp_path):
    p = tmp_path / ".bizdataignore"
    p.write_text("suppressions:\n  - id: x\n")  # missing required reason
    with pytest.raises(SuppressionError):
        load_suppressions(p)

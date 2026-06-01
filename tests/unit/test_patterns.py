"""Unit tests for semantic-type patterns and sensitive-field helpers."""

from __future__ import annotations

import pytest

from bizdata_doctor.utils.patterns import (
    is_email,
    is_phone,
    is_url,
    luhn_valid,
)
from bizdata_doctor.utils.sensitive import (
    is_pii_column,
    is_sensitive_column,
    mask_value,
)


@pytest.mark.unit
@pytest.mark.parametrize(
    "value,ok",
    [("a@b.com", True), ("x@y.co.uk", True), ("not-email", False), ("a@b", False)],
)
def test_is_email(value, ok):
    assert is_email(value) is ok


@pytest.mark.unit
@pytest.mark.parametrize(
    "value,ok", [("https://x.com", True), ("ftp://x", False), ("x.com", False)]
)
def test_is_url(value, ok):
    assert is_url(value) is ok


@pytest.mark.unit
@pytest.mark.parametrize("value,ok", [("+1 (555) 123-4567", True), ("12345", False)])
def test_is_phone(value, ok):
    assert is_phone(value) is ok


@pytest.mark.unit
def test_luhn():
    assert luhn_valid("4111111111111111") is True
    assert luhn_valid("4111111111111112") is False


@pytest.mark.unit
def test_sensitive_and_pii_columns():
    assert is_sensitive_column("api_key")
    assert is_sensitive_column("Credit_Card_Number")
    assert not is_sensitive_column("order_id")
    assert is_pii_column("email")
    assert is_pii_column("first_name")


@pytest.mark.unit
def test_mask_value():
    assert mask_value("supersecret") == "***REDACTED***"
    assert mask_value("4111111111111111", keep=4).endswith("1111")

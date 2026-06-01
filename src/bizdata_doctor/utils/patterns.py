"""Compiled regex patterns and lightweight semantic-type detection helpers."""

from __future__ import annotations

import re

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)
# Permissive international phone: optional +, digits/spaces/dashes/parens, 7-15 digits.
PHONE_RE = re.compile(r"^\+?[\d\s\-().]{7,20}$")
PHONE_DIGITS_RE = re.compile(r"\d")
SSN_RE = re.compile(r"^\d{3}-?\d{2}-?\d{4}$")
# Credit-card-like: 13-19 digits, optionally separated by spaces/dashes.
CARD_RE = re.compile(r"^(?:\d[ -]?){13,19}$")
INT_RE = re.compile(r"^-?\d+$")
FLOAT_RE = re.compile(r"^-?\d*\.?\d+(?:[eE][+-]?\d+)?$")
CURRENCY_RE = re.compile(r"^[$€£¥]?\s?-?\d{1,3}(?:[,\s]?\d{3})*(?:\.\d+)?$")


def is_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value.strip()))


def is_url(value: str) -> bool:
    return bool(URL_RE.match(value.strip()))


def is_phone(value: str) -> bool:
    v = value.strip()
    if not PHONE_RE.match(v):
        return False
    return len(PHONE_DIGITS_RE.findall(v)) >= 7


def luhn_valid(digits: str) -> bool:
    nums = [int(c) for c in digits if c.isdigit()]
    if len(nums) < 13:
        return False
    checksum = 0
    parity = len(nums) % 2
    for i, n in enumerate(nums):
        if i % 2 == parity:
            n *= 2
            if n > 9:
                n -= 9
        checksum += n
    return checksum % 10 == 0

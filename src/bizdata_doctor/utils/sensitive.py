"""Sensitive-field detection and redaction (PRD S-2, S-4, F-AI-2).

Shared by the privacy check and the AI redaction layer so that the definition of
"sensitive" stays consistent across the product.
"""

from __future__ import annotations

# Column-name substrings that mark a field as secret/sensitive (PRD §15.6).
SENSITIVE_NAME_TOKENS = (
    "password",
    "passwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "access_key",
    "private_key",
    "ssn",
    "social_security",
    "credit_card",
    "card_number",
    "cardno",
    "cvv",
    "cvc",
    "bank_account",
    "account_number",
    "routing_number",
    "iban",
)

# Column-name substrings that indicate PII (lower severity than secrets).
PII_NAME_TOKENS = (
    "email",
    "phone",
    "mobile",
    "first_name",
    "last_name",
    "full_name",
    "address",
    "dob",
    "date_of_birth",
    "passport",
    "license",
)

REDACTION_MASK = "***REDACTED***"


def is_sensitive_column(name: str) -> bool:
    low = name.lower()
    return any(tok in low for tok in SENSITIVE_NAME_TOKENS)


def is_pii_column(name: str) -> bool:
    low = name.lower()
    return any(tok in low for tok in PII_NAME_TOKENS)


def mask_value(value: str, *, keep: int = 0) -> str:
    """Mask a value, optionally keeping the last ``keep`` characters."""
    if keep <= 0 or len(value) <= keep:
        return REDACTION_MASK
    return f"{REDACTION_MASK[:-3]}{value[-keep:]}"

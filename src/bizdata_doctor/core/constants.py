"""Stable constants and contracts for BizDataDoctor.

These values are part of the public contract and follow SemVer (see PRD §7.7, §11).
"""

from __future__ import annotations

# Schema version for the JSON output contract (PRD F-OUT-1).
OUTPUT_SCHEMA_VERSION = "1.0"
# Schema version for the YAML rules contract (PRD F-YAML-1).
RULES_SCHEMA_VERSION = "1.0"

OUTPUT_SCHEMA_URL = (
    "https://github.com/okyke/bizdata-doctor/blob/main/docs/schemas/scan-result.schema.json"
)

# Exit-code contract (PRD §7.7). Used by the CLI.
EXIT_OK = 0  # scan ran; quality gate passed
EXIT_GATE_FAILED = 1  # scan ran; quality gate failed
EXIT_USAGE = 2  # usage / configuration error
EXIT_SOURCE = 3  # source / connection error
EXIT_INTERNAL = 4  # internal error

# Health score bands (PRD §7.6).
SCORE_BANDS: list[tuple[int, str]] = [
    (90, "Excellent"),
    (80, "Good"),
    (70, "Needs Attention"),
    (50, "Risky"),
    (0, "Unsafe"),
]

BUSINESS_DOMAINS = ("generic", "ecommerce", "crm", "finance", "inventory")

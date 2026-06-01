"""BizDataDoctor — business data health checker (CLI + SDK + MCP server).

Public SDK (PRD §5.2):
    from bizdata_doctor import scan_dataset
    result = scan_dataset("orders.csv")
    print(result.health_score.score)
"""

from __future__ import annotations

from .core.models import (
    CompareResult,
    DatasetProfile,
    Finding,
    HealthScore,
    ScanResult,
    Severity,
    Status,
)
from .service import (
    TOOL_VERSION,
    compare_sources,
    infer_rules_for_source,
    profile_source,
    scan_dataframe,
    scan_dataset,
)

__version__ = TOOL_VERSION

__all__ = [
    "scan_dataset",
    "scan_dataframe",
    "profile_source",
    "infer_rules_for_source",
    "compare_sources",
    "ScanResult",
    "CompareResult",
    "DatasetProfile",
    "Finding",
    "HealthScore",
    "Severity",
    "Status",
    "__version__",
]

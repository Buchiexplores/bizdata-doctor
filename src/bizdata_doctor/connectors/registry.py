"""Connector registry + auto-detection (PRD F-SRC-1)."""

from __future__ import annotations

import pandas as pd

from .base import Connector, SourceError
from .csv_connector import CSVConnector
from .excel_connector import ExcelConnector
from .json_connector import JSONConnector
from .parquet_connector import ParquetConnector

_CONNECTORS: list[Connector] = [
    CSVConnector(),
    JSONConnector(),
    ParquetConnector(),
    ExcelConnector(),
]


def detect_connector(source: str) -> Connector:
    for conn in _CONNECTORS:
        if conn.can_handle(source):
            return conn
    raise SourceError(
        f"No connector for source '{source}'. Supported: csv, tsv, json, ndjson, parquet, xlsx."
    )


def load_dataframe(source: str, *, sample: int | None = None) -> tuple[pd.DataFrame, str]:
    """Return (dataframe, source_type). Raises SourceError on failure."""
    conn = detect_connector(source)
    df = conn.read(source, sample=sample)
    return df, conn.source_type

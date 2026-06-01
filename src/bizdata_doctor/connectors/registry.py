"""Connector registry + auto-detection (PRD F-SRC-1)."""

from __future__ import annotations

import pandas as pd

from .base import Connector, SourceError
from .csv_connector import CSVConnector
from .duckdb_connector import DuckDBConnector
from .excel_connector import ExcelConnector
from .json_connector import JSONConnector
from .parquet_connector import ParquetConnector
from .sql_connector import SQLConnector

_CONNECTORS: list[Connector] = [
    CSVConnector(),
    JSONConnector(),
    ParquetConnector(),
    ExcelConnector(),
    DuckDBConnector(),
    SQLConnector(),
]


def detect_connector(source: str) -> Connector:
    for conn in _CONNECTORS:
        if conn.can_handle(source):
            return conn
    raise SourceError(
        f"No connector for source '{source}'. Supported: csv, tsv, json, ndjson, parquet, "
        f"xlsx, duckdb, and SQL URIs (postgresql/mysql/sqlite)."
    )


def load_dataframe(
    source: str,
    *,
    sample: int | None = None,
    table: str | None = None,
    query: str | None = None,
) -> tuple[pd.DataFrame, str]:
    """Return (dataframe, source_type). Raises SourceError on failure."""
    conn = detect_connector(source)
    df = conn.read(source, sample=sample, table=table, query=query)
    return df, conn.source_type


def dataset_name_for(source: str) -> str:
    """Connector-aware dataset name (DB connectors hide credentials)."""
    return detect_connector(source).dataset_name(source)

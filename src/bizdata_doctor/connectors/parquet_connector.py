"""Parquet connector with a columnar fast path (PRD F-SRC-3)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .base import Connector, SourceError


class ParquetConnector(Connector):
    source_type = "parquet"

    def can_handle(self, source: str) -> bool:
        return source.lower().endswith((".parquet", ".pq"))

    def read(
        self,
        source: str,
        *,
        sample: int | None = None,
        table: str | None = None,
        query: str | None = None,
    ) -> pd.DataFrame:
        path = Path(source)
        if not path.exists():
            raise SourceError(f"File not found: {source}")
        try:
            df = pd.read_parquet(path)
        except Exception as exc:  # noqa: BLE001
            raise SourceError(
                f"Failed to read parquet '{source}': {exc}. Install pyarrow or fastparquet."
            ) from exc
        return df.head(sample) if sample else df

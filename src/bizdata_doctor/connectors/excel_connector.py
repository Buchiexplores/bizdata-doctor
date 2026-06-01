"""Excel connector. Safe-by-default: never evaluates formulas/macros (PRD S-9)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .base import Connector, SourceError


class ExcelConnector(Connector):
    source_type = "excel"

    def can_handle(self, source: str) -> bool:
        return source.lower().endswith((".xlsx", ".xls"))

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
            # openpyxl reads cached values, not formula logic, and runs no macros.
            df = pd.read_excel(path, dtype=str, engine="openpyxl")
        except ImportError as exc:
            raise SourceError("Reading .xlsx requires 'openpyxl' (pip install openpyxl).") from exc
        except Exception as exc:  # noqa: BLE001
            raise SourceError(f"Failed to read excel '{source}': {exc}") from exc
        return df.head(sample) if sample else df

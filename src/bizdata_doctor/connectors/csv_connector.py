"""CSV/TSV connector with gzip + streaming support (PRD F-SRC-1, F-SRC-3, S-8, S-9)."""

from __future__ import annotations

import gzip
from pathlib import Path

import pandas as pd

from .base import Connector, SourceError

# DoS guardrail: cap rows read in a single scan unless caller overrides (PRD S-8).
DEFAULT_MAX_ROWS = 5_000_000


class CSVConnector(Connector):
    source_type = "csv"

    def can_handle(self, source: str) -> bool:
        low = source.lower()
        return low.endswith((".csv", ".tsv", ".csv.gz", ".tsv.gz")) or source == "-"

    def read(
        self,
        source: str,
        *,
        sample: int | None = None,
        table: str | None = None,
        query: str | None = None,
    ) -> pd.DataFrame:
        sep = "\t" if ".tsv" in source.lower() else ","
        nrows = sample if sample else DEFAULT_MAX_ROWS
        try:
            if source == "-":
                import sys

                return pd.read_csv(sys.stdin, sep=sep, nrows=nrows, dtype=str, keep_default_na=True)
            path = Path(source)
            if not path.exists():
                raise SourceError(f"File not found: {source}")
            opener = gzip.open if source.lower().endswith(".gz") else open
            with opener(path, "rt", encoding="utf-8", errors="replace") as fh:
                return pd.read_csv(fh, sep=sep, nrows=nrows, dtype=str, keep_default_na=True)
        except SourceError:
            raise
        except pd.errors.EmptyDataError as exc:
            raise SourceError(f"Source is empty: {source}") from exc
        except Exception as exc:  # noqa: BLE001
            raise SourceError(f"Failed to read '{source}': {exc}") from exc

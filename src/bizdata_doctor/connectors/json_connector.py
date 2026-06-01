"""JSON / NDJSON connector (PRD §7.2)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .base import Connector, SourceError


class JSONConnector(Connector):
    source_type = "json"

    def can_handle(self, source: str) -> bool:
        return source.lower().endswith((".json", ".ndjson", ".jsonl"))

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
        lines = source.lower().endswith((".ndjson", ".jsonl"))
        try:
            df = pd.read_json(path, lines=lines, dtype=False)
        except ValueError:
            try:
                df = pd.read_json(path, lines=not lines, dtype=False)
            except Exception as exc:  # noqa: BLE001
                raise SourceError(f"Failed to parse JSON '{source}': {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            raise SourceError(f"Failed to read '{source}': {exc}") from exc
        return df.head(sample) if sample else df

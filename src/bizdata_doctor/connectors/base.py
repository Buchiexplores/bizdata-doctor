"""Connector contract (PRD F-SRC-5): read-only data sources returning a DataFrame."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class SourceError(Exception):
    """Raised for source/connection problems (maps to CLI exit code 3)."""


class Connector(ABC):
    """Read-only contract. Implementations MUST NOT mutate the source."""

    source_type: str = "unknown"

    @abstractmethod
    def can_handle(self, source: str) -> bool: ...

    @abstractmethod
    def read(self, source: str, *, sample: int | None = None) -> pd.DataFrame: ...

    @staticmethod
    def dataset_name(source: str) -> str:
        return Path(source).name or source

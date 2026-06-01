"""SQL database connector via SQLAlchemy (PRD §7.2: Postgres, MySQL, SQLite).

Read-only by contract (PRD S-4): we only issue SELECTs, validate table identifiers,
and apply a LIMIT to bound resource use. Credentials live in the URI/env, never logged.
"""

from __future__ import annotations

import re

import pandas as pd

from .base import Connector, SourceError

# A conservative identifier whitelist: optional schema-qualified name (PRD S-6).
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?$")

# URI schemes this connector handles.
_SCHEMES = ("postgresql://", "postgresql+", "postgres://", "mysql://", "mysql+", "sqlite://")

DEFAULT_LIMIT = 1_000_000


def validate_identifier(name: str) -> str:
    """Reject anything that is not a plain (optionally schema-qualified) identifier."""
    if not _IDENTIFIER_RE.match(name):
        raise SourceError(f"Unsafe SQL identifier: {name!r}")
    return name


def _looks_readonly(query: str) -> bool:
    head = query.lstrip().lower()
    return head.startswith(("select", "with"))


class SQLConnector(Connector):
    source_type = "sql"

    def can_handle(self, source: str) -> bool:
        low = source.lower()
        return any(low.startswith(s) for s in _SCHEMES)

    def read(
        self,
        source: str,
        *,
        sample: int | None = None,
        table: str | None = None,
        query: str | None = None,
    ) -> pd.DataFrame:
        try:
            from sqlalchemy import create_engine, text
        except ImportError as exc:  # pragma: no cover - dependency guard
            raise SourceError(
                "SQL sources require SQLAlchemy (pip install 'bizdata-doctor[sql]')."
            ) from exc

        limit = sample or DEFAULT_LIMIT
        if query:
            if not _looks_readonly(query):
                raise SourceError("Only read-only SELECT/WITH queries are allowed.")
            sql = query
        elif table:
            ident = validate_identifier(table)
            sql = f"SELECT * FROM {ident} LIMIT {int(limit)}"
        else:
            raise SourceError("A SQL source requires either --table or --query.")

        try:
            engine = create_engine(source)
            with engine.connect() as conn:
                df = pd.read_sql(text(sql), conn)
            engine.dispose()
        except SourceError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SourceError(f"Database read failed: {exc}") from exc
        return df.head(sample) if sample else df

    @staticmethod
    def dataset_name(source: str) -> str:
        # Avoid leaking credentials embedded in the URI.
        return "sql-source"

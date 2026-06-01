"""DuckDB connector (PRD §7.2). Handles .duckdb files and bigquery/snowflake via DuckDB extensions.

For v1 we cover local DuckDB databases and ad-hoc DuckDB SQL over files. Warehouse engines
(BigQuery, Snowflake, Redshift) are reachable through DuckDB extensions or their own SQLAlchemy
dialects; documented as v1.x. Read-only by contract.
"""

from __future__ import annotations

import pandas as pd

from .base import Connector, SourceError
from .sql_connector import DEFAULT_LIMIT, validate_identifier


class DuckDBConnector(Connector):
    source_type = "duckdb"

    def can_handle(self, source: str) -> bool:
        low = source.lower()
        return low.endswith((".duckdb", ".ddb")) or low.startswith("duckdb://")

    def read(
        self,
        source: str,
        *,
        sample: int | None = None,
        table: str | None = None,
        query: str | None = None,
    ) -> pd.DataFrame:
        try:
            import duckdb
        except ImportError as exc:  # pragma: no cover - dependency guard
            raise SourceError(
                "DuckDB sources require duckdb (pip install 'bizdata-doctor[sql]')."
            ) from exc

        path = source[len("duckdb://") :] if source.lower().startswith("duckdb://") else source
        limit = sample or DEFAULT_LIMIT
        if query:
            if not query.lstrip().lower().startswith(("select", "with")):
                raise SourceError("Only read-only SELECT/WITH queries are allowed.")
            sql = query
        elif table:
            ident = validate_identifier(table)
            sql = f"SELECT * FROM {ident} LIMIT {int(limit)}"
        else:
            raise SourceError("A DuckDB source requires either --table or --query.")

        try:
            con = duckdb.connect(path, read_only=True)
            df = con.execute(sql).fetch_df()
            con.close()
        except SourceError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SourceError(f"DuckDB read failed: {exc}") from exc
        return df.head(sample) if sample else df

    @staticmethod
    def dataset_name(source: str) -> str:
        return "duckdb-source"

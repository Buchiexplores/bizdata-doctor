# Data Sources

BizDataDoctor auto-detects the source type and reads it **read-only**.

## Files

| Format | Extensions | Notes |
|---|---|---|
| CSV / TSV | `.csv`, `.tsv`, `.csv.gz`, `.tsv.gz` | gzip supported; stdin via `-` |
| JSON / NDJSON | `.json`, `.ndjson`, `.jsonl` | array or line-delimited |
| Parquet | `.parquet`, `.pq` | columnar fast path (needs `pyarrow`) |
| Excel | `.xlsx`, `.xls` | macros/formulas never executed (needs `openpyxl`) |

```bash
bizdata-doctor doctor data.csv
cat data.csv | bizdata-doctor doctor -
```

## Databases (`[sql]` extra)

```bash
pip install "bizdata-doctor[sql]"
```

Connections are **read-only**: only `SELECT`/`WITH` queries run, table names are validated against a
strict identifier whitelist, and a `LIMIT` is applied. Credentials come from the URI/env and are
never logged — the dataset name is reported as `sql-source`.

```bash
# By table
bizdata-doctor doctor "postgresql://user:pass@host:5432/db" --table public.orders -d ecommerce

# By query
bizdata-doctor doctor "mysql+pymysql://user:pass@host/db" \
  --query "SELECT * FROM orders WHERE created_at > '2026-01-01'"

# SQLite / DuckDB
bizdata-doctor doctor "sqlite:///./local.db" --table customers
bizdata-doctor doctor warehouse.duckdb --table fact_sales
```

Supported via SQLAlchemy: PostgreSQL, MySQL, SQLite (install the matching driver, e.g. `psycopg`,
`pymysql`). DuckDB databases are read directly. Warehouses (BigQuery, Snowflake, Redshift) are
reachable through their SQLAlchemy dialects or DuckDB extensions.

## Resource limits

All sources are treated as untrusted: row caps bound memory, compressed inputs are guarded against
zip-bombs, and Excel formulas/macros are never evaluated.

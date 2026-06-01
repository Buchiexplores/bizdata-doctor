"""SQL + DuckDB connector tests using local SQLite/DuckDB (no external services)."""

from __future__ import annotations

import sqlite3

import pytest

import bizdata_doctor as bdd
from bizdata_doctor.connectors.base import SourceError
from bizdata_doctor.connectors.sql_connector import validate_identifier


@pytest.fixture
def sqlite_db(tmp_path):
    db = tmp_path / "biz.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE orders (order_id TEXT, customer_id TEXT, order_total REAL, status TEXT)"
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?,?,?,?)",
        [("A1", "C1", 10.0, "paid"), ("A1", "C2", -5.0, "paid"), ("A3", "C3", 20.0, "pending")],
    )
    conn.commit()
    conn.close()
    return db


@pytest.mark.integration
def test_sqlite_scan_via_table(sqlite_db):
    uri = f"sqlite:///{sqlite_db}"
    result = bdd.scan_dataset(uri, table="orders", business_domain="ecommerce")
    assert result.dataset.row_count == 3
    assert result.dataset.name == "sql-source"  # credentials not leaked
    ids = {f.id for f in result.findings}
    assert "uniqueness.duplicate_key" in ids


@pytest.mark.integration
def test_sqlite_scan_via_query(sqlite_db):
    uri = f"sqlite:///{sqlite_db}"
    result = bdd.scan_dataset(uri, query="SELECT * FROM orders WHERE status = 'paid'")
    assert result.dataset.row_count == 2


@pytest.mark.integration
def test_sql_rejects_non_select(sqlite_db):
    uri = f"sqlite:///{sqlite_db}"
    with pytest.raises(SourceError):
        bdd.scan_dataset(uri, query="DROP TABLE orders")


@pytest.mark.integration
def test_sql_requires_table_or_query(sqlite_db):
    uri = f"sqlite:///{sqlite_db}"
    with pytest.raises(SourceError):
        bdd.scan_dataset(uri)


@pytest.mark.unit
@pytest.mark.parametrize("bad", ["orders; DROP TABLE x", "a b", "1abc", "", "tbl--"])
def test_validate_identifier_rejects(bad):
    with pytest.raises(SourceError):
        validate_identifier(bad)


@pytest.mark.unit
@pytest.mark.parametrize("good", ["orders", "public.orders", "_x", "Schema1.Table_2"])
def test_validate_identifier_accepts(good):
    assert validate_identifier(good) == good


@pytest.mark.integration
def test_duckdb_scan(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    db = tmp_path / "w.duckdb"
    con = duckdb.connect(str(db))
    con.execute("CREATE TABLE t (id INTEGER, v TEXT)")
    con.execute("INSERT INTO t VALUES (1, 'a'), (2, 'b')")
    con.close()
    result = bdd.scan_dataset(str(db), table="t")
    assert result.dataset.row_count == 2

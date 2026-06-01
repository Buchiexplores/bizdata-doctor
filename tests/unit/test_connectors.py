"""Connector tests across formats (PRD §7.2)."""

from __future__ import annotations

import gzip

import pandas as pd
import pytest

from bizdata_doctor.connectors.base import SourceError
from bizdata_doctor.connectors.registry import detect_connector, load_dataframe


@pytest.mark.unit
def test_csv_roundtrip(tmp_path):
    p = tmp_path / "a.csv"
    p.write_text("x,y\n1,2\n3,4\n")
    df, st = load_dataframe(str(p))
    assert st == "csv" and df.shape == (2, 2)


@pytest.mark.unit
def test_tsv(tmp_path):
    p = tmp_path / "a.tsv"
    p.write_text("x\ty\n1\t2\n")
    df, _ = load_dataframe(str(p))
    assert list(df.columns) == ["x", "y"]


@pytest.mark.unit
def test_gzip_csv(tmp_path):
    p = tmp_path / "a.csv.gz"
    with gzip.open(p, "wt") as fh:
        fh.write("x,y\n1,2\n")
    df, _ = load_dataframe(str(p))
    assert df.shape == (1, 2)


@pytest.mark.unit
def test_json(tmp_path):
    p = tmp_path / "a.json"
    p.write_text('[{"x": 1, "y": 2}, {"x": 3, "y": 4}]')
    df, st = load_dataframe(str(p))
    assert st == "json" and df.shape == (2, 2)


@pytest.mark.unit
def test_ndjson(tmp_path):
    p = tmp_path / "a.ndjson"
    p.write_text('{"x": 1}\n{"x": 2}\n')
    df, _ = load_dataframe(str(p))
    assert len(df) == 2


@pytest.mark.unit
def test_parquet(tmp_path):
    pytest.importorskip("pyarrow")
    p = tmp_path / "a.parquet"
    pd.DataFrame({"x": [1, 2]}).to_parquet(p)
    df, st = load_dataframe(str(p))
    assert st == "parquet" and len(df) == 2


@pytest.mark.unit
def test_sample_limits_rows(tmp_path):
    p = tmp_path / "a.csv"
    p.write_text("x\n" + "\n".join(str(i) for i in range(100)) + "\n")
    df, _ = load_dataframe(str(p), sample=10)
    assert len(df) == 10


@pytest.mark.unit
def test_missing_file_raises():
    with pytest.raises(SourceError):
        load_dataframe("/no/such/file.csv")


@pytest.mark.unit
def test_unknown_format_raises(tmp_path):
    p = tmp_path / "a.xyz"
    p.write_text("data")
    with pytest.raises(SourceError):
        detect_connector(str(p))

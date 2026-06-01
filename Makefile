.PHONY: install dev test cov lint type fmt sample scan clean

PY ?= ./.venv/bin/python

install:
	$(PY) -m pip install -e .

dev:
	$(PY) -m pip install -e ".[dev,mcp]"

test:
	$(PY) -m pytest

cov:
	$(PY) -m pytest --cov --cov-report=term-missing

lint:
	$(PY) -m ruff check src tests

fmt:
	$(PY) -m ruff format src tests

type:
	$(PY) -m mypy

sample:
	$(PY) -m bizdata_doctor.cli.main sample-data --type ecommerce --output ./examples/ecommerce

scan:
	$(PY) -m bizdata_doctor.cli.main doctor ./examples/ecommerce/orders.csv

clean:
	rm -rf build dist *.egg-info .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov

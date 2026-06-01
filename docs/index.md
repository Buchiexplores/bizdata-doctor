# BizDataDoctor

> Open-source, AI-powered **business data health checker** and **MCP server** for trusted business data.

BizDataDoctor scans business datasets and answers one question: **"Can I trust this data?"**

It detects missing values, duplicates, invalid emails/dates, future dates, negative revenue, schema
drift, anomalies, reconciliation mismatches, and business-rule violations — then produces a graded,
actionable health report. It runs locally and privately, and plugs into the CLI, Python, CI/CD,
Docker, and any MCP-compatible AI assistant.

## Why

- **Local-first & private by default** — no data leaves your machine unless you enable AI.
- **One engine, three surfaces** — CLI, Python SDK, and a first-class MCP server.
- **CI-ready** — documented exit codes, quality gates, SARIF + JUnit output.
- **Production-grade** — versioned schemas, supply-chain hardening, observability.

## Install

```bash
pip install bizdata-doctor            # core (CSV/JSON/Parquet/Excel)
pip install "bizdata-doctor[mcp]"     # + MCP server
pip install "bizdata-doctor[sql]"     # + Postgres/MySQL/SQLite/DuckDB
pip install "bizdata-doctor[all]"     # everything
```

## 60-second tour

```bash
bizdata-doctor sample-data --type ecommerce -o ./examples/ecommerce
bizdata-doctor doctor ./examples/ecommerce/orders.csv -d ecommerce
```

Continue with [Getting Started](getting-started.md).

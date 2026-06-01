# BizDataDoctor

> Open-source, AI-powered **business data health checker** and **MCP server** for trusted business data.

`bizdata-doctor` scans business datasets (CSV, JSON, Parquet, Excel) and detects data-quality
issues — missing values, duplicates, invalid emails/dates, future dates, negative revenue, schema
problems, anomalies, reconciliation mismatches, and business-rule violations — then produces a
graded, actionable **data health report**. It runs locally, privately, and plugs into CLI, Python,
CI/CD, Docker, and **any MCP-compatible AI assistant**.

It answers one question: **"Can I trust this business data?"**

> **Under development** — This codebase is still being actively developed. APIs, CLI options,
> and report formats may change before a stable release. Pin a version in production and
> watch releases for breaking changes.

- **Local-first & private by default** — no data leaves your machine unless you explicitly enable AI.
- **Three surfaces, one engine** — CLI, Python SDK, and a first-class MCP server share the same core.
- **CI-ready** — exit codes, quality gates, and SARIF/JUnit output.

License: **Apache-2.0**.

---

## Install

```bash
pip install bizdata-doctor          # core (CSV/JSON/Parquet/Excel)
pip install "bizdata-doctor[mcp]"   # + MCP server
pip install "bizdata-doctor[sql]"   # + Postgres/MySQL/SQLite/DuckDB
pip install "bizdata-doctor[all]"   # everything (mcp + ai + sql + excel + parquet)
```

## Quickstart (CLI)

```bash
# Generate sample data with intentional issues
bizdata-doctor sample-data --type ecommerce --output ./examples/ecommerce

# Scan it
bizdata-doctor doctor ./examples/ecommerce/orders.csv

# Apply a business-domain rule pack and gate a pipeline
bizdata-doctor doctor ./examples/ecommerce/orders.csv -d ecommerce --fail-on critical

# Machine-readable output for CI
bizdata-doctor doctor orders.csv --format sarif -o results.sarif
bizdata-doctor doctor orders.csv --format junit -o results.xml

# Infer a starter rules file / data contract
bizdata-doctor infer orders.csv -d ecommerce -o orders.rules.yml

# Compare two exports (reconciliation)
bizdata-doctor compare orders.csv payments.csv --left-key order_id --right-key order_id

# Scan a database table or query (read-only)
bizdata-doctor doctor "postgresql://user:pass@host/db" --table public.orders -d ecommerce

# Track drift against a prior run
bizdata-doctor doctor orders.csv -f json -o baseline.json
bizdata-doctor doctor orders.csv --baseline baseline.json
```

### Databases, baselines & suppressions

- **Databases** (`[sql]` extra): Postgres, MySQL, SQLite, DuckDB via `--table`/`--query` —
  read-only, identifier-validated, credentials never logged.
- **Baselines**: pass a prior JSON result with `--baseline` to detect schema drift, volume
  anomalies, and score regressions.
- **Suppressions**: a `.bizdataignore` file suppresses accepted findings (with a required reason
  and optional expiry) so they don't trip the gate.

### Exit codes (CI contract)

| Code | Meaning |
|---|---|
| 0 | Scan ran; quality gate passed |
| 1 | Scan ran; quality gate **failed** (`--fail-on` / `--min-score`) |
| 2 | Usage / configuration error |
| 3 | Source / connection error |
| 4 | Internal error |

## Python SDK

```python
from bizdata_doctor import scan_dataset

result = scan_dataset("orders.csv", business_domain="ecommerce")
print(result.health_score.score, result.health_score.status)
for f in result.findings:
    print(f.severity, f.id, f.message)
```

## MCP server

```bash
# Local stdio (default), read-only, restricted to one directory
bizdata-doctor mcp serve --transport stdio --allowed-dir ./examples --read-only
```

Claude Desktop config (`examples/mcp/claude_desktop_config.example.json`):

```json
{
  "mcpServers": {
    "bizdata-doctor": {
      "command": "bizdata-doctor",
      "args": ["mcp", "serve", "--transport", "stdio",
               "--allowed-dir", "/absolute/path/to/business-data", "--read-only"]
    }
  }
}
```

**Tools:** `scan_dataset`, `profile_dataset`, `infer_rules`, `compare_datasets`, `explain_issue`,
`list_rule_packs`, `validate_rules_file`, `generate_report`.
**Resources:** `bizdata://rule-packs[/…]`, `bizdata://examples`, `bizdata://docs/…`.
**Prompts:** `audit_business_dataset`, `prepare_data_for_ai_automation`, `reconcile_business_exports`.

### MCP security model

- Read-only by default; writes require `--enable-write-tools`.
- Filesystem access restricted to `--allowed-dir` (path traversal & symlink escapes blocked).
- No shell/SQL execution is ever exposed.
- AI is off by default; no raw rows are sent to any LLM — only redacted aggregates.

## Docker

```bash
docker run --rm -v "$(pwd):/data" okyke/bizdata-doctor doctor /data/orders.csv
```

## Data-quality dimensions

Completeness · Validity · Uniqueness · Consistency · Timeliness · Integrity · Business-rule
compliance · Anomaly · Privacy/PII.

## Development

```bash
make dev     # editable install with dev + mcp extras
make test    # pytest
make cov     # coverage (CI enforces >= 80%)
make lint    # ruff
make type    # mypy
```

See the [documentation site](https://github.com/okyke/bizdata-doctor) for full usage,
[SECURITY.md](SECURITY.md) for the security policy, and [CONTRIBUTING.md](CONTRIBUTING.md) to
contribute.

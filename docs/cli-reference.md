# CLI Reference

All commands share the canonical `bizdata-doctor` entry point (`bizdata` is an alias).

## `doctor` (alias: `scan`)

Run a full health scan and set the exit code per the quality gate.

```bash
bizdata-doctor doctor <source> [options]
```

| Option | Description |
|---|---|
| `-d, --business-domain` | `generic\|ecommerce\|crm\|finance\|inventory` |
| `--rules <file>` | YAML rules file |
| `-f, --format` | `tty\|json\|md\|html\|sarif\|junit` |
| `-o, --output <file>` | Write report to a file |
| `--fail-on` | `critical\|high\|medium\|low\|none` (default `critical`) |
| `--min-score <0-100>` | Fail if score below threshold |
| `--sample <n>` | Scan only the first N rows |
| `--table <name>` | Table name (SQL/DuckDB sources) |
| `--query <sql>` | Read-only SELECT (SQL/DuckDB sources) |
| `--baseline <file>` | Prior JSON result for drift detection |
| `--suppressions <file>` | Path to a `.bizdataignore` |
| `--no-suppress` | Ignore any discovered `.bizdataignore` |
| `--ai` | Enable AI summary (off by default) |
| `--allow-row-samples` | Allow sample values in output / AI payload |

## `profile`

```bash
bizdata-doctor profile <source> [--sample N]
```

## `validate`

```bash
bizdata-doctor validate <source> --rules rules.yml [--fail-on high]
```

## `infer`

```bash
bizdata-doctor infer <source> -d ecommerce -o orders.rules.yml
```

## `compare`

```bash
bizdata-doctor compare <left> <right> --left-key K --right-key K \
  [--left-amount A --right-amount A --amount-tolerance 0.01]
```

## `sample-data`

```bash
bizdata-doctor sample-data --type ecommerce|crm|finance|inventory -o ./out
```

## `rules`

```bash
bizdata-doctor rules list
```

## `mcp serve`

See [MCP Server](mcp-server.md).

## `version`

```bash
bizdata-doctor version
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Scan ran; quality gate passed |
| 1 | Scan ran; quality gate **failed** |
| 2 | Usage / configuration error |
| 3 | Source / connection error |
| 4 | Internal error |

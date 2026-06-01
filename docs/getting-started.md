# Getting Started

## Install

```bash
pip install "bizdata-doctor[all]"
```

## Your first scan

Generate sample data (seeded with intentional issues) and scan it:

```bash
bizdata-doctor sample-data --type ecommerce -o ./examples/ecommerce
bizdata-doctor doctor ./examples/ecommerce/orders.csv -d ecommerce
```

You'll get a graded report: a 0–100 health score, a band (Excellent → Unsafe), and a prioritized
table of findings with business impact and recommended fixes.

## Gate a pipeline

```bash
# Exit 1 if any critical issue is found
bizdata-doctor doctor orders.csv -d ecommerce --fail-on critical

# Exit 1 if the health score drops below 80
bizdata-doctor doctor orders.csv --min-score 80
```

See the [exit-code contract](cli-reference.md#exit-codes).

## Machine-readable output

```bash
bizdata-doctor doctor orders.csv -f json   -o result.json
bizdata-doctor doctor orders.csv -f sarif  -o result.sarif   # GitHub code scanning
bizdata-doctor doctor orders.csv -f junit  -o result.xml     # CI test reporters
```

## Python SDK

```python
from bizdata_doctor import scan_dataset

result = scan_dataset("orders.csv", business_domain="ecommerce")
print(result.health_score.score, result.health_score.status)
for f in result.findings:
    print(f.severity, f.id, f.message)
```

## Next steps

- [Connect a database](data-sources.md)
- [Write YAML rules](rules-yaml.md)
- [Track drift with baselines](baselines.md)
- [Use the MCP server with an AI assistant](mcp-server.md)

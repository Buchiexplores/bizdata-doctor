# MCP Server

BizDataDoctor ships a first-class MCP server so AI assistants can inspect business data safely.

```bash
pip install "bizdata-doctor[mcp]"
bizdata-doctor mcp serve --transport stdio --allowed-dir ./data --read-only
```

## Transports

- **stdio** (default) — ideal for desktop AI clients.
- **streamable HTTP** — `--transport http --host 127.0.0.1 --port 8765`. See [MCP Security](mcp-security.md) for auth.

## Tools

| Tool | Purpose |
|---|---|
| `scan_dataset` | Full health scan |
| `profile_dataset` | Profile only |
| `infer_rules` | Generate a starter rules/contract |
| `compare_datasets` | Reconcile two datasets |
| `explain_issue` | Business-friendly explanation |
| `list_rule_packs_tool` | List domain packs |
| `validate_rules_file_tool` | Validate a rules file |
| `generate_report` | Render a report (write needs `--enable-write-tools`) |

## Resources

`bizdata://rule-packs`, `bizdata://rule-packs/{ecommerce|crm|finance|inventory}`,
`bizdata://docs/security`.

## Prompts

`audit_business_dataset`, `prepare_data_for_ai_automation`, `reconcile_business_exports`.

## Claude Desktop config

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

## Example questions

- "Scan my `orders.csv` and tell me if it's safe for revenue reporting."
- "Compare Shopify orders and Stripe payments using `order_id`."
- "Generate a data contract for this CRM leads export."

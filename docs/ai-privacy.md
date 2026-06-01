# AI & Privacy

AI summaries are **optional** and **off by default**. The deterministic scan and report work
identically with or without AI — the AI layer only adds a narrative.

## Privacy boundary

When enabled, only **redacted aggregates** are sent to the LLM:

- dataset shape (rows/columns) and per-column schema (name, inferred type, null %, unique %),
- the health score and issue summaries (id, severity, message, affected %).

**Raw rows are never sent.** Sensitive/PII columns are flagged and their sample values excluded.
Sample values are only ever included with explicit `--allow-row-samples`, and never for
sensitive/PII columns.

## Enable AI

```bash
export BIZDATA_AI_PROVIDER=openai
export BIZDATA_AI_MODEL=gpt-4.1-mini
export BIZDATA_AI_API_KEY=sk-...
bizdata-doctor doctor orders.csv --ai
```

Providers are pluggable via LiteLLM (hosted OpenAI-compatible APIs **and** local models such as
Ollama). If AI is enabled but unconfigured or unavailable, BizDataDoctor falls back to a
deterministic templated summary — it never fails a scan because of AI.

## In the MCP server

AI is disabled unless the server is started with `--enable-ai`; otherwise `scan_dataset` with
`include_ai_summary=true` returns a `PERMISSION_DENIED` error.

## Labeling & reproducibility

AI sections are clearly labeled as AI-generated, and the report records the provider + model used.

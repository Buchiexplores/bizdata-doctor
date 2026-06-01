# MCP Security

The MCP server is designed to expose business data to AI assistants **safely**.

## Defaults (safe by default)

- **Read-only.** No tool writes files unless started with `--enable-write-tools`.
- **Filesystem allowlist.** Only files under `--allowed-dir` can be read. Requests for anything
  else (e.g. `/etc/passwd`) return a structured `PATH_NOT_ALLOWED` error.
- **Path-traversal & symlink escapes blocked.** Paths are resolved to a real path before the
  allowlist check.
- **No shell/SQL execution** is ever exposed as a tool.
- **AI off.** AI summaries require `--enable-ai`; raw rows are never sent to an LLM.

## HTTP transport auth

When binding the HTTP transport, a bearer token is enforced by middleware:

```bash
export BIZDATA_MCP_AUTH_TOKEN="$(openssl rand -hex 32)"
bizdata-doctor mcp serve --transport http --host 0.0.0.0 --port 8765 \
  --allowed-dir ./data --auth-token "$BIZDATA_MCP_AUTH_TOKEN"
```

- Binding to a **non-loopback** host without `--auth-token` is **refused**.
- Every request must send `Authorization: Bearer <token>` (constant-time compared).
- Terminate TLS at a reverse proxy in front of the server.

## Structured errors

Errors never leak secrets or stack traces:

```json
{
  "ok": false,
  "error_code": "PATH_NOT_ALLOWED",
  "message": "The requested path '/etc/passwd' is outside the configured allowed directories.",
  "suggestion": "Start the server with --allowed-dir."
}
```

## Audit log

Tool invocations are logged (tool name + argument summary) for traceability.

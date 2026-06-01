# Security Policy

## Supported Versions

The latest minor release receives security fixes. Pre-1.0, only the latest release is supported.

## Reporting a Vulnerability

**Do not open a public issue for security vulnerabilities.**

Email **security@okyke.com** (or use GitHub's private "Report a vulnerability" advisory). Include:

- A description of the issue and its impact.
- Steps to reproduce (a minimal dataset/config is ideal).
- Affected version(s).

**Response SLA:** acknowledgement within 3 business days; triage and a remediation plan within 10
business days. We will coordinate a disclosure timeline with you and credit you unless you prefer
to remain anonymous.

## Security Model

BizDataDoctor is built to be safe with sensitive business data:

- **Local-first.** No dataset content leaves your machine unless you explicitly enable an AI
  provider. With AI disabled there are zero outbound data calls.
- **Redaction by default.** Only redacted aggregates (schema, counts, percentages) are ever sent
  to an LLM — never raw rows. Sensitive/PII columns are detected and excluded.
- **Read-only.** The tool never mutates source data.
- **MCP hardening.** The MCP server is read-only by default, restricts file access to allowlisted
  directories, blocks path traversal and symlink escapes, never exposes shell/SQL execution, and
  requires explicit flags for writes (`--enable-write-tools`) and AI (`--enable-ai`).
- **Safe parsing.** Untrusted inputs are parsed safely (no Excel macros/formulas, `yaml.safe_load`,
  row caps to bound resource use).
- **No secrets in code.** Credentials come from environment variables only and are never logged.

## Hardening Checklist for Operators

- Run `mcp serve` with the narrowest possible `--allowed-dir`.
- Keep `--read-only` (the default); only enable write tools when needed.
- Do not expose the HTTP transport beyond localhost without an auth token and TLS.
- Use least-privilege, read-only credentials for any database connector.

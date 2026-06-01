# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial implementation of the BizDataDoctor engine, CLI, Python SDK, and MCP server.
- **CLI** commands: `doctor` (alias `scan`), `profile`, `validate`, `infer`, `compare`,
  `sample-data`, `rules list`, `version`, `mcp serve`.
- **Check engine** across 9 dimensions: completeness, validity, uniqueness, consistency,
  timeliness, integrity, business-rule, anomaly, privacy/PII — with fault isolation.
- **Connectors:** CSV/TSV (+gzip), JSON/NDJSON, Parquet, Excel; stdin; auto-detection; row caps.
- **YAML rules** with a versioned schema, validation, inference, and 5 domain rule packs
  (generic, ecommerce, crm, finance, inventory).
- **Health scoring:** transparent, deterministic 0–100 score with itemized deductions and bands.
- **Reports:** terminal (Rich), Markdown, JSON (versioned `$schema`), HTML, SARIF, JUnit.
- **Exit-code contract** and quality gates (`--fail-on`, `--min-score`).
- **MCP server** (stdio + HTTP) exposing 8 tools, 6 resources, and 3 prompts, with path-allowlist
  security, read-only default, and AI/write opt-in flags.
- **AI summaries:** optional, provider-agnostic (LiteLLM), privacy-safe redaction, deterministic
  fallback; off by default.
- **Integration:** GitHub Action (`action.yml`), pre-commit hook, Dockerfile, CI workflow.
- **Governance:** Apache-2.0 license, SECURITY.md, CONTRIBUTING.md, CODE_OF_CONDUCT.md, NOTICE.
- Test suite (unit + integration + security + MCP) with ≥80% coverage enforced in CI.

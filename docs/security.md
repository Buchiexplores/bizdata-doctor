# Security

See the repository [`SECURITY.md`](https://github.com/okyke/bizdata-doctor/blob/main/SECURITY.md)
for the disclosure policy.

## Principles

- **Local-first / no exfiltration by default.** No dataset content leaves the machine unless you
  enable an AI provider.
- **Redaction by default.** Only redacted aggregates are sent to an LLM; PII/secret columns are
  detected and excluded.
- **Read-only.** Source data is never mutated; database connections use read-only SELECTs.
- **Safe parsing.** No Excel macros/formulas, `yaml.safe_load`, zip-bomb and row-count guards.
- **No secrets in code.** Credentials come from env/URIs and are never logged.

## Supply chain

Releases are published via PyPI trusted publishing (Sigstore signing + provenance), ship a
CycloneDX SBOM, and CI runs dependency (`pip-audit`) and secret scanning.

## Reporting a vulnerability

Email **security@okyke.com** or use GitHub's private advisory. Do not open a public issue.

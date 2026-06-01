# Suppressions

Accepted or known issues can be suppressed so they don't trip the quality gate. Suppressions require
a **reason** and support an optional **expiry** — expired suppressions are ignored, so issues become
visible again automatically.

## `.bizdataignore`

Place a `.bizdataignore` (YAML) in your project root. It is discovered by walking up from the
working directory.

```yaml
suppressions:
  - id: validity.invalid_email
    reason: "Legacy 2019 import; cleanup tracked in JIRA-1234"
    expires: 2026-12-31
  - id: completeness.null_rate
    column: middle_name      # optional column scope
    reason: "Optional field by design"
```

## Behavior

- A suppression matches a finding by `id` (and optional `column`).
- Matched findings are dropped **before scoring**, so the score and gate reflect only live issues.
- The report records how many findings were suppressed (`metadata.suppressed_count`).
- Expired entries are ignored (fail-open to visibility).

## Flags

```bash
bizdata-doctor doctor orders.csv --suppressions ./team.bizdataignore
bizdata-doctor doctor orders.csv --no-suppress     # ignore any .bizdataignore
```

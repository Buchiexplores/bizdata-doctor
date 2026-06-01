# Contributing to BizDataDoctor

Thanks for helping make business data more trustworthy! 🩺

## Development setup

```bash
git clone https://github.com/okyke/bizdata-doctor
cd bizdata-doctor
python -m venv .venv && source .venv/bin/activate
make dev        # editable install with dev + mcp extras
make test       # run the test suite
```

## Before you open a PR

```bash
make fmt        # ruff format
make lint       # ruff check
make type       # mypy
make cov        # tests with coverage (must stay >= 80%)
```

CI runs the same checks on Linux + macOS across Python 3.11/3.12 and must be green to merge.

## Adding a check

1. Add a function in the appropriate `src/bizdata_doctor/checks/<dimension>.py`, decorated with
   `@register`, returning a `list[Finding]`.
2. Use a **stable id** of the form `<dimension>.<check_name>`.
3. Give each finding a severity, message, business impact, and recommended fix.
4. Add unit tests in `tests/unit/`.

## Adding a connector

Implement the `Connector` contract in `src/bizdata_doctor/connectors/` (read-only — never mutate the
source) and register it in `registry.py`. Add tests covering happy path + failure modes.

## Adding a rule pack

Drop a `<domain>.yml` in `src/bizdata_doctor/rules/default_rules/` and list it in
`rules/parser.py::list_rule_packs`.

## Conventions

- Follow PEP 8; type-annotate all public functions.
- Prefer immutable data and small, focused modules (<800 lines).
- Conventional Commit messages (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).
- New features need tests. Security-sensitive changes need security tests.

## Code of Conduct

By participating you agree to abide by the [Contributor Covenant](CODE_OF_CONDUCT.md).

"""Typer CLI — thin adapter over the shared service layer (PRD §7.1, exit codes §7.7)."""

from __future__ import annotations

import sys
from pathlib import Path

import typer
from rich.console import Console

from ..connectors.base import SourceError
from ..core.baseline import BaselineError
from ..core.constants import (
    EXIT_GATE_FAILED,
    EXIT_INTERNAL,
    EXIT_OK,
    EXIT_SOURCE,
    EXIT_USAGE,
)
from ..core.models import Severity
from ..core.suppressions import SuppressionError
from ..reports import render
from ..reports.terminal import render_terminal
from ..rules.parser import RulesError, list_rule_packs, validate_rules_file
from ..service import (
    TOOL_VERSION,
    compare_sources,
    infer_rules_for_source,
    profile_source,
    scan_dataset,
)

app = typer.Typer(
    name="bizdata-doctor",
    help="Open-source business data health checker and MCP server.",
    no_args_is_help=True,
    add_completion=True,
)
console = Console()
err = Console(stderr=True)

_SEVERITY_ORDER = ["none", "low", "medium", "high", "critical"]


def _gate_failed(result, fail_on: str, min_score: int | None) -> bool:
    if min_score is not None and result.health_score.score < min_score:
        return True
    if fail_on == "none":
        return False
    threshold = Severity(fail_on).rank
    worst = result.worst_severity()
    return worst is not None and worst.rank >= threshold


def _emit(result, fmt: str, output: str | None) -> None:
    if fmt == "tty" and not output:
        render_terminal(result, console)
        return
    text = render(result, fmt, tool_version=TOOL_VERSION)
    if output:
        Path(output).write_text(text, encoding="utf-8")
        err.print(f"[green]Wrote {fmt} report to {output}[/]")
    else:
        print(text)


@app.command()
def doctor(
    source: str = typer.Argument(
        ..., help="Path/URI of a dataset (csv/json/parquet/xlsx/duckdb/SQL) or '-'."
    ),
    business_domain: str = typer.Option("generic", "--business-domain", "-d"),
    rules: str | None = typer.Option(None, "--rules", help="YAML rules file."),
    fmt: str = typer.Option("tty", "--format", "-f", help="tty|json|md|html|sarif|junit"),
    output: str | None = typer.Option(None, "--output", "-o"),
    fail_on: str = typer.Option("critical", "--fail-on", help="critical|high|medium|low|none"),
    min_score: int | None = typer.Option(None, "--min-score", min=0, max=100),
    sample: int | None = typer.Option(None, "--sample", help="Scan only the first N rows."),
    table: str | None = typer.Option(None, "--table", help="Table name (SQL/DuckDB sources)."),
    query: str | None = typer.Option(
        None, "--query", help="Read-only SELECT (SQL/DuckDB sources)."
    ),
    baseline: str | None = typer.Option(None, "--baseline", help="Prior JSON result for drift."),
    suppressions: str | None = typer.Option(None, "--suppressions", help=".bizdataignore path."),
    no_suppress: bool = typer.Option(False, "--no-suppress", help="Ignore any .bizdataignore."),
    ai: bool = typer.Option(False, "--ai", help="Enable AI summary (off by default)."),
    allow_row_samples: bool = typer.Option(False, "--allow-row-samples"),
) -> None:
    """Run a full health scan and set the exit code per the quality gate."""
    if fail_on not in _SEVERITY_ORDER:
        err.print(f"[red]Invalid --fail-on '{fail_on}'.[/]")
        raise typer.Exit(EXIT_USAGE)
    try:
        result = scan_dataset(
            source,
            business_domain=business_domain,
            rules_path=rules,
            sample=sample,
            table=table,
            query=query,
            include_ai_summary=ai,
            allow_row_samples=allow_row_samples,
            suppress=not no_suppress,
            suppressions_path=suppressions,
            baseline_path=baseline,
        )
    except SourceError as exc:
        err.print(f"[red]Source error:[/] {exc}")
        raise typer.Exit(EXIT_SOURCE) from exc
    except RulesError as exc:
        err.print(f"[red]Rules error:[/] {exc}")
        raise typer.Exit(EXIT_USAGE) from exc
    except (BaselineError, SuppressionError) as exc:
        err.print(f"[red]Configuration error:[/] {exc}")
        raise typer.Exit(EXIT_USAGE) from exc
    except Exception as exc:  # noqa: BLE001
        err.print(f"[red]Internal error:[/] {exc}")
        raise typer.Exit(EXIT_INTERNAL) from exc

    _emit(result, fmt, output)
    raise typer.Exit(EXIT_GATE_FAILED if _gate_failed(result, fail_on, min_score) else EXIT_OK)


# `scan` alias for `doctor` (PRD naming decision).
app.command(name="scan")(doctor)


@app.command()
def profile(
    source: str = typer.Argument(...),
    sample: int | None = typer.Option(None, "--sample"),
) -> None:
    """Print a dataset/column profile (no pass/fail)."""
    try:
        prof = profile_source(source, sample=sample)
    except SourceError as exc:
        err.print(f"[red]Source error:[/] {exc}")
        raise typer.Exit(EXIT_SOURCE) from exc
    print(prof.model_dump_json(indent=2))


@app.command()
def validate(
    source: str = typer.Argument(..., help="Dataset to validate."),
    rules: str = typer.Option(..., "--rules", help="YAML rules file (required)."),
    fmt: str = typer.Option("tty", "--format", "-f"),
    fail_on: str = typer.Option("high", "--fail-on"),
) -> None:
    """Validate a dataset against a YAML rules file."""
    ok, errors, _warnings = validate_rules_file(rules)
    if not ok:
        for e in errors:
            err.print(f"[red]{e}[/]")
        raise typer.Exit(EXIT_USAGE)
    try:
        result = scan_dataset(source, rules_path=rules)
    except SourceError as exc:
        err.print(f"[red]Source error:[/] {exc}")
        raise typer.Exit(EXIT_SOURCE) from exc
    _emit(result, fmt, None)
    raise typer.Exit(EXIT_GATE_FAILED if _gate_failed(result, fail_on, None) else EXIT_OK)


@app.command()
def infer(
    source: str = typer.Argument(...),
    business_domain: str = typer.Option("generic", "--business-domain", "-d"),
    output: str | None = typer.Option(None, "--output", "-o"),
) -> None:
    """Infer a starter YAML rules file / data contract from a dataset."""
    try:
        yaml_text = infer_rules_for_source(source, business_domain=business_domain)
    except SourceError as exc:
        err.print(f"[red]Source error:[/] {exc}")
        raise typer.Exit(EXIT_SOURCE) from exc
    if output:
        Path(output).write_text(yaml_text, encoding="utf-8")
        err.print(f"[green]Wrote inferred rules to {output}[/]")
    else:
        print(yaml_text)


@app.command()
def compare(
    left_source: str = typer.Argument(...),
    right_source: str = typer.Argument(...),
    left_key: str = typer.Option(..., "--left-key"),
    right_key: str = typer.Option(..., "--right-key"),
    left_amount: str | None = typer.Option(None, "--left-amount"),
    right_amount: str | None = typer.Option(None, "--right-amount"),
    amount_tolerance: float = typer.Option(0.01, "--amount-tolerance"),
) -> None:
    """Compare two datasets and report reconciliation issues."""
    try:
        result = compare_sources(
            left_source,
            right_source,
            left_key=left_key,
            right_key=right_key,
            left_amount=left_amount,
            right_amount=right_amount,
            amount_tolerance=amount_tolerance,
        )
    except SourceError as exc:
        err.print(f"[red]Source error:[/] {exc}")
        raise typer.Exit(EXIT_SOURCE) from exc
    except KeyError as exc:
        err.print(f"[red]Usage error:[/] {exc}")
        raise typer.Exit(EXIT_USAGE) from exc
    print(result.model_dump_json(indent=2))
    raise typer.Exit(EXIT_GATE_FAILED if result.findings else EXIT_OK)


@app.command(name="rules")
def rules_cmd(
    action: str = typer.Argument(..., help="list | explain"),
    name: str | None = typer.Argument(None),
) -> None:
    """Discover and document rule packs / checks."""
    if action == "list":
        for pack in list_rule_packs():
            console.print(f"[bold]{pack['name']}[/]: {pack['description']}")
        return
    err.print("[red]Usage: rules list[/]")
    raise typer.Exit(EXIT_USAGE)


@app.command(name="sample-data")
def sample_data(
    type: str = typer.Option("ecommerce", "--type"),
    output: str = typer.Option("./examples/ecommerce", "--output", "-o"),
) -> None:
    """Generate sample datasets (with intentional issues) for demos/tests."""
    from .sample_data import generate

    try:
        paths = generate(type, Path(output))
    except ValueError as exc:
        err.print(f"[red]{exc}[/]")
        raise typer.Exit(EXIT_USAGE) from exc
    for p in paths:
        console.print(f"[green]Wrote[/] {p}")


@app.command()
def version() -> None:
    """Print the version."""
    print(TOOL_VERSION)


@app.command(name="mcp")
def mcp_cmd(
    action: str = typer.Argument(..., help="serve"),
    transport: str = typer.Option("stdio", "--transport"),
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8765, "--port"),
    allowed_dir: list[str] = typer.Option([], "--allowed-dir"),
    read_only: bool = typer.Option(True, "--read-only/--no-read-only"),
    enable_write_tools: bool = typer.Option(False, "--enable-write-tools"),
    enable_ai: bool = typer.Option(False, "--enable-ai"),
    allow_row_samples: bool = typer.Option(False, "--allow-row-samples"),
    auth_token: str | None = typer.Option(
        None,
        "--auth-token",
        help="Bearer token required for non-loopback HTTP.",
        envvar="BIZDATA_MCP_AUTH_TOKEN",
    ),
) -> None:
    """Start the MCP server (PRD §9)."""
    if action != "serve":
        err.print("[red]Usage: bizdata-doctor mcp serve[/]")
        raise typer.Exit(EXIT_USAGE)
    try:
        from ..mcp_server.server import serve
    except ImportError as exc:
        err.print(
            "[red]MCP support not installed. Install with: pip install 'bizdata-doctor[mcp]'[/]"
        )
        raise typer.Exit(EXIT_USAGE) from exc
    dirs = allowed_dir or [str(Path.cwd())]
    try:
        serve(
            transport=transport,
            host=host,
            port=port,
            allowed_dirs=dirs,
            read_only=read_only,
            enable_write_tools=enable_write_tools,
            enable_ai=enable_ai,
            allow_row_samples=allow_row_samples,
            auth_token=auth_token,
        )
    except ValueError as exc:  # e.g. non-loopback bind without a token
        err.print(f"[red]Refused:[/] {exc}")
        raise typer.Exit(EXIT_USAGE) from exc


def main() -> None:
    app()


if __name__ == "__main__":
    sys.exit(app() or 0)

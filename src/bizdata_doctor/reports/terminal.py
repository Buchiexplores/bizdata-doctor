"""Rich terminal report (PRD §25, F-CLI-3)."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ..core.models import ScanResult, Severity, Status

_SEVERITY_STYLE = {
    Severity.CRITICAL: "bold white on red",
    Severity.HIGH: "bold red",
    Severity.MEDIUM: "yellow",
    Severity.LOW: "cyan",
    Severity.INFO: "dim",
}


def _score_style(score: int) -> str:
    if score >= 80:
        return "bold green"
    if score >= 70:
        return "yellow"
    if score >= 50:
        return "bold yellow"
    return "bold red"


def render_terminal(result: ScanResult, console: Console | None = None) -> None:
    console = console or Console()
    hs = result.health_score
    ds = result.dataset
    console.print(
        Panel(
            f"[{_score_style(hs.score)}]{hs.score}/100 — {hs.status}[/]\n"
            f"[dim]{ds.name} · {ds.source_type} · {ds.row_count:,} rows × {ds.column_count} cols[/]",
            title="BizDataDoctor",
            expand=False,
        )
    )
    actionable = [f for f in result.findings if f.status in (Status.FAIL, Status.WARN)]
    if not actionable:
        console.print("[bold green]✓ No data-quality issues detected.[/]")
        return

    table = Table(show_header=True, header_style="bold")
    table.add_column("Severity")
    table.add_column("Check")
    table.add_column("Column")
    table.add_column("Affected", justify="right")
    table.add_column("Message")
    for f in sorted(actionable, key=lambda x: x.severity.rank, reverse=True):
        affected = f"{f.affected_pct:.1%}" if f.affected_pct else str(f.affected_count)
        table.add_row(
            f"[{_SEVERITY_STYLE[f.severity]}]{f.severity.value}[/]",
            f.id,
            f.column or "—",
            affected,
            f.message,
        )
    console.print(table)
    if result.ai_summary:
        console.print(Panel(result.ai_summary, title="AI Summary (AI-generated)", expand=False))

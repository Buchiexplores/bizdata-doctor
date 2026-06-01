"""Report renderers + a format dispatcher (PRD §7.7)."""

from __future__ import annotations

from ..core.models import ScanResult
from .html import render_html
from .json_report import render_json
from .junit import render_junit
from .markdown import render_markdown
from .sarif import render_sarif

VALID_FORMATS = ("tty", "json", "md", "markdown", "html", "sarif", "junit")


def render(result: ScanResult, fmt: str, *, tool_version: str = "0.1.0") -> str:
    """Render a non-terminal format to a string. ``tty`` is handled by the CLI."""
    fmt = fmt.lower()
    if fmt == "json":
        return render_json(result)
    if fmt in ("md", "markdown"):
        return render_markdown(result)
    if fmt == "html":
        return render_html(result)
    if fmt == "sarif":
        return render_sarif(result, tool_version=tool_version)
    if fmt == "junit":
        return render_junit(result)
    raise ValueError(f"Unsupported format for string rendering: {fmt}")

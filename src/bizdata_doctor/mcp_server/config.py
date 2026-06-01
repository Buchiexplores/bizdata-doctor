"""Immutable MCP server runtime configuration (PRD §13.1, §27)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MCPConfig:
    allowed_dirs: list[str] = field(default_factory=list)
    read_only: bool = True
    enable_write_tools: bool = False
    enable_ai: bool = False
    allow_row_samples: bool = False
    report_dir: str | None = None
    auth_token: str | None = None  # required for non-loopback HTTP (PRD S-13)

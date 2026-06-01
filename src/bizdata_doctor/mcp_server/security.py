"""MCP security helpers: safe-error envelope + policy enforcement (PRD §15.8, S-11, S-12)."""

from __future__ import annotations

from typing import Any

from ..security.paths import PathNotAllowedError, validate_source_path
from .config import MCPConfig


def safe_error(error_code: str, message: str, suggestion: str) -> dict[str, Any]:
    """Structured, leak-free error response (PRD §15.8)."""
    return {"ok": False, "error_code": error_code, "message": message, "suggestion": suggestion}


def check_path(source: str, config: MCPConfig) -> str:
    """Validate a source path against the allowlist; raises PathNotAllowedError."""
    return str(validate_source_path(source, config.allowed_dirs))


def require_writes(config: MCPConfig) -> None:
    if config.read_only or not config.enable_write_tools:
        raise PermissionError(
            "Write tools are disabled. Start the server with --enable-write-tools."
        )


def require_ai(config: MCPConfig) -> None:
    if not config.enable_ai:
        raise PermissionError("AI summaries are disabled. Start the server with --enable-ai.")


__all__ = ["safe_error", "check_path", "require_writes", "require_ai", "PathNotAllowedError"]

"""Path-allowlist enforcement for the MCP server (PRD §15.1, §15.2, S-7, S-10).

Pure functions so they are trivially unit-testable and reused by CLI + MCP.
"""

from __future__ import annotations

from pathlib import Path


class PathNotAllowedError(Exception):
    error_code = "PATH_NOT_ALLOWED"


def resolve_allowed_dirs(dirs: list[str]) -> list[Path]:
    return [Path(d).expanduser().resolve() for d in dirs]


def is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def validate_source_path(source: str, allowed_dirs: list[str]) -> Path:
    """Resolve ``source`` and ensure it lives inside an allowlisted directory.

    Blocks path traversal and symlink escapes by resolving to a real path first.
    """
    if not allowed_dirs:
        raise PathNotAllowedError("No allowed directories configured.")
    resolved = Path(source).expanduser().resolve()
    roots = resolve_allowed_dirs(allowed_dirs)
    if any(is_within(resolved, root) for root in roots):
        if resolved.exists() or resolved.parent.exists():
            return resolved
        raise PathNotAllowedError(f"Path does not exist: {source}")
    raise PathNotAllowedError(
        f"The requested path '{source}' is outside the configured allowed directories."
    )

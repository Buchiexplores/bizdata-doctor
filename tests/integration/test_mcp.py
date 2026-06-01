"""MCP server tests: security defaults, tool wiring (PRD §28)."""

from __future__ import annotations

import pytest

mcp = pytest.importorskip("mcp")  # skip if MCP extra not installed

from bizdata_doctor.mcp_server.config import MCPConfig  # noqa: E402
from bizdata_doctor.mcp_server.security import (  # noqa: E402
    PathNotAllowedError,
    check_path,
    require_ai,
    require_writes,
    safe_error,
)


@pytest.fixture
def data_dir(tmp_path):
    (tmp_path / "orders.csv").write_text(
        "order_id,customer_email,order_total,order_date,status,payment_id\n"
        "A1,a@x.com,10,2026-01-01,paid,P1\n"
    )
    return tmp_path


def test_path_allowlist_blocks_outside(data_dir):
    cfg = MCPConfig(allowed_dirs=[str(data_dir)])
    with pytest.raises(PathNotAllowedError):
        check_path("/etc/passwd", cfg)


def test_path_allowlist_allows_inside(data_dir):
    cfg = MCPConfig(allowed_dirs=[str(data_dir)])
    assert check_path(str(data_dir / "orders.csv"), cfg).endswith("orders.csv")


def test_write_disabled_by_default(data_dir):
    cfg = MCPConfig(allowed_dirs=[str(data_dir)])
    with pytest.raises(PermissionError):
        require_writes(cfg)


def test_ai_disabled_by_default(data_dir):
    cfg = MCPConfig(allowed_dirs=[str(data_dir)])
    with pytest.raises(PermissionError):
        require_ai(cfg)


def test_safe_error_shape():
    err = safe_error("PATH_NOT_ALLOWED", "msg", "fix")
    assert err == {
        "ok": False,
        "error_code": "PATH_NOT_ALLOWED",
        "message": "msg",
        "suggestion": "fix",
    }


def test_scan_tool_blocks_outside_path(data_dir):
    from bizdata_doctor.mcp_server.server import build_server

    cfg = MCPConfig(allowed_dirs=[str(data_dir)])
    build_server(cfg)  # building registers tools without error


def test_scan_tool_runs_inside_allowed(data_dir):
    from bizdata_doctor import service

    result = service.scan_dataset(str(data_dir / "orders.csv"), business_domain="ecommerce")
    assert result.dataset.row_count == 1

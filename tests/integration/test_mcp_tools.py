"""Execute the MCP tools end-to-end through the FastMCP registry (PRD §28.2)."""

from __future__ import annotations

import asyncio
import json

import pytest

pytest.importorskip("mcp")

from bizdata_doctor.mcp_server.config import MCPConfig  # noqa: E402
from bizdata_doctor.mcp_server.server import build_server  # noqa: E402


@pytest.fixture
def data_dir(tmp_path):
    (tmp_path / "orders.csv").write_text(
        "order_id,customer_id,customer_email,order_total,order_date,status,payment_id\n"
        "A1,C1,a@x.com,10,2026-01-01,paid,P1\n"
        "A1,C2,bad,-5,2099-01-01,paid,\n"
    )
    return tmp_path


def _call(mcp, name, **kwargs):
    """Invoke a registered MCP tool by name and return its parsed result."""
    result = asyncio.run(mcp.call_tool(name, kwargs))
    # FastMCP returns (content, structured) or content list depending on version.
    if isinstance(result, tuple):
        structured = result[1]
        if structured:
            return structured
        content = result[0]
    else:
        content = result
    text = content[0].text if content else "{}"
    return json.loads(text)


def test_scan_tool_inside_allowed(data_dir):
    mcp = build_server(MCPConfig(allowed_dirs=[str(data_dir)]))
    out = _call(
        mcp, "scan_dataset", source=str(data_dir / "orders.csv"), business_domain="ecommerce"
    )
    payload = out.get("result", out)
    assert (
        payload.get("health_score", payload).get("score") is not None
        or payload.get("ok") is not False
    )


def test_scan_tool_rejects_outside_path(data_dir):
    mcp = build_server(MCPConfig(allowed_dirs=[str(data_dir)]))
    out = _call(mcp, "scan_dataset", source="/etc/passwd")
    payload = out.get("result", out)
    assert payload.get("ok") is False
    assert payload.get("error_code") == "PATH_NOT_ALLOWED"


def test_scan_tool_rejects_ai_when_disabled(data_dir):
    mcp = build_server(MCPConfig(allowed_dirs=[str(data_dir)]))
    out = _call(mcp, "scan_dataset", source=str(data_dir / "orders.csv"), include_ai_summary=True)
    payload = out.get("result", out)
    assert payload.get("ok") is False
    assert payload.get("error_code") == "PERMISSION_DENIED"


def test_list_rule_packs_tool(data_dir):
    mcp = build_server(MCPConfig(allowed_dirs=[str(data_dir)]))
    out = _call(mcp, "list_rule_packs_tool")
    payload = out.get("result", out)
    names = {p["name"] for p in payload["rule_packs"]}
    assert {"ecommerce", "crm", "finance", "inventory"} <= names


def test_generate_report_write_blocked_by_default(data_dir):
    mcp = build_server(MCPConfig(allowed_dirs=[str(data_dir)]))
    out = _call(mcp, "generate_report", source=str(data_dir / "orders.csv"), write_to_file=True)
    payload = out.get("result", out)
    assert payload.get("ok") is False
    assert payload.get("error_code") == "PERMISSION_DENIED"

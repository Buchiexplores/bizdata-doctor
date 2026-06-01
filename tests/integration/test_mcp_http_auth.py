"""Tests for MCP HTTP bearer-token auth and non-loopback guard (PRD S-13)."""

from __future__ import annotations

import pytest

pytest.importorskip("mcp")

from bizdata_doctor.mcp_server.http_auth import BearerTokenMiddleware  # noqa: E402
from bizdata_doctor.mcp_server.server import _is_loopback, serve  # noqa: E402


class _Recorder:
    def __init__(self):
        self.calls = 0

    async def __call__(self, scope, receive, send):
        self.calls += 1
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})


async def _run(mw, headers):
    sent = []

    async def send(msg):
        sent.append(msg)

    async def receive():
        return {"type": "http.request", "body": b""}

    await mw({"type": "http", "headers": headers}, receive, send)
    return sent


@pytest.mark.integration
def test_rejects_missing_token():
    import asyncio

    inner = _Recorder()
    mw = BearerTokenMiddleware(inner, "secret")
    sent = asyncio.run(_run(mw, []))
    assert sent[0]["status"] == 401
    assert inner.calls == 0


@pytest.mark.integration
def test_accepts_valid_token():
    import asyncio

    inner = _Recorder()
    mw = BearerTokenMiddleware(inner, "secret")
    sent = asyncio.run(_run(mw, [(b"authorization", b"Bearer secret")]))
    assert sent[0]["status"] == 200
    assert inner.calls == 1


@pytest.mark.integration
def test_rejects_wrong_token():
    import asyncio

    inner = _Recorder()
    mw = BearerTokenMiddleware(inner, "secret")
    sent = asyncio.run(_run(mw, [(b"authorization", b"Bearer nope")]))
    assert sent[0]["status"] == 401


@pytest.mark.unit
def test_loopback_detection():
    assert _is_loopback("127.0.0.1")
    assert _is_loopback("localhost")
    assert not _is_loopback("0.0.0.0")


@pytest.mark.integration
def test_serve_refuses_public_bind_without_token():
    with pytest.raises(ValueError, match="non-loopback"):
        serve(transport="http", host="0.0.0.0", allowed_dirs=["."], auth_token=None)

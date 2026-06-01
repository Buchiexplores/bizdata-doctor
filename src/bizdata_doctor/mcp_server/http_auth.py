"""Bearer-token auth for the MCP HTTP transport (PRD F-MCP-5, S-13).

Wraps the FastMCP streamable-HTTP ASGI app with a minimal middleware that requires a
constant-time-compared bearer token for every non-health request. Localhost binding plus this
token keeps the HTTP surface safe; TLS termination is expected at a reverse proxy (documented).
"""

from __future__ import annotations

import hmac
import logging

logger = logging.getLogger("bizdata_doctor.mcp.http")


class BearerTokenMiddleware:
    """ASGI middleware enforcing a single shared bearer token."""

    def __init__(self, app, token: str) -> None:
        self.app = app
        self._token = token

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers") or [])
        auth = headers.get(b"authorization", b"").decode("latin-1")
        presented = auth[7:] if auth.lower().startswith("bearer ") else ""

        if not presented or not hmac.compare_digest(presented, self._token):
            await self._reject(send)
            return
        await self.app(scope, receive, send)

    async def _reject(self, send) -> None:
        logger.warning("mcp_http_auth_rejected")
        await send(
            {
                "type": "http.response.start",
                "status": 401,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"www-authenticate", b"Bearer"),
                ],
            }
        )
        await send(
            {
                "type": "http.response.body",
                "body": b'{"ok":false,"error_code":"UNAUTHORIZED",'
                b'"message":"Missing or invalid bearer token.",'
                b'"suggestion":"Send Authorization: Bearer <token>."}',
            }
        )

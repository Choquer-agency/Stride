"""Bearer-token gate and URL normalization for the remote MCP connector."""

import hmac
import os

from starlette.responses import JSONResponse

from app.agent_mcp_oauth import PUBLIC_ORIGIN, provider


class AgentTokenMiddleware:
    def __init__(self, app, oauth_provider=provider):
        self.app = app
        self.provider = oauth_provider

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope["path"]
        # OAuth aliases sit outside the protected transport, including under /mcp.
        oauth_path = path.rstrip("/") in {
            "/register", "/authorize", "/token", "/oauth/consent",
            "/mcp/register", "/mcp/authorize", "/mcp/token",
        }
        if oauth_path or not (path == "/mcp" or path.startswith("/mcp/")):
            await self.app(scope, receive, send)
            return

        if path not in ("/mcp", "/mcp/"):
            await JSONResponse({"error": "invalid_request", "error_description":
                                "MCP transport is /mcp; discover OAuth at /.well-known/oauth-authorization-server"},
                               status_code=400)(scope, receive, send)
            return

        token = os.environ.get("STRIDE_AGENT_TOKEN", "")
        authorization = next((value.decode("latin-1") for key, value in scope["headers"]
                              if key.lower() == b"authorization"), "")
        scheme, _, supplied = authorization.partition(" ")
        supplied = supplied if scheme.lower() == "bearer" else ""
        valid = bool(token and supplied and hmac.compare_digest(supplied.encode(), token.encode()))
        if token and supplied.startswith("stride_at_") and not valid:
            valid = await self.provider.load_access_token(supplied) is not None
        if valid:
            if path == "/mcp":
                scope = dict(scope, path="/mcp/", raw_path=b"/mcp/")
            await self.app(scope, receive, send)
            return

        status = 503 if not token else 401
        body = b'{"detail":"Agent MCP is disabled"}' if not token else b'{"detail":"Invalid bearer token; use OAuth discovery or the configured agent token"}'
        headers = [(b"content-type", b"application/json"), (b"cache-control", b"no-store")]
        if status == 401:
            challenge = f'Bearer resource_metadata="{PUBLIC_ORIGIN}/.well-known/oauth-protected-resource/mcp"'
            headers.append((b"www-authenticate", challenge.encode()))
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})

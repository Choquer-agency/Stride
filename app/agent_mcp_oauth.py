"""Durable OAuth authorization for the shared, operator-only agent connector."""

import hashlib
import hmac
import html
import os
import secrets
import time
from urllib.parse import urlencode

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from mcp.server.auth.provider import (
    AccessToken, AuthorizationCode, AuthorizationParams, AuthorizeError,
    RefreshToken, TokenError, construct_redirect_uri,
)
from mcp.server.auth.routes import build_metadata, create_auth_routes
from mcp.server.auth.settings import ClientRegistrationOptions, RevocationOptions
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from pydantic import AnyHttpUrl
from sqlalchemy import Column, JSON, String, delete, insert, select
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse
from starlette.routing import Route

from app.database import Base, engine

# Never infer OAuth URLs from Host or forwarded headers supplied by a client.
PUBLIC_ORIGIN = "https://stridecoach.app"
RESOURCE = PUBLIC_ORIGIN + "/mcp"
SCOPE = "stride:agent"


class AgentOAuthRecord(Base):
    __tablename__ = "agent_oauth_records"

    kind = Column(String(16), primary_key=True)
    key = Column(String(128), primary_key=True)
    data = Column(JSON, nullable=False)


def token_version():
    return hashlib.sha256(os.environ.get("STRIDE_AGENT_TOKEN", "").encode()).hexdigest()


def signer():
    return URLSafeTimedSerializer(os.environ.get("STRIDE_AGENT_TOKEN", ""), salt="stride-mcp-consent")


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class AgentOAuthProvider:
    def __init__(self, db_engine=engine):
        self.engine = db_engine
        self.table = AgentOAuthRecord.__table__

    async def save(self, kind, key, data):
        async with self.engine.begin() as conn:
            await conn.execute(insert(self.table).values(kind=kind, key=key, data=data))

    async def load(self, kind, key):
        async with self.engine.begin() as conn:
            row = (await conn.execute(select(self.table.c.data).where(
                self.table.c.kind == kind, self.table.c.key == key,
            ))).first()
        return row[0] if row else None

    async def get_client(self, client_id):
        data = await self.load("client", client_id)
        return OAuthClientInformationFull.model_validate(data) if data else None

    async def register_client(self, client_info):
        await self.save("client", client_info.client_id, client_info.model_dump(mode="json"))

    async def authorize(self, client, params):
        if params.resource and params.resource.rstrip("/") != RESOURCE:
            raise AuthorizeError("invalid_target", "Use the Stride MCP resource URL")
        ticket = signer().dumps({"client_id": client.client_id, "params": params.model_dump(mode="json")})
        return PUBLIC_ORIGIN + "/oauth/consent?" + urlencode({"ticket": ticket})

    async def load_authorization_code(self, client, authorization_code):
        data = await self.load("code", digest(authorization_code))
        if not data or data["credential_version"] != token_version():
            return None
        return AuthorizationCode.model_validate({**data, "code": authorization_code})

    async def consume_and_issue(self, kind, key, client, scopes):
        access, refresh = "stride_at_" + secrets.token_urlsafe(32), "stride_rt_" + secrets.token_urlsafe(32)
        now = int(time.time())
        async with self.engine.begin() as conn:
            # DELETE RETURNING makes code use and refresh rotation atomic across workers.
            consumed = (await conn.execute(delete(self.table).where(
                self.table.c.kind == kind, self.table.c.key == key,
            ).returning(self.table.c.key))).first()
            if not consumed:
                raise TokenError("invalid_grant", "Grant has already been used")
            for record_kind, value, expires in (("access", access, now + 3600),
                                                 ("refresh", refresh, now + 30 * 86400)):
                data = {"client_id": client.client_id, "scopes": scopes,
                        "expires_at": expires, "resource": RESOURCE,
                        "credential_version": token_version()}
                await conn.execute(insert(self.table).values(kind=record_kind, key=digest(value), data=data))
        return OAuthToken(access_token=access, refresh_token=refresh, expires_in=3600,
                          token_type="Bearer", scope=" ".join(scopes))

    async def exchange_authorization_code(self, client, authorization_code):
        return await self.consume_and_issue("code", digest(authorization_code.code), client, authorization_code.scopes)

    async def load_token(self, kind, token, model):
        data = await self.load(kind, digest(token))
        if not data or data["expires_at"] <= time.time() or data["credential_version"] != token_version():
            return None
        return model.model_validate({**data, "token": token})

    async def load_access_token(self, token):
        return await self.load_token("access", token, AccessToken)

    async def load_refresh_token(self, client, refresh_token):
        return await self.load_token("refresh", refresh_token, RefreshToken)

    async def exchange_refresh_token(self, client, refresh_token, scopes):
        return await self.consume_and_issue("refresh", digest(refresh_token.token), client, scopes)

    async def consent(self, request: Request):
        headers = {"Cache-Control": "no-store", "Content-Security-Policy": "default-src 'none'; form-action 'self'; frame-ancestors 'none'",
                   "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY"}
        secret = os.environ.get("STRIDE_AGENT_TOKEN", "")
        if not secret:
            return JSONResponse({"error": "temporarily_unavailable"}, status_code=503, headers=headers)
        form = await request.form() if request.method == "POST" else request.query_params
        ticket = form.get("ticket", "")
        try:
            pending = signer().loads(ticket, max_age=600)
        except (BadSignature, SignatureExpired):
            return JSONResponse({"error": "invalid_request", "error_description": "Restart sign-in; consent expired or invalid"},
                                status_code=400, headers=headers)
        client = await self.get_client(pending["client_id"])
        if not client:
            return JSONResponse({"error": "invalid_client"}, status_code=400, headers=headers)
        params = AuthorizationParams.model_validate(pending["params"])
        if request.method == "GET":
            name = html.escape(client.client_name or client.client_id)
            return HTMLResponse(f'<h1>Authorize Stride Coach</h1><p>{name} requests read and write access to all athletes.</p>'
                                '<p>Only the Stride operator may approve. Enter the agent token to approve access.</p>'
                                f'<form method="post"><input type="hidden" name="ticket" value="{html.escape(ticket, quote=True)}">'
                                '<input type="password" name="agent_token" required autocomplete="off">'
                                '<button type="submit">Approve access</button></form>', headers=headers)
        if not hmac.compare_digest(str(form.get("agent_token", "")).encode(), secret.encode()):
            return JSONResponse({"error": "access_denied"}, status_code=403, headers=headers)
        code = secrets.token_urlsafe(32)
        data = AuthorizationCode(code=code, client_id=client.client_id, scopes=params.scopes or [SCOPE],
                                 expires_at=time.time() + 300, code_challenge=params.code_challenge,
                                 redirect_uri=params.redirect_uri,
                                 redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
                                 resource=RESOURCE).model_dump(mode="json")
        data.pop("code")
        data["credential_version"] = token_version()
        await self.save("code", digest(code), data)
        return RedirectResponse(construct_redirect_uri(str(params.redirect_uri), code=code, state=params.state),
                                status_code=302, headers=headers)


def oauth_routes(provider):
    options = ClientRegistrationOptions(enabled=True, valid_scopes=[SCOPE], default_scopes=[SCOPE])
    routes = create_auth_routes(provider, AnyHttpUrl(PUBLIC_ORIGIN), client_registration_options=options)
    metadata = build_metadata(AnyHttpUrl(PUBLIC_ORIGIN), None, options, RevocationOptions())
    metadata.token_endpoint_auth_methods_supported = ["none", "client_secret_post", "client_secret_basic"]

    async def metadata_handler(request):
        # OpenID discovery aliases expose OAuth metadata; no OIDC ID tokens are issued.
        return JSONResponse(metadata.model_dump(mode="json", exclude_none=True))

    routes[0] = Route(routes[0].path, metadata_handler, methods=["GET", "OPTIONS"])

    async def resource_metadata(request):
        return JSONResponse({"resource": RESOURCE, "authorization_servers": [PUBLIC_ORIGIN],
                             "scopes_supported": [SCOPE], "bearer_methods_supported": ["header"]})

    for prefix, handler in (("oauth-protected-resource", resource_metadata),
                            ("oauth-authorization-server", metadata_handler),
                            ("openid-configuration", metadata_handler)):
        for suffix in ("", "/", "/mcp", "/mcp/"):
            path = f"/.well-known/{prefix}{suffix}"
            if path != routes[0].path:
                routes.append(Route(path, handler, methods=["GET", "OPTIONS"]))
    # Route aliases, never redirect POST bodies or Authorization headers.
    for route in list(routes):
        if route.path in ("/register", "/authorize", "/token"):
            for path in (route.path + "/", "/mcp" + route.path, "/mcp" + route.path + "/"):
                routes.append(Route(path, route.endpoint, methods=list(route.methods)))
    routes.append(Route("/oauth/consent", provider.consent, methods=["GET", "POST"]))

    async def unknown_oauth_path(request):
        return JSONResponse({"error": "invalid_request", "error_description":
                             "Use the endpoints in /.well-known/oauth-authorization-server"}, status_code=400)

    routes.append(Route("/oauth/{path:path}", unknown_oauth_path, methods=["GET", "POST", "OPTIONS"]))
    return routes


provider = AgentOAuthProvider()

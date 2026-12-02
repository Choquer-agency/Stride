"""OAuth HTTP integration tests with durable SQL storage and no external services."""

import base64
import hashlib
import os
import tempfile
import time
import unittest
from contextlib import asynccontextmanager
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from fastapi import FastAPI
from fastapi.testclient import TestClient
from mcp.server.transport_security import TransportSecuritySettings
from sqlalchemy import create_engine

from app.agent_mcp import server
from app.agent_mcp_auth import AgentTokenMiddleware
from app.agent_mcp_oauth import AgentOAuthProvider, AgentOAuthRecord, PUBLIC_ORIGIN, RESOURCE, oauth_routes


class SQLiteEngine:
    """Run the provider's SQL against a real file without an async SQLite dependency."""

    def __init__(self, path):
        self.engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})
        AgentOAuthRecord.__table__.create(self.engine, checkfirst=True)

    @asynccontextmanager
    async def begin(self):
        with self.engine.begin() as conn:
            async def execute(statement):
                return conn.execute(statement)
            yield SimpleNamespace(execute=execute)


def make_app(provider):
    @asynccontextmanager
    async def lifespan(app):
        async with server.session_manager.run():
            yield

    app = FastAPI(lifespan=lifespan)
    app.add_middleware(AgentTokenMiddleware, oauth_provider=provider)
    app.router.routes.extend(oauth_routes(provider))
    app.mount("/mcp", server.streamable_http_app(
        streamable_http_path="/", stateless_http=True, json_response=True,
        transport_security=TransportSecuritySettings(allowed_hosts=["testserver"]),
    ))
    return app


class OAuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = self.tmp.name + "/oauth.db"
        self.db = SQLiteEngine(self.path)
        self.addCleanup(self.db.engine.dispose)
        self.provider = AgentOAuthProvider(self.db)
        self.env = patch.dict(os.environ, {"STRIDE_AGENT_TOKEN": "test-operator-token"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.client = TestClient(make_app(self.provider), follow_redirects=False)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def register(self, path="/register", auth_method="none"):
        response = self.client.post(path, json={
            "client_name": "Test coach", "redirect_uris": ["https://client.example/callback"],
            "token_endpoint_auth_method": auth_method,
            "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
        })
        self.assertEqual(response.status_code, 201, response.text)
        self.assertTrue(response.json()["client_id"])
        return response.json()

    def authorize(self, client, **extra):
        challenge = base64.urlsafe_b64encode(hashlib.sha256(b"v" * 64).digest()).decode().rstrip("=")
        response = self.client.get("/authorize", params={
            "client_id": client["client_id"], "redirect_uri": client["redirect_uris"][0],
            "response_type": "code", "code_challenge": challenge,
            "code_challenge_method": "S256", "state": "opaque-state", "resource": RESOURCE + "/", **extra,
        })
        return response

    def approve(self, client):
        response = self.authorize(client)
        self.assertEqual(response.status_code, 302)
        consent = response.headers["location"].replace(PUBLIC_ORIGIN, "")
        self.assertIn("all athletes", self.client.get(consent).text)
        ticket = parse_qs(urlparse(consent).query)["ticket"][0]
        denied = self.client.post("/oauth/consent", data={"ticket": ticket, "agent_token": "wrong"})
        self.assertEqual(denied.status_code, 403)
        approved = self.client.post("/oauth/consent", data={"ticket": ticket, "agent_token": "test-operator-token"})
        self.assertEqual(approved.status_code, 302)
        query = parse_qs(urlparse(approved.headers["location"]).query)
        self.assertEqual(query["state"], ["opaque-state"])
        return query["code"][0]

    def test_discovery_variants_public_origin_and_challenge(self):
        for name in ("oauth-protected-resource", "oauth-authorization-server", "openid-configuration"):
            for suffix in ("", "/", "/mcp", "/mcp/"):
                response = self.client.get(f"/.well-known/{name}{suffix}", headers={
                    "Host": "internal.railway", "X-Forwarded-Proto": "http", "X-Forwarded-Host": "untrusted.example",
                })
                self.assertEqual(response.status_code, 200, response.text)
                data = response.json()
                if name == "oauth-protected-resource":
                    self.assertEqual(data["resource"], RESOURCE)
                    self.assertEqual(data["authorization_servers"], [PUBLIC_ORIGIN])
                else:
                    self.assertEqual(data["registration_endpoint"], PUBLIC_ORIGIN + "/register")
                    self.assertEqual(data["authorization_endpoint"], PUBLIC_ORIGIN + "/authorize")
                    self.assertEqual(data["token_endpoint"], PUBLIC_ORIGIN + "/token")
                    self.assertEqual(data["code_challenge_methods_supported"], ["S256"])
        for path in ("/mcp", "/mcp/"):
            response = self.client.post(path)
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.headers["www-authenticate"],
                             f'Bearer resource_metadata="{PUBLIC_ORIGIN}/.well-known/oauth-protected-resource/mcp"')

    def test_dcr_aliases_and_clear_errors(self):
        for path in ("/register", "/register/", "/mcp/register", "/mcp/register/"):
            self.register(path)
            self.assertEqual(self.client.post(path, json={}).status_code, 400)
        for path in ("/authorize", "/authorize/", "/mcp/authorize", "/mcp/authorize/"):
            self.assertEqual(self.client.get(path).status_code, 400)
        for path in ("/token", "/token/", "/mcp/token", "/mcp/token/"):
            self.assertEqual(self.client.post(path, data={}).status_code, 401)
        self.assertEqual(self.client.get("/oauth/consent?ticket=invalid").status_code, 400)
        for path in ("/oauth/register", "/mcp/registration"):
            self.assertEqual(self.client.post(path).status_code, 400)

    def test_authorize_token_refresh_restart_and_tools(self):
        client = self.register(auth_method="client_secret_post")
        code = self.approve(client)
        credentials = {"client_id": client["client_id"], "client_secret": client["client_secret"]}
        exchange = {**credentials, "grant_type": "authorization_code", "code": code,
                    "redirect_uri": client["redirect_uris"][0], "code_verifier": "v" * 64}
        self.assertEqual(self.client.post("/token", data={**exchange, "code_verifier": "bad"}).status_code, 400)
        self.assertEqual(self.client.post("/token", data={**exchange, "redirect_uri": "https://evil.example/"}).status_code, 400)
        # Replace both app and provider, reopening the same file as a redeploy would.
        new_db = SQLiteEngine(self.path)
        self.addCleanup(new_db.engine.dispose)
        with TestClient(make_app(AgentOAuthProvider(new_db)), follow_redirects=False) as restarted:
            result = restarted.post("/token/", data=exchange)
            self.assertEqual(result.status_code, 200, result.text)
            token = result.json()
            self.assertEqual(restarted.post("/token", data=exchange).status_code, 400)
            for path in ("/mcp", "/mcp/"):
                tools = restarted.post(path, headers={"Authorization": "Bearer " + token["access_token"],
                    "Accept": "application/json, text/event-stream"},
                    json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
                self.assertEqual(tools.status_code, 200, tools.text)
                names = {tool["name"] for tool in tools.json()["result"]["tools"]}
                self.assertTrue({"get_active_plan", "get_run", "replace_in_plan"}.issubset(names))
            refresh = {**credentials, "grant_type": "refresh_token", "refresh_token": token["refresh_token"]}
            self.assertEqual(restarted.post("/token", data=refresh).status_code, 200)
            self.assertEqual(restarted.post("/token", data=refresh).status_code, 400)
            with patch.dict(os.environ, {"STRIDE_AGENT_TOKEN": "rotated"}):
                self.assertEqual(restarted.post("/mcp", headers={"Authorization": "Bearer " + token["access_token"]}).status_code, 401)

    def test_invalid_client_redirect_resource_and_public_client_pkce(self):
        client = self.register()
        for extra in ({"client_id": "unknown"}, {"redirect_uri": "https://evil.example/"}):
            self.assertEqual(self.authorize(client, **extra).status_code, 400)
        invalid = self.authorize(client, resource="https://evil.example/mcp")
        self.assertIn("invalid_target", invalid.headers["location"])
        code = self.approve(client)
        result = self.client.post("/token", data={"client_id": client["client_id"],
            "grant_type": "authorization_code", "code": code, "code_verifier": "v" * 64,
            "redirect_uri": client["redirect_uris"][0]})
        self.assertEqual(result.status_code, 200, result.text)

    def test_expired_code_and_access_token_are_rejected(self):
        client = self.register()
        code = self.approve(client)
        exchange = {"client_id": client["client_id"], "grant_type": "authorization_code",
                    "code": code, "code_verifier": "v" * 64, "redirect_uri": client["redirect_uris"][0]}
        with patch("app.agent_mcp_oauth.time.time", return_value=time.time() + 301):
            self.assertEqual(self.client.post("/token", data=exchange).status_code, 400)
        result = self.client.post("/token", data=exchange)
        self.assertEqual(result.status_code, 200)
        access = result.json()["access_token"]
        with patch("app.agent_mcp_oauth.time.time", return_value=time.time() + 3601):
            self.assertEqual(self.client.post("/mcp", headers={"Authorization": "Bearer " + access}).status_code, 401)

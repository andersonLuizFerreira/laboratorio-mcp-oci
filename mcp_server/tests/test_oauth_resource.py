import io
import json
import os
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx2
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

import server
from oauth_resource import Auth0TokenVerifier, OAuthConfig


ISSUER = "https://tenant-teste.example/"
RESOURCE = "https://mcp-teste.example/mcp"
CLIENT = "cliente-ficticio"
CONFIG = OAuthConfig(ISSUER, RESOURCE, frozenset({CLIENT}))
METADATA = "/.well-known/oauth-protected-resource/mcp"


def public_jwk(key, kid):
    return {
        **json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())),
        "kid": kid, "alg": "RS256", "use": "sig",
    }


class OAuthTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.rotated = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        self.now = 1000
        self.requests = []
        self.body = {"keys": [public_jwk(self.key, "first")]}
        self.status = 200
        self.verifier = Auth0TokenVerifier(
            CONFIG, clock=lambda: self.now, transport=httpx2.MockTransport(self.jwks)
        )

    def jwks(self, request):
        self.requests.append(str(request.url))
        return httpx2.Response(
            self.status, json=self.body, headers={"Location": "https://outro.example/keys"}
        )

    def token(self, *, key=None, kid="first", algorithm="RS256", headers=None, omit=(), **overrides):
        claims = dict(
            iss=ISSUER, aud=RESOURCE, exp=int(time.time()) + 120,
            sub="usuario-ficticio", azp=CLIENT, scope="mcp:read",
        )
        claims.update(overrides)
        for name in omit:
            del claims[name]
        return jwt.encode(
            claims, self.key if key is None else key, algorithm=algorithm,
            headers={"kid": kid, **(headers or {})},
        )

    async def test_valid_token_and_auth0_profiles(self):
        for token in (
            self.token(),
            self.token(aud=[RESOURCE, ISSUER + "userinfo"]),
            self.token(omit=("azp",), client_id=CLIENT, nbf=int(time.time()) - 1),
            self.token(client_id=CLIENT, headers={"jku": "https://ignorado.example/keys"}),
        ):
            result = await self.verifier.verify_token(token)
            self.assertIsNotNone(result)
            self.assertEqual((result.resource, result.client_id, result.scopes), (RESOURCE, CLIENT, ["mcp:read"]))
        self.assertEqual(self.requests, [CONFIG.jwks_url])

    async def test_invalid_tokens(self):
        cases = {
            "opaque": "opaco",
            "wrong signature": self.token(key=self.rotated),
            "wrong issuer": self.token(iss=ISSUER.rstrip("/")),
            "wrong audience": self.token(aud=RESOURCE + "/extra"),
            "only userinfo": self.token(aud=[ISSUER + "userinfo"]),
            "malformed audience": self.token(aud=[RESOURCE, 123]),
            "expired": self.token(exp=int(time.time()) - 1),
            "future nbf": self.token(nbf=int(time.time()) + 120),
            "string exp": self.token(exp=str(int(time.time()) + 120)),
            "malformed nbf": self.token(nbf=True),
            "missing exp": self.token(omit=("exp",)),
            "missing client": self.token(omit=("azp",)),
            "wrong client": self.token(azp="outro"),
            "conflicting client": self.token(client_id="outro"),
            "malformed client": self.token(azp=[CLIENT]),
            "empty subject": self.token(sub=""),
            "missing subject": self.token(omit=("sub",)),
            "malformed scope": self.token(scope=["mcp:read"]),
        }
        for name, token in cases.items():
            with self.subTest(name=name):
                self.assertIsNone(await self.verifier.verify_token(token))

    async def test_unsupported_algorithm_and_header_rejected_before_jwks(self):
        for token in (
            self.token(key="a" * 64, algorithm="HS256"),
            self.token(key="", algorithm="none"),
            self.token(headers={"crit": ["feature"], "feature": True}),
        ):
            self.assertIsNone(await self.verifier.verify_token(token))
        self.assertEqual(self.requests, [])

    async def test_unavailable_jwks_and_redirect(self):
        self.status = 302
        self.assertIsNone(await self.verifier.verify_token(self.token()))
        self.status = 503
        self.now += 16
        self.assertIsNone(await self.verifier.verify_token(self.token()))
        self.assertEqual(self.requests, [CONFIG.jwks_url] * 2)

    async def test_jwks_timeout(self):
        async def unresponsive(_request):
            import anyio
            await anyio.sleep_forever()

        verifier = Auth0TokenVerifier(CONFIG, transport=httpx2.MockTransport(unresponsive))
        verifier.TIMEOUT_SECONDS = 0.01
        self.assertIsNone(await verifier.verify_token(self.token()))

    async def test_rotation_refresh_limit_and_closed_failure_after_expiry(self):
        self.assertIsNotNone(await self.verifier.verify_token(self.token()))
        self.body = {"keys": [public_jwk(self.rotated, "second")]}
        for kid in ("unknown", "unknown2", "second"):
            self.assertIsNone(await self.verifier.verify_token(self.token(key=self.rotated, kid=kid)))
        self.assertEqual(len(self.requests), 1)
        self.now += 16
        self.assertIsNotNone(await self.verifier.verify_token(self.token(key=self.rotated, kid="second")))
        self.assertIsNone(await self.verifier.verify_token(self.token()))
        self.assertEqual(len(self.requests), 2)
        self.status = 503
        self.now += 301
        self.assertIsNone(await self.verifier.verify_token(self.token(key=self.rotated, kid="second")))
        self.assertEqual(len(self.requests), 3)

    def test_configuration_requires_trusted_settings(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ValueError):
            OAuthConfig.from_env()
        for config in (
            OAuthConfig("http://tenant.example/", RESOURCE, frozenset({CLIENT})),
            OAuthConfig("https://tenant.example", RESOURCE, frozenset({CLIENT})),
            OAuthConfig(ISSUER, RESOURCE, frozenset()),
            OAuthConfig(ISSUER, RESOURCE, frozenset({CLIENT}), "outro:read"),
            OAuthConfig(ISSUER, RESOURCE, frozenset({CLIENT}), "mcp:read", "outro:write"),
        ):
            with self.assertRaises(ValueError):
                config.validate()

    async def test_http_metadata_rejections_and_streamable_tools(self):
        app = server.create_server(CONFIG, self.verifier).streamable_http_app(
            stateless_http=True, json_response=True
        )
        def api_response(request, *, timeout):
            if isinstance(request, str):
                self.assertEqual((request, timeout), ("http://api:8000/health", 3))
                return io.StringIO('{"status":"ok"}')
            self.assertEqual(request.full_url, "http://api:8000/mcp/pessoas?limite=2&offset=1")
            self.assertEqual(request.header_items(), [("X-mcp-token", "somente-teste")])
            self.assertEqual(timeout, 10)
            return io.StringIO('[{"id":1,"nome":"Pessoa fictícia"}]')

        with TemporaryDirectory() as temp:
            token_path = Path(temp) / "token"
            token_path.write_text("somente-teste", encoding="utf-8")
            with patch.object(server, "TOKEN_PATH", token_path), patch.object(
                server, "urlopen", side_effect=api_response
            ) as api:
                async with app.router.lifespan_context(app), httpx2.AsyncClient(
                    transport=httpx2.ASGITransport(app=app), base_url="http://127.0.0.1:8001"
                ) as http:
                    metadata = await http.get(METADATA)
                    self.assertEqual(metadata.status_code, 200)
                    self.assertEqual(metadata.json()["resource"], RESOURCE)
                    self.assertEqual(metadata.json()["authorization_servers"], [ISSUER])
                    self.assertEqual(metadata.json()["scopes_supported"], ["mcp:read", "mcp:write"])
                    self.assertEqual((await http.get("/.well-known/oauth-authorization-server")).status_code, 404)
                    for token, status, error in (
                        (None, 401, "invalid_token"),
                        ("opaco", 401, "invalid_token"),
                        (self.token(exp=1), 401, "invalid_token"),
                        (self.token(aud="https://outro.example/"), 401, "invalid_token"),
                        (self.token(azp="outro"), 401, "invalid_token"),
                        (self.token(scope="openid"), 403, "insufficient_scope"),
                        (self.token(omit=("scope",)), 403, "insufficient_scope"),
                    ):
                        headers = {"Accept": "application/json, text/event-stream"}
                        if token:
                            headers["Authorization"] = f"Bearer {token}"
                        response = await http.post("/mcp", headers=headers, json={
                            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": "verificar_api", "arguments": {}},
                        })
                        self.assertEqual(response.status_code, status)
                        challenge = response.headers["WWW-Authenticate"]
                        self.assertIn(f'error="{error}"', challenge)
                        self.assertIn(f'https://mcp-teste.example{METADATA}', challenge)
                    api.assert_not_called()
                    http.headers["Authorization"] = f"Bearer {self.token(aud=[RESOURCE, ISSUER + 'userinfo'])}"
                    async with streamable_http_client(
                        "http://127.0.0.1:8001/mcp", http_client=http
                    ) as (read, write), ClientSession(read, write) as session:
                        await session.initialize()
                        tools = await session.list_tools()
                        self.assertEqual(
                            {tool.name for tool in tools.tools},
                            {
                                "verificar_api", "listar_pessoas",
                                "buscar_contatos", "cadastrar_contato",
                                "editar_contato",
                            },
                        )
                        expected_scopes = {
                            "verificar_api": ["mcp:read"],
                            "listar_pessoas": ["mcp:read"],
                            "buscar_contatos": ["mcp:read"],
                            "cadastrar_contato": ["mcp:read", "mcp:write"],
                            "editar_contato": ["mcp:read", "mcp:write"],
                        }
                        for tool in tools.tools:
                            descriptor = tool.model_dump(by_alias=True)
                            self.assertEqual(
                                descriptor["_meta"]["securitySchemes"],
                                [{"type": "oauth2", "scopes": expected_scopes[tool.name]}],
                            )
                        health = await session.call_tool("verificar_api", {})
                        people = await session.call_tool("listar_pessoas", {"limite": 2, "offset": 1})
                        self.assertFalse(health.is_error)
                        self.assertFalse(people.is_error)
                        self.assertEqual(health.structured_content, {"status": "ok"})
                        self.assertEqual(people.structured_content, {"result": [{"id": 1, "nome": "Pessoa fictícia"}]})
                    self.assertEqual(api.call_count, 2)


    async def test_agenda_pelo_cliente_mcp(self):
        app = server.create_server(CONFIG, self.verifier).streamable_http_app(
            stateless_http=True, json_response=True
        )
        contato = {"id": 1, "nome": "Pessoa fictícia", "telefone": "00000000001"}

        def api_response(request, *, timeout):
            if request.get_method() == "GET":
                self.assertEqual(request.get_header("X-mcp-token"), "token-read")
                self.assertIn("/mcp/contatos/busca?nome=", request.full_url)
                return io.StringIO(json.dumps([contato]))
            self.assertEqual(request.get_header("X-mcp-write-token"), "token-write")
            if request.get_method() == "POST":
                self.assertEqual(json.loads(request.data)["telefone"], contato["telefone"])
                return io.StringIO(json.dumps(contato))
            self.assertEqual(request.get_method(), "PATCH")
            self.assertEqual(json.loads(request.data), {"nome": "Pessoa revisada"})
            return io.StringIO(json.dumps({**contato, "nome": "Pessoa revisada"}))

        with TemporaryDirectory() as temp:
            read_path, write_path = Path(temp) / "read", Path(temp) / "write"
            read_path.write_text("token-read", encoding="utf-8")
            write_path.write_text("token-write", encoding="utf-8")
            with patch.object(server, "TOKEN_PATH", read_path), patch.object(
                server, "WRITE_TOKEN_PATH", write_path
            ), patch.object(server, "urlopen", side_effect=api_response) as api:
                async with app.router.lifespan_context(app):
                    for allowed in (False, True):
                        scope = "mcp:read mcp:write" if allowed else "mcp:read"
                        async with httpx2.AsyncClient(
                            transport=httpx2.ASGITransport(app=app),
                            base_url="http://127.0.0.1:8001",
                            headers={"Authorization": f"Bearer {self.token(scope=scope)}"},
                        ) as http:
                            async with streamable_http_client(
                                "http://127.0.0.1:8001/mcp", http_client=http
                            ) as (read, write), ClientSession(read, write) as session:
                                await session.initialize()
                                found = await session.call_tool("buscar_contatos", {"nome": "Pessoa"})
                                self.assertEqual(found.structured_content, {"result": [contato]})
                                created = await session.call_tool("cadastrar_contato", {
                                    "nome": contato["nome"], "telefone": contato["telefone"]
                                })
                                updated = await session.call_tool("editar_contato", {
                                    "pessoa_id": contato["id"], "nome": "Pessoa revisada"
                                })
                                if not allowed:
                                    self.assertTrue(created.is_error)
                                    self.assertTrue(updated.is_error)
                                    for response in (created, updated):
                                        self.assertEqual(
                                            response.model_dump(by_alias=True)["_meta"],
                                            {"mcp/www_authenticate": [
                                                'Bearer error="insufficient_scope", '
                                                'scope="mcp:read mcp:write", '
                                                f'resource_metadata="https://mcp-teste.example{METADATA}"'
                                            ]},
                                        )
                                    self.assertEqual(api.call_count, 1)
                                else:
                                    self.assertEqual(created.structured_content, contato)
                                    self.assertEqual(updated.structured_content, {
                                        **contato, "nome": "Pessoa revisada"
                                    })
                    self.assertEqual(api.call_count, 4)

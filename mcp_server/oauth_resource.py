"""Validação de access tokens do Auth0 no limite HTTP do MCP."""

import json
import os
import time
from dataclasses import dataclass
from urllib.parse import urlsplit

import anyio
import httpx2
import jwt
from mcp.server.auth.provider import AccessToken
from pydantic import AnyHttpUrl


def _https_url(value: str, *, issuer: bool = False) -> AnyHttpUrl:
    parts = urlsplit(value)
    url = AnyHttpUrl(value)
    if (
        parts.scheme != "https" or not parts.hostname
        or parts.username is not None or parts.password is not None
        or parts.query or parts.fragment or str(url) != value
        or (issuer and parts.path != "/")
    ):
        raise ValueError("URL OAuth deve ser HTTPS canônica")
    return url


@dataclass(frozen=True)
class OAuthConfig:
    issuer: str
    resource: str
    client_ids: frozenset[str]
    read_scope: str = "mcp:read"
    write_scope: str = "mcp:write"

    @property
    def jwks_url(self) -> str:
        return self.issuer + ".well-known/jwks.json"

    @classmethod
    def from_env(cls) -> "OAuthConfig":
        clients = frozenset(
            value.strip() for value in os.getenv("MCP_OAUTH_CLIENT_IDS", "").split(",")
        )
        config = cls(
            issuer=os.getenv("MCP_OAUTH_ISSUER", ""),
            resource=os.getenv("MCP_OAUTH_RESOURCE", ""),
            client_ids=clients,
            read_scope=os.getenv("MCP_OAUTH_SCOPE", "mcp:read"),
            write_scope=os.getenv("MCP_OAUTH_WRITE_SCOPE", "mcp:write"),
        )
        config.validate()
        return config

    def validate(self) -> None:
        _https_url(self.issuer, issuer=True)
        _https_url(self.resource)
        if urlsplit(self.resource).path != "/mcp":
            raise ValueError("MCP_OAUTH_RESOURCE deve identificar o endpoint /mcp")
        if not self.client_ids or any(not item or any(c.isspace() for c in item) for item in self.client_ids):
            raise ValueError("MCP_OAUTH_CLIENT_IDS deve listar clientes autorizados")
        if self.read_scope != "mcp:read":
            raise ValueError("O escopo de leitura deve ser mcp:read")
        if self.write_scope != "mcp:write":
            raise ValueError("O escopo de escrita deve ser mcp:write")


class Auth0TokenVerifier:
    CACHE_SECONDS = 300
    REFRESH_INTERVAL_SECONDS = 15
    TIMEOUT_SECONDS = 3
    MAX_JWKS_BYTES = 128 * 1024

    def __init__(self, config: OAuthConfig, *, transport=None, clock=time.monotonic):
        config.validate()
        self.config = config
        self._transport = transport
        self._clock = clock
        self._keys: dict[str, jwt.PyJWK] = {}
        self._expires = float("-inf")
        self._next_refresh = float("-inf")
        self._refresh_lock = anyio.Lock()

    async def _fetch_keys(self) -> dict[str, jwt.PyJWK]:
        data = bytearray()
        with anyio.fail_after(self.TIMEOUT_SECONDS):
            async with httpx2.AsyncClient(
                transport=self._transport, timeout=self.TIMEOUT_SECONDS,
                follow_redirects=False, trust_env=False,
            ) as client:
                async with client.stream("GET", self.config.jwks_url) as response:
                    response.raise_for_status()
                    async for chunk in response.aiter_bytes():
                        if len(data) + len(chunk) > self.MAX_JWKS_BYTES:
                            raise ValueError("JWKS muito grande")
                        data.extend(chunk)
        document = json.loads(data)
        if not isinstance(document, dict) or not isinstance(document.get("keys"), list):
            raise ValueError("JWKS inválido")
        keys: dict[str, jwt.PyJWK] = {}
        for item in document["keys"]:
            if (
                not isinstance(item, dict) or item.get("kty") != "RSA"
                or item.get("use", "sig") != "sig" or item.get("alg", "RS256") != "RS256"
                or ("key_ops" in item and item["key_ops"] != ["verify"])
            ):
                continue
            kid = item.get("kid")
            if not isinstance(kid, str) or not kid or kid in keys:
                raise ValueError("kid ausente ou duplicado no JWKS")
            key = jwt.PyJWK.from_dict(item, algorithm="RS256")
            if key.key.key_size >= 2048:
                keys[kid] = key
        if not keys:
            raise ValueError("JWKS sem chaves RSA utilizáveis")
        return keys

    async def _find_key(self, kid: str) -> jwt.PyJWK | None:
        now = self._clock()
        if now < self._expires and kid in self._keys:
            return self._keys[kid]
        async with self._refresh_lock:
            now = self._clock()
            if now < self._expires and kid in self._keys:
                return self._keys[kid]
            if now >= self._next_refresh:
                self._next_refresh = now + self.REFRESH_INTERVAL_SECONDS
                try:
                    keys = await self._fetch_keys()
                except (httpx2.HTTPError, TimeoutError, ValueError, TypeError, RecursionError, jwt.PyJWTError):
                    # Uma falha não prolonga a validade do cache existente.
                    pass
                else:
                    self._keys = keys
                    self._expires = self._clock() + self.CACHE_SECONDS
            if self._clock() < self._expires:
                return self._keys.get(kid)
        return None

    async def verify_token(self, token: str) -> AccessToken | None:
        if len(token) > 16 * 1024 or token.count(".") != 2:
            return None
        try:
            header = jwt.get_unverified_header(token)
            kid = header.get("kid")
            if (
                header.get("alg") != "RS256" or not isinstance(kid, str)
                or not kid or len(kid) > 128 or "crit" in header
            ):
                return None
            key = await self._find_key(kid)
            if key is None:
                return None
            claims = jwt.decode(
                token, key, algorithms=["RS256"], issuer=self.config.issuer,
                audience=self.config.resource,
                options={"require": ["iss", "aud", "exp", "sub"]},
            )
        except (jwt.PyJWTError, ValueError, TypeError, OverflowError, RecursionError):
            return None

        subject = claims["sub"]
        if not isinstance(subject, str) or not subject.strip():
            return None
        if any(type(claims[name]) is not int for name in ("exp", "nbf", "iat") if name in claims):
            return None
        identities = [claims[name] for name in ("azp", "client_id") if name in claims]
        if not identities or any(
            not isinstance(value, str) or value != identities[0] for value in identities
        ) or identities[0] not in self.config.client_ids:
            return None
        scope = claims.get("scope", "")
        if not isinstance(scope, str):
            return None
        return AccessToken(
            token=token, client_id=identities[0], scopes=scope.split(),
            expires_at=claims["exp"], resource=self.config.resource, subject=subject,
        )

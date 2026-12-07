import json
import os
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from pydantic import Field

from oauth_resource import Auth0TokenVerifier, OAuthConfig


API_URL = "http://api:8000"
TOKEN_PATH = Path("/run/secrets/mcp_api_token")

def verificar_api() -> dict[str, str]:
    """Consulta o estado da FastAPI do laboratório."""
    with urlopen(f"{API_URL}/health", timeout=3) as resposta:
        return {"status": json.load(resposta)["status"]}


def listar_pessoas(
    limite: Annotated[int, Field(ge=1, le=100)] = 20,
    offset: Annotated[int, Field(ge=0)] = 0,
) -> list[dict[str, int | str]]:
    """Lista os IDs e nomes das pessoas cadastradas, com paginação."""
    token = TOKEN_PATH.read_text(encoding="utf-8").strip()
    parametros = urlencode({"limite": limite, "offset": offset})
    requisicao = Request(
        f"{API_URL}/mcp/pessoas?{parametros}",
        headers={"X-MCP-Token": token},
    )

    with urlopen(requisicao, timeout=10) as resposta:
        return json.load(resposta)


def create_server(config: OAuthConfig, verifier: Auth0TokenVerifier | None = None) -> MCPServer:
    server = MCPServer(
        "Laboratório MCP",
        token_verifier=verifier if verifier is not None else Auth0TokenVerifier(config),
        auth=AuthSettings(
            issuer_url=config.issuer,
            resource_server_url=config.resource,
            required_scopes=[config.scope],
            validate_token_resource=True,
        ),
    )
    server.tool()(verificar_api)
    server.tool()(listar_pessoas)
    return server


if __name__ == "__main__":
    create_server(OAuthConfig.from_env()).run(
        transport="streamable-http",
        host=os.getenv("MCP_BIND_HOST", "127.0.0.1"),
        port=8001,
        stateless_http=True,
        json_response=True,
    )

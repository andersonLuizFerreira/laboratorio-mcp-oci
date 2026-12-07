import json
import os
from functools import wraps
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode, urlsplit
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.routes import create_protected_resource_routes
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import AnyHttpUrl, Field

from oauth_resource import Auth0TokenVerifier, OAuthConfig


API_URL = "http://api:8000"
TOKEN_PATH = Path("/run/secrets/mcp_api_token")
WRITE_TOKEN_PATH = Path("/run/secrets/mcp_api_write_token")
WRITE_SCOPE = "mcp:write"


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


def _ler_json(requisicao: Request, *, timeout: int = 10):
    try:
        with urlopen(requisicao, timeout=timeout) as resposta:
            return json.load(resposta)
    except HTTPError as erro:
        mensagens = {
            403: "Acesso à API interna negado.",
            404: "Contato não encontrado.",
            409: "Nome ou telefone já cadastrado. Consulte o contato e confirme o ID antes de editar.",
            422: "Dados inválidos. Confira os campos informados.",
        }
        detalhe = mensagens.get(erro.code, "API interna indisponível.")
        erro.close()
        raise ValueError(f"API interna respondeu HTTP {erro.code}: {detalhe}") from None
    except (URLError, TimeoutError, ValueError):
        raise ValueError("API interna indisponível.") from None


class _EscritaNaoAutorizada(PermissionError):
    pass


def _exigir_escrita() -> None:
    access_token = get_access_token()
    if access_token is None or WRITE_SCOPE not in access_token.scopes:
        raise _EscritaNaoAutorizada(
            "A operação exige consentimento para o escopo mcp:write."
        )


def buscar_contatos(
    nome: Annotated[str | None, Field(min_length=1, max_length=150)] = None,
    telefone: Annotated[str | None, Field(min_length=1, max_length=30)] = None,
) -> list[dict[str, int | str]]:
    """Busca até 20 contatos por trecho do nome, ou pelo telefone completo em dígitos. Se houver várias pessoas, confirme qual é a correta."""
    if (nome is None) == (telefone is None):
        raise ValueError("Informe exatamente um dos campos: nome ou telefone.")

    token = TOKEN_PATH.read_text(encoding="utf-8").strip()
    parametros = urlencode(
        {"nome": nome} if nome is not None else {"telefone": telefone}
    )
    requisicao = Request(
        f"{API_URL}/mcp/contatos/busca?{parametros}",
        headers={"X-MCP-Token": token},
    )
    return _ler_json(requisicao)


def cadastrar_contato(
    nome: Annotated[str, Field(min_length=1, max_length=150)],
    telefone: Annotated[str, Field(min_length=1, max_length=30)],
) -> dict[str, int | str]:
    """Cadastra um contato apenas quando solicitado. Em conflito, consulte e confirme uma edição separada. Exige mcp:write."""
    _exigir_escrita()
    token = WRITE_TOKEN_PATH.read_text(encoding="utf-8").strip()
    corpo = json.dumps(
        {"nome": nome, "telefone": telefone},
        ensure_ascii=False,
    ).encode("utf-8")
    requisicao = Request(
        f"{API_URL}/mcp/contatos",
        data=corpo,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-MCP-Write-Token": token,
        },
    )
    return _ler_json(requisicao)


def editar_contato(
    pessoa_id: Annotated[int, Field(ge=1)],
    nome: Annotated[str | None, Field(min_length=1, max_length=150)] = None,
    telefone: Annotated[str | None, Field(min_length=1, max_length=30)] = None,
) -> dict[str, int | str]:
    """Edita nome, telefone ou ambos de um ID confirmado quando solicitado. Exige mcp:write."""
    _exigir_escrita()
    if nome is None and telefone is None:
        raise ValueError("Informe nome, telefone ou ambos.")

    token = WRITE_TOKEN_PATH.read_text(encoding="utf-8").strip()
    corpo = {
        chave: valor
        for chave, valor in {"nome": nome, "telefone": telefone}.items()
        if valor is not None
    }
    requisicao = Request(
        f"{API_URL}/mcp/contatos/{pessoa_id}",
        data=json.dumps(corpo, ensure_ascii=False).encode("utf-8"),
        method="PATCH",
        headers={
            "Content-Type": "application/json",
            "X-MCP-Write-Token": token,
        },
    )
    return _ler_json(requisicao)


def create_server(config: OAuthConfig, verifier: Auth0TokenVerifier | None = None) -> MCPServer:
    class AgendaServer(MCPServer):
        def streamable_http_app(self, **kwargs):
            app = super().streamable_http_app(**kwargs)
            resource = AnyHttpUrl(config.resource)
            metadata = create_protected_resource_routes(
                resource, [AnyHttpUrl(config.issuer)],
                scopes_supported=[config.read_scope, config.write_scope],
            )
            paths = {route.path for route in metadata}
            app.router.routes[:] = [
                *metadata, *(
                    route for route in app.router.routes
                    if getattr(route, "path", None) not in paths
                ),
            ]
            return app

    server = AgendaServer(
        "Laboratório MCP",
        token_verifier=verifier if verifier is not None else Auth0TokenVerifier(config),
        auth=AuthSettings(
            issuer_url=config.issuer,
            resource_server_url=config.resource,
            required_scopes=[config.read_scope],
            validate_token_resource=True,
        ),
    )
    leitura = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
    escrita = ToolAnnotations(
        readOnlyHint=False, destructiveHint=False,
        idempotentHint=False, openWorldHint=False,
    )
    resource_url = urlsplit(config.resource)
    metadata_url = (
        f"{resource_url.scheme}://{resource_url.netloc}"
        f"/.well-known/oauth-protected-resource{resource_url.path.rstrip('/')}"
    )
    desafio_escrita = (
        f'Bearer error="insufficient_scope", scope="{config.read_scope} {config.write_scope}", '
        f'resource_metadata="{metadata_url}"'
    )

    def com_desafio_oauth(tool):
        @wraps(tool)
        def executar(*args, **kwargs):
            try:
                return tool(*args, **kwargs)
            except _EscritaNaoAutorizada as erro:
                return CallToolResult(
                    content=[TextContent(type="text", text=str(erro))],
                    is_error=True,
                    _meta={"mcp/www_authenticate": [desafio_escrita]},
                )
        return executar

    # Clients discover the scopes for each operation through tools/list.
    # These declarations do not grant access; the transport and tool still enforce it.
    for tool in (verificar_api, listar_pessoas, buscar_contatos):
        server.add_tool(
            tool, annotations=leitura,
            meta={"securitySchemes": [{"type": "oauth2", "scopes": [config.read_scope]}]},
        )
    for tool in (cadastrar_contato, editar_contato):
        server.add_tool(
            com_desafio_oauth(tool), annotations=escrita,
            meta={"securitySchemes": [{
                "type": "oauth2", "scopes": [config.read_scope, config.write_scope],
            }]},
        )
    return server


if __name__ == "__main__":
    create_server(OAuthConfig.from_env()).run(
        transport="streamable-http",
        host=os.getenv("MCP_BIND_HOST", "127.0.0.1"),
        port=8001,
        stateless_http=True,
        json_response=True,
    )

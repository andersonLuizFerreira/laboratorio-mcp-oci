import json
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from mcp.server.mcpserver import MCPServer
from pydantic import Field


API_URL = "http://api:8000"
TOKEN_PATH = Path("/run/secrets/mcp_api_token")

mcp = MCPServer("Laboratório MCP")


@mcp.tool()
def verificar_api() -> dict[str, str]:
    """Consulta o estado da FastAPI do laboratório."""
    with urlopen(f"{API_URL}/health", timeout=3) as resposta:
        return {"status": json.load(resposta)["status"]}


@mcp.tool()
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


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8001,
        stateless_http=True,
        json_response=True,
    )
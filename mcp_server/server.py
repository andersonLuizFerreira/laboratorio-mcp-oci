import json
from urllib.request import urlopen

from mcp.server import MCPServer

mcp = MCPServer("Laboratório MCP")


@mcp.tool()
def verificar_api() -> dict[str, str]:
    """Consulta o estado da FastAPI do laboratório."""
    with urlopen("http://api:8000/health", timeout=3) as resposta:
        return {"status": json.load(resposta)["status"]}


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8001,
        stateless_http=True,
        json_response=True,
    )

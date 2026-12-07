# Validação do projeto

| Superfície | Evidência |
|---|---|
| ChatGPT Web → MCP → FastAPI | A ferramenta `verificar_api` retornou `{"status":"ok"}` |
| ChatGPT Web → MCP → FastAPI → PostgreSQL | `listar_pessoas` retornou sete registros com ID e nome na consulta de aceitação |
| Autorização e transporte | Testes de integração com chaves e API de teste em [test_oauth_resource.py](mcp_server/tests/test_oauth_resource.py) |

O [manual de operação](docs/operacao.md) apresenta os critérios para repetir os testes em outra instalação.

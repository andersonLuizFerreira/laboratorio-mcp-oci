# Validação do projeto

## Agenda telefônica pelo MCP

A agenda permite buscar registros completos por trecho do nome ou telefone
completo, cadastrar e editar contatos. Duplicatas de nome ou telefone geram
conflito; não há exclusão pelo MCP. A listagem paginada continua sendo um resumo
sem números de telefone.

| Superfície | Evidência nesta revisão | Resultado |
|---|---|---|
| Transporte MCP e OAuth | `cd mcp_server && python -m unittest discover -s tests -v`; JWKS e FastAPI simulados; chamadas via Streamable HTTP | 16 testes passaram |
| Contratos FastAPI | `cd backend && python -m unittest discover -s tests -v`; PostgreSQL simulado | 3 testes passaram |
| Migração 003 | [Teste descartável com PGlite](database/tests/test_agenda_pglite.mjs); dados fictícios | Unicidade, aborto transacional, preservação dos registros, busca e edição parcial confirmados |
| Dependências Python | `python -m pip check` | Sem dependências quebradas |
| PostgreSQL/Supabase externo, Auth0, Docker na VM e ChatGPT Web | Ensaio de implantação e aceitação do conector | Pendente |

A suíte MCP verifica leitura com `mcp:read`, bloqueio de escrita sem
`mcp:write`, operações autorizadas de cadastro e edição e catálogo sem
exclusão. O teste PGlite executa o SQL em um motor PostgreSQL isolado; não
substitui os testes de concorrência com conexões independentes nem a
homologação com o Supabase. A API preservou os contratos de sessão existentes;
a aceitação pelo navegador ainda deve ser repetida.

Para repetir os testes e validar o conector com dados de demonstração, siga
o [manual de operação](docs/operacao.md). Não implante até registrar a
homologação e confirmar o procedimento de reversão.

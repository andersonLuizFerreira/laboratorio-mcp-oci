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

## Diagnóstico de implantação — 2026-12-07

O commit `6e93651a6028ca37acc1967371e9ea69eade153e` foi obtido na VM via GitHub. O checkout permaneceu em `829ccd542e174b70e5a03651459c1f16338fb17c`. Os três containers estavam ativos e a API reportou saúde no Docker.

A consulta somente de leitura ao banco em uso encontrou zero grupos de nomes duplicados, um grupo de quatro registros com telefone normalizado duplicado e zero telefones sem dígitos. A consulta administrativa confirmou que `postgres` é proprietário de `public.pessoas` e que o catálogo não registra chaves estrangeiras apontando para a tabela nem gatilhos de usuário ativos nela.

Aguardando revisão da limpeza seletiva e da migração em transação única. Nenhuma exclusão, migração, reconstrução de imagem ou validação pelo conector foi executada nesta etapa.

## Migração 003 aplicada

Após a limpeza manual informada pelo responsável, uma consulta ao Supabase confirmou que `public.pessoas` estava vazia. Foi aplicada a migração 003 do commit `6e93651a6028ca37acc1967371e9ea69eade153e`, com limite de espera pelo bloqueio e bloqueio transacional da tabela. A consulta posterior confirmou a restrição de telefone validada e os dois índices únicos válidos.

Para este laboratório, foi acordado usar um único segredo para as duas montagens internas. O OAuth externo mantém `mcp:read` e `mcp:write` distintos. A configuração efetiva na VM, a delegação no Auth0, o rebuild e os testes do cliente e do ChatGPT permanecem pendentes.

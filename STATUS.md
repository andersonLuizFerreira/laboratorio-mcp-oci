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
| PostgreSQL/Supabase externo, Auth0, Docker na VM e ChatGPT Web | [Aceitação no conector implantado](#aceitação-da-agenda-no-conector-implantado) | Confirmada em 07/12/2026 |

A suíte MCP verifica leitura com `mcp:read`, bloqueio de escrita sem
`mcp:write`, operações autorizadas de cadastro e edição e catálogo sem
exclusão. O teste PGlite executa o SQL em um motor PostgreSQL isolado; não
substitui os testes de concorrência com conexões independentes nem a
homologação com o Supabase. A API preservou os contratos de sessão existentes;
a aceitação do conector implantado está registrada ao final desta página.

Para repetir os testes e validar o conector com dados de demonstração, siga
o [manual de operação](docs/operacao.md). Em novas publicações, registre a homologação e confirme o procedimento de reversão.

## Diagnóstico de implantação — 2026-12-07

O commit `6e93651a6028ca37acc1967371e9ea69eade153e` foi obtido na VM via GitHub. O checkout permaneceu em `829ccd542e174b70e5a03651459c1f16338fb17c`. Os três containers estavam ativos e a API reportou saúde no Docker.

A consulta somente de leitura ao banco em uso encontrou zero grupos de nomes duplicados, um grupo de quatro registros com telefone normalizado duplicado e zero telefones sem dígitos. A consulta administrativa confirmou que `postgres` é proprietário de `public.pessoas` e que o catálogo não registra chaves estrangeiras apontando para a tabela nem gatilhos de usuário ativos nela.

Aguardando revisão da limpeza seletiva e da migração em transação única. Nenhuma exclusão, migração, reconstrução de imagem ou validação pelo conector foi executada nesta etapa.

## Migração 003 aplicada

Após a limpeza manual informada pelo responsável, uma consulta ao Supabase confirmou que `public.pessoas` estava vazia. Foi aplicada a migração 003 do commit `6e93651a6028ca37acc1967371e9ea69eade153e`, com limite de espera pelo bloqueio e bloqueio transacional da tabela. A consulta posterior confirmou a restrição de telefone validada e os dois índices únicos válidos.

Para este laboratório, foi acordado usar um único segredo para as duas montagens internas. O OAuth externo mantém `mcp:read` e `mcp:write` distintos. A configuração efetiva na VM, a delegação no Auth0, o rebuild e os testes do cliente e do ChatGPT permanecem pendentes.

## Publicação de API e MCP na VM

A revisão `6e93651a6028ca37acc1967371e9ea69eade153e` está no checkout ativo. Somente API e MCP foram reconstruídos. A revisão anterior `829ccd542e174b70e5a03651459c1f16338fb17c` e as imagens em uso antes da troca foram preservadas com tags de reversão. A primeira tentativa falhou no healthcheck da API porque o código copiado para a imagem estava ilegível para o usuário do container. O rollback restaurou a revisão e as imagens anteriores. A publicação seguinte passou após corrigir as permissões dos arquivos de código. Caddy e volumes foram preservados. Não houve nova limpeza nem reaplicação da migração.

O Compose passou em `config --quiet` com o override local `compose.agenda-local.yaml`, que deve permanecer por último na lista de arquivos do Compose para reproduzir esta configuração. As duas montagens foram verificadas nos containers sem imprimir o segredo. Como compartilham a mesma credencial, elas **não separam privilégios dentro da rede Docker**. No MCP, `mcp:read` e `mcp:write` permanecem distintos. A API ficou saudável. As rotas internas testadas retornaram 404 pelo proxy público, o MCP sem token retornou 401 e os metadados OAuth e a rota pública de saúde retornaram 200.

- **Cliente MCP em teste isolado:** 16 testes passaram com OAuth e FastAPI simulados. A suíte cobre o fluxo da agenda, escrita negada a token de leitura e catálogo sem exclusão. Isso não comprova o comportamento com tokens reais do Auth0.
- **FastAPI em teste isolado:** a tentativa com a imagem de produção parou na importação dos testes por falta de `httpx2`. Os três testes anteriores permanecem evidência da revisão, não desta execução.
- **Conector Laboratório MCP WEB:** saúde e listagem responderam. A sessão ainda expõe apenas essas duas ferramentas. A atualização do catálogo e a aceitação da agenda pelo ChatGPT permanecem pendentes.
- **Auth0 e cliente MCP autenticado:** falta confirmar acesso administrativo ao tenant e o par usuário/cliente de teste autorizado, delegar `mcp:write` somente a esse par e renovar o consentimento. Falta repetir o fluxo com um token real de leitura e outro de leitura e escrita. A aceitação de ponta a ponta permanece pendente.

## Homologação de leitura após a PR #2 — 2026-12-07

Roteiro e código consultados na `main` em `10756a056ed61055c56bf5a371a949e89a4138ea`. A última revisão implantada registrada neste arquivo é `6e93651a6028ca37acc1967371e9ea69eade153e`. O SHA em execução não foi aferido nesta sessão.

| Verificação | Resultado observado |
|---|---|
| Servidor HTTPS, Streamable HTTP e `tools/list` com OAuth `mcp:read` | **Bloqueada.** O teste de conectividade com `curl.exe` para o endpoint público `/mcp` retornou erro 6 (falha de resolução do host). O teste DNS no terminal retornou acesso negado. Não foi possível estabelecer a sessão OAuth ou obter o catálogo do servidor. |
| Servidor, chamada autenticada a `buscar_contatos` | **Pendente.** Sem sessão OAuth e sem o resultado de `tools/list`, a chamada não foi executada. O retorno de ID, nome e telefone segue sem validação. |
| Catálogo do Laboratório MCP WEB no ChatGPT | Anunciou apenas `verificar_api` e `listar_pessoas`. A primeira retornou `status: ok`. A segunda respondeu com os campos `id` e `nome`. |
| ChatGPT, chamada a `buscar_contatos` | **Bloqueada pelo catálogo desta sessão.** A ferramenta não estava disponível para chamada. |

O código em `main` registra `buscar_contatos`. O catálogo observado no ChatGPT não confirma quais ferramentas o servidor anuncia diretamente. Para concluir, em um ambiente com acesso ao endpoint público na porta 443, concluir o login e o consentimento OAuth para `mcp:read` em um cliente MCP compatível, executar `tools/list` e, se a busca estiver anunciada, consultar o contato fictício e conferir os três campos. Repetir no ChatGPT quando o catálogo expuser a ferramenta.

## Leitura autenticada no endpoint implantado

Em 07/12, um cliente local concluiu o fluxo de autorização do Auth0 com `mcp:read` e consultou o endpoint público por HTTPS (porta 443), via Streamable HTTP. O `tools/list` anunciou `verificar_api`, `listar_pessoas`, `buscar_contatos`, `cadastrar_contato` e `editar_contato`. O catálogo não ofereceu exclusão. A chamada a `buscar_contatos` por nome retornou um registro fictício com ID, nome e telefone; os valores não são publicados.

O catálogo disponibilizado pela instalação do Laboratório MCP WEB nesta sessão continua limitado a saúde e listagem. O teste direto confirma a busca no servidor, não no ChatGPT. Nenhum contato foi alterado e não houve teste de mutação ou de busca por telefone nesta sessão.

## Leitura validada no Laboratório MCP WEB

Em uma nova sessão do ChatGPT, o catálogo do app passou a expor `buscar_contatos`, `cadastrar_contato` e `editar_contato`, além das duas ferramentas anteriores. A consulta pelo nome de teste e a consulta inversa pelo telefone, normalizado para dígitos, retornaram o mesmo registro fictício com ID, nome e telefone. O catálogo não ofereceu exclusão. Não houve escrita nesta etapa; cadastro, edição, duplicatas e o bloqueio de escrita para um usuário de leitura ainda precisam ser validados com OAuth real.

## Cadastro pelo Laboratório MCP WEB

Uma tentativa de cadastro fictício pela ferramenta `cadastrar_contato` no ChatGPT retornou `INVALID_ARGUMENT`, tanto com o telefone formatado quanto só com dígitos. Consultas posteriores por nome e telefone não localizaram o contato. O erro apresentado pelo cliente não esclarece se a chamada chegou ao servidor nem se a sessão tinha `mcp:write`; verificar o escopo efetivo e o retorno sanitizado no próximo ensaio. Nenhum dado de contato ou credencial foi registrado neste relatório.

## Diagnóstico da permissão de escrita no Auth0

Na API do Auth0 correspondente ao endpoint `/mcp`, `mcp:read` era a única permissão cadastrada. O cliente OAuth do laboratório tinha acesso delegado à única permissão existente. Portanto, `mcp:write`, embora anunciado nos metadados do servidor, não estava disponível para concessão pelo Auth0. A configuração foi apenas consultada. Para o novo teste, cadastrar a permissão de escrita, restringi-la ao cliente e usuário de teste e renovar o consentimento solicitando a permissão explicitamente.

## Publicação da PR #3: escopos por ferramenta

A revisão de código `36048fb9cff6cd9aa1da470265ed7c9d54659709` foi publicada na VM. Somente o MCP foi reconstruído e reiniciado; FastAPI e Caddy mantiveram os mesmos containers e o banco não foi alterado. O Compose passou em `config --quiet` e a imagem anterior foi preservada com uma tag de reversão. O arquivo de código dentro do novo container correspondeu à revisão por checksum. As montagens internas permanecem legíveis; nenhum conteúdo delas foi exposto.

A primeira tentativa parou antes do rebuild devido às permissões do arquivo no checkout e voltou à revisão anterior. Na segunda, a permissão de leitura foi restaurada antes do build. Após a troca, `/mcp` sem autenticação respondeu 401, a saúde retornou `ok` e o conector existente continuou encontrando um contato fictício. A configuração do Auth0 não foi alterada. Ainda faltam a concessão restrita de `mcp:write`, atualização do catálogo e do consentimento do conector, e validação real de escrita.

## Concessão de escrita e renovação da conexão

No Auth0, os escopos `mcp:read` e `mcp:write` foram concedidos de forma delegada ao aplicativo de teste e atribuídos diretamente à conta usada no ensaio. Os demais aplicativos e o acesso anônimo ficaram sem concessões para essa API. A sessão antiga do ChatGPT retornou `UNAUTHORIZED` com indicação de escopo insuficiente e solicitação para autenticar novamente. O cadastro não foi gravado. A reconexão com novo consentimento e a prova de escrita continuam pendentes.

## Cadastro homologado no ChatGPT

Em 07/12/2026, após atualizar o catálogo do Laboratório MCP WEB, o primeiro cadastro ainda retornou escopo insuficiente. O novo consentimento OAuth solicitou explicitamente `mcp:write`. Depois da reconexão, consultas prévias por nome e telefone confirmaram a ausência do contato fictício. A chamada de cadastro criou o registro, e as duas consultas seguintes retornaram o mesmo ID, nome e telefone. Nenhum dado do contato ou credencial foi publicado aqui. A homologação confirma cadastro e busca nos dois sentidos; edição e rejeição de duplicatas não foram exercitadas nesta sessão.

## Aceitação da agenda no conector implantado

- **Cadastro e busca:** confirmados no Laboratório MCP WEB no ChatGPT após renovar a autorização com `mcp:write`. Busca por nome e por telefone retornou o mesmo registro fictício.
- **Edição:** confirmada em um registro de teste separado. O nome mudou e as buscas seguintes preservaram o ID e o telefone.
- **Duplicatas:** tentativas com somente o nome repetido e somente o telefone repetido foram recusadas. As buscas confirmaram que não surgiram registros extras nem houve alteração do original. Nesta interface a recusa aparece como `INVALID_ARGUMENT`, sem mensagem específica de duplicata.
- **Somente leitura:** antes da renovação, a busca funcionou, mas o cadastro exigiu `mcp:write` e não gravou. Após a concessão, o mesmo cadastro foi aceito.
- **Exclusão:** o catálogo autenticado do servidor e o catálogo do ChatGPT não expõem nenhuma ferramenta de exclusão.

A saúde do serviço e a revisão implantada foram verificadas durante a publicação. Os ensaios usaram registros fictícios; nenhum valor de contato ou credencial foi incluído no relatório.

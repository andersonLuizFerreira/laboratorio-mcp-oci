# STATUS.md — Laboratório MCP OCI

Última atualização: 06/12/2026.
Responsável: Anderson Luiz Ferreira.
Branch de desenvolvimento: feature/oauth-mcp.
Regras de colaboração: [AGENTS.md](AGENTS.md).

## Objetivo atual

O MCP está publicado com HTTPS e Auth0. O fluxo OAuth e as duas ferramentas foram validados com dados fictícios. Falta cadastrar e testar o conector no ChatGPT. A comunicação MCP → FastAPI usa o token interno existente.

## Diagnóstico registrado

Fonte: diagnóstico do Codex comunicado por Anderson em 06/12/2026. Os resultados abaixo foram relatados pelo Codex; não constituem uma nova execução de testes pelo ChatGPT.

### Git

- Branch ativa na VM no momento do diagnóstico: feature/oauth-mcp, commit 03db1f2.
- main sincronizada no commit 273d751.
- Árvore de trabalho limpa e branches rastreando as respectivas remotas.
- AGENTS.md lido e adotado.
- Os commits de AGENTS.md foram criados em paralelo nas duas branches, com conteúdo equivalente.
- A publicação deste STATUS.md acrescenta um commit de documentação à feature; a VM precisa sincronizá-lo antes de novos trabalhos.

### Infraestrutura e serviços

| Componente | Resultado informado |
|---|---|
| FastAPI | Ativa e saudável; publicada em 127.0.0.1:8000 |
| Healthcheck | API local respondeu com status ok |
| Caddy | Ativo nas portas 80/443; configuração válida, com aviso de formatação |
| HTTPS | Domínio responde |
| MCP | Ativo, porta interna 8001, sem publicação direta no host |
| SDK MCP | Versão 2.3.0 instalada |
| Transporte | Streamable HTTP |
| Caddy → MCP | Acesso interno a mcp:8001/mcp confirmado |
| Ferramentas | verificar_api e listar_pessoas disponíveis |
| MCP → FastAPI | Token interno X-MCP-Token |
| HTTPS /internal/mcp | Retorna 404, conforme regra atual do Caddyfile |
| Compose | Combinação dos dois arquivos versionados e de configuração local não versionada para Supabase |
| Validação Compose | docker compose config --quiet aprovado |

Nenhum código, segredo, configuração ativa ou container foi alterado ou reiniciado durante o diagnóstico. Nenhum valor de segredo foi lido ou exibido, segundo o relatório.

## Decisões e propostas

### Confirmado

- Continuar o laboratório; suspender a liberação da VM até a integração externa estar validada.
- Desenvolver na branch feature/oauth-mcp, preservando main.
- Usar GitHub e os arquivos AGENTS.md e STATUS.md para coordenar ChatGPT e Codex.
- Manter independentes a sessão web, o token interno MCP → FastAPI e o OAuth externo.
- Manter as ferramentas MCP somente para leitura.

### Proposta ainda em avaliação

Avaliar Supabase Auth como servidor de autorização OAuth 2.1, evitando adicionar um serviço pesado à VM. A escolha não está aprovada como implementação definitiva. Confirmar a disponibilidade no plano gratuito e a compatibilidade com os requisitos atuais do ChatGPT, do protocolo MCP e do SDK instalado, especialmente identificação do recurso, audiência e escopos. Se houver incompatibilidade, documentar alternativas antes de escolher.

## Estudo de viabilidade OAuth — Codex (06/12/2026)

Esta seção registra investigação documental e inspeção somente leitura do ambiente. Nenhum serviço OAuth foi habilitado, nenhuma rota foi publicada, nenhuma credencial ou permissão foi alterada e nenhum container foi reiniciado.

### Evidências confirmadas

#### Requisitos do ChatGPT e do MCP

- O servidor MCP HTTP deve atuar como **OAuth Resource Server**: validar o Bearer token em cada requisição, mas não emitir tokens nem implementar login.
- O cliente descobre o servidor de autorização por **Protected Resource Metadata (RFC 9728)**. Uma requisição sem token deve receber `401` e `WWW-Authenticate` com `resource_metadata`.
- O ChatGPT usa Authorization Code com PKCE `S256` e envia o parâmetro RFC 8707 `resource` nas requisições de autorização e de token.
- O token precisa ser validado quanto a assinatura, emissor, audiência/recurso, expiração, validade temporal e escopos. O recurso canônico deve ser exatamente a URL pública do endpoint MCP.
- O ChatGPT aceita credenciais estáticas, Client ID Metadata Documents (CIMD) ou Dynamic Client Registration (DCR). A documentação atual prefere CIMD quando o provedor o suporta, mas mantém DCR compatível.
- O endpoint externo pode usar Streamable HTTP, já adotado pelo projeto. A porta interna 8001 não precisa nem deve ser publicada diretamente no host; o Caddy pode encaminhar somente as rotas necessárias.

#### SDK MCP Python instalado

Foi inspecionado o container ativo, sem modificar seu estado:

- `mcp==2.3.0`, `pydantic==2.14.4`, `starlette==1.10.0` e `uvicorn==0.55.0`.
- `MCPServer` aceita `token_verifier=` e `auth=AuthSettings(...)`.
- `TokenVerifier.verify_token(token)` deve retornar `AccessToken` ou `None`.
- `AccessToken` possui `client_id`, `scopes`, `expires_at`, `resource`, `subject` e `claims`.
- `AuthSettings` possui `issuer_url`, `resource_server_url`, `required_scopes` e `validate_token_resource`.
- Na versão 2.3.0, `validate_token_resource=True` compara `AccessToken.resource` com `resource_server_url`; deixá-lo indefinido gera aviso e não aplica essa comparação. A recomendação é configurá-lo explicitamente ou validar a audiência integralmente no `TokenVerifier`.
- O SDK publica Protected Resource Metadata e produz os desafios HTTP 401/403 quando `token_verifier` e `AuthSettings` são configurados juntos.
- A versão 2.3.0 já contém a correção para a vulnerabilidade de aceitação de token destinado a outro recurso que afetava versões 2.0.0 a 2.1.1. Isso não elimina a obrigação de configurar a validação de audiência/recurso.

#### Supabase Auth

- O Supabase Auth oferece servidor OAuth 2.1 em beta, disponível em todos os planos e sem cobrança separada.
- Suporta Authorization Code com PKCE, refresh token, descoberta, JWKS, clientes públicos ou confidenciais e DCR opcional.
- O plano gratuito documenta cota de 50.000 MAUs; usuários que autenticarem ou renovarem token contam como MAU. A permanência no plano gratuito continua sujeita às demais cotas e políticas do projeto.
- É necessário habilitar o servidor OAuth, hospedar uma interface de autenticação/consentimento e cadastrar previamente o cliente ou habilitar DCR.
- DCR permite que qualquer cliente alcançável se registre; deve ser acompanhado de consentimento explícito, monitoramento, revogação e revisão de redirect URIs.
- Os access tokens são JWTs e podem ter `aud` personalizado por Custom Access Token Hook. A validação local deve usar JWKS e algoritmo assimétrico, sem compartilhar o segredo JWT do projeto.
- Os escopos OAuth nativos documentados atualmente são `openid`, `email`, `profile` e `phone`; escopos personalizados ainda não são suportados diretamente. Esses escopos controlam informações OIDC, não o acesso às tabelas nem às ferramentas MCP.
- A documentação consultada não comprova de forma suficiente que o Supabase preserve automaticamente o parâmetro RFC 8707 `resource` enviado pelo ChatGPT e o transforme em `aud`. Essa compatibilidade precisa ser testada antes da aprovação definitiva. Um hook baseado no `client_id` pode definir audiência fixa, mas não deve ser tratado como equivalente ao eco dinâmico de `resource` sem teste.

### Avaliação de viabilidade

O Supabase Auth é **viável para um protótipo controlado**, com a vantagem de evitar um novo serviço pesado na VM. A adoção definitiva ainda não está aprovada.

Recomendação para o primeiro teste:

1. Usar um cliente ChatGPT pré-registrado ou DCR em ambiente controlado; não depender de CIMD, pois não foi encontrada confirmação de suporte do Supabase a CIMD.
2. Definir a URL canônica proposta como `https://laborat-anderson.ddns.net/mcp` e exigir essa mesma audiência no token.
3. Configurar um Custom Access Token Hook limitado ao cliente OAuth aprovado para emitir `aud` igual ao recurso MCP.
4. Não exigir escopo fictício. Enquanto não houver escopo personalizado, usar validação de `client_id`, `aud`, `iss`, `exp`/`nbf`, assinatura e uma política explícita de leitura no servidor MCP; a tela de consentimento deve explicar claramente o acesso a `id` e `nome`.
5. Manter o token `X-MCP-Token` exclusivamente na comunicação MCP → FastAPI. O token OAuth não deve ser repassado à FastAPI nem ao PostgreSQL.
6. Se o teste mostrar rejeição do parâmetro `resource`, audiência incorreta, escopos inadequados ou DCR incompatível, interromper a implementação e comparar um provedor com suporte MCP/CIMD explícito, como Auth0, antes de desenvolver servidor OAuth próprio.

### Arquivos provavelmente afetados em uma etapa futura

- `mcp_server/server.py`: `TokenVerifier`, validação JWT/JWKS e `AuthSettings`.
- `mcp_server/requirements.txt`: biblioteca consolidada de JWT/JWKS, com versão fixada após protótipo e auditoria.
- `compose.yaml` e/ou `compose.override.yaml`: parâmetros não secretos de issuer, recurso, JWKS e escopos; segredos continuam fora do Git.
- `caddy/Caddyfile`: encaminhamento restrito de `/mcp` e do Protected Resource Metadata para o serviço MCP, sem publicar a porta 8001.
- frontend/rotas específicas ainda a definir: login Supabase e tela de consentimento. A autenticação web existente não é automaticamente uma sessão Supabase Auth e não deve ser confundida com ela.
- `README.md`, `docs/09-servidor-mcp.md`, `docs/11-diagramas-tecnicos.md` e `docs/12-guia-de-reproducao.md`: arquitetura aprovada, configuração sanitizada e evidências reais.

### Estratégia de testes proposta

1. Testes unitários do verificador: assinatura, `iss`, `aud/resource`, `exp`, `nbf`, escopos e `client_id`.
2. Testes HTTP locais: Protected Resource Metadata, 401 sem token, 401 com token inválido/expirado, 403 por política insuficiente e sucesso com token válido.
3. Confirmar que uma requisição rejeitada não chega às ferramentas nem à FastAPI.
4. Validar `docker compose config --quiet`, saúde da API, autenticação web existente, CSRF e ferramentas internas antes e depois de qualquer rebuild futuro.
5. Testar descoberta, DCR ou cliente estático e PKCE com MCP Inspector.
6. Somente após isso, publicar a rota pelo Caddy e testar o ChatGPT com dados fictícios e evidências sanitizadas.

### Compatibilidade de permissões do token interno

Inspeção somente leitura confirmou:

- arquivo no host e mounts: modo `0644`, UID/GID `1001:1001`;
- container MCP: UID/GID `10001:10001`;
- container API: UID/GID `10001:10001`.

Aplicar `chmod 0600` no arquivo atual impediria a leitura pelos dois containers. A correção recomendada para uma etapa operacional é testar uma cópia de rollback e então usar propriedade/grupo compatível com GID 10001 e modo `0640`, ou uma ACL mínima equivalente. Antes da mudança devem ser verificados o comportamento de bind mount do Compose, a leitura em ambos os containers e a recuperação após recriação. Nenhuma permissão foi alterada nesta tarefa.

### Referências oficiais consultadas

- OpenAI — autenticação de plugins/MCP: https://developers.openai.com/plugins/build/auth
- OpenAI — adicionar servidor MCP personalizado: https://developers.openai.com/api/docs/guides/custom-mcp-server
- MCP — especificação de autorização 2026-07-28: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization
- MCP Python SDK — autorização do servidor: https://py.sdk.modelcontextprotocol.io/run/authorization/
- MCP Python SDK — release 2.3.0: https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.3.0
- Supabase — OAuth 2.1 Server: https://supabase.com/docs/guides/auth/oauth-server
- Supabase — MCP Authentication: https://supabase.com/docs/guides/auth/oauth-server/mcp-authentication
- Supabase — OAuth Flows: https://supabase.com/docs/guides/auth/oauth-server/oauth-flows
- Supabase — Token Security e RLS: https://supabase.com/docs/guides/auth/oauth-server/token-security
- Supabase — Monthly Active Users: https://supabase.com/docs/guides/platform/manage-your-usage/monthly-active-users

### Limitações desta investigação

- Não foram habilitados Supabase Auth OAuth Server, DCR, hooks, usuários ou clientes OAuth.
- Não foi executado fluxo real de autorização, consentimento, PKCE, emissão ou validação de token.
- Não foram testados MCP Inspector ou ChatGPT nesta etapa.
- A documentação oficial pode evoluir, especialmente porque o servidor OAuth do Supabase está em beta.
- Não foi escolhido pacote Python de JWT nem desenho final da tela de consentimento.



## Revisão independente do estudo pelo ChatGPT (06/12/2026)

Foram conferidas as páginas oficiais atuais da OpenAI, MCP e Supabase.

- A OpenAI exige que o parâmetro RFC 8707 `resource` seja mantido no fluxo de autorização e token, e que o access token seja vinculado ao recurso MCP esperado (normalmente por `aud`). O Resource Server deve validar assinatura, emissor, audiência, expiração e escopos. Referência: https://developers.openai.com/plugins/build/auth
- A especificação MCP também exige que o cliente envie `resource` tanto na autorização quanto na troca do token e que o servidor valide que o token foi emitido para aquele recurso. Referência: https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/basic/authorization.mdx
- A documentação Supabase confirma OAuth 2.1 com PKCE, JWKS e Custom Access Token Hooks. Porém, foi encontrado um issue público ainda aberto no projeto supabase/auth solicitando suporte explícito a RFC 8707 (propagar `resource` para `aud`). Isso indica que não devemos presumir que o Supabase aceite e vincule dinamicamente o recurso enviado pelo ChatGPT: https://github.com/supabase/auth/issues/2610
- Um Custom Access Token Hook que define audiência fixa com base no `client_id` pode ser suficiente para um protótipo de recurso único, mas não comprova, por si só, conformidade com o requisito de eco do parâmetro `resource`. A compatibilidade deve ser demonstrada por teste ponta a ponta e pela inspeção dos parâmetros e claims, sem aceitar tokens com audiência genérica.

### Decisão da revisão

**Supabase Auth permanece como candidato de protótipo, mas não está aprovado para implantação externa.** Antes de implementar, Codex deve verificar se a versão ativa do Supabase OAuth Server realmente preserva `resource` nos endpoints de autorização e token e se o token emitido contém a audiência canônica exata do MCP. Se não houver suporte, não contornar o requisito com validação permissiva ou audiência genérica; comparar um provedor OAuth com suporte comprovado a RFC 8707/CIMD ou considerar servidor de autorização próprio/consolidado.



## Decisão de Anderson — opção 1 aprovada (06/12/2026)

Anderson aprovou a realização de um protótipo controlado com Supabase Auth para comprovar o tratamento do parâmetro OAuth `resource` (RFC 8707) e a emissão de um access token com audiência vinculada ao endpoint MCP. A aprovação é limitada a esse protótipo; não autoriza exposição pública do MCP, implantação definitiva, mudanças destrutivas, publicação de segredos ou alteração do fluxo de autenticação web existente.

### Escopo do protótipo

1. Confirmar o projeto Supabase alvo e se o OAuth Server está disponível/habilitável no plano e projeto atuais.
2. Preferir ambiente/projeto de teste isolado. Não alterar usuários, políticas RLS, tabelas ou autenticação usada por aplicações existentes.
3. Usar cliente OAuth de teste e redirect URI controlada. Não habilitar DCR publicamente sem avaliar abuso e controles.
4. Inspecionar o fluxo de autorização e token com o parâmetro `resource` canônico do MCP. Registrar se o parâmetro é aceito, preservado e validado.
5. Inspecionar claims do JWT sem registrar ou publicar o token: emissor, audiência, expiração, subject e client_id/claims relevantes. Nunca colar tokens, códigos de autorização, refresh tokens ou client secrets em GitHub, logs compartilhados ou mensagens.
6. Verificar se um Custom Access Token Hook consegue definir a audiência correta para o cliente de teste e se isso atende integralmente aos requisitos do ChatGPT/MCP. Uma audiência fixa só é aceitável para o protótipo de recurso único se a vinculação ao recurso for demonstrada e não houver aceitação de audiência genérica.
7. Produzir resultado objetivo: aprovado para próxima fase, incompatível, ou inconclusivo. Em caso de falha, interromper e comparar provedores alternativos; não enfraquecer validação.
8. Não modificar o servidor MCP, Caddy, Compose ou serviços da VM durante a prova de conceito, salvo autorização posterior explícita.

### Próxima tarefa — Codex

Preparar e executar a prova de conceito controlada de Supabase Auth, começando por confirmar o projeto/ambiente de teste e os passos de habilitação. Antes de qualquer alteração no painel ou no projeto Supabase, apresentar a Anderson a lista exata de mudanças necessárias, impacto e possibilidade de reversão. Não ativar o OAuth Server, criar cliente, hook ou usuário sem essa confirmação específica. Depois da autorização e execução, registrar no STATUS.md os endpoints efetivamente observados, comportamento de `resource`, claims relevantes (sem valores secretos), testes, limitações e conclusão. Não expor tokens ou credenciais.
## Resultado da PoC Supabase Auth — Codex (06/12/2026)

**Incompatível com o requisito de audiência vinculada ao recurso MCP, na configuração nativa testada.** A rodada foi executada em projeto Supabase Free isolado, com conta fictícia, cliente público pré-registrado, Authorization Code com PKCE S256, escopo `openid`, DCR desativado e sem Custom Access Token Hook. A VM e o servidor MCP ficaram fora da execução.

A descoberta em `/.well-known/oauth-authorization-server/auth/v1` retornou HTTP 200, anunciou S256 e não anunciou endpoint de DCR. O JWKS em `/auth/v1/.well-known/jwks.json` retornou HTTP 200. O cliente local confirmou o estado do callback antes da troca do código.

| `resource` em `/auth/v1/oauth/authorize` | `resource` em `/auth/v1/oauth/token` | Autorização → token | Audiência emitida |
|---|---|---|---|
| URL canônica do MCP | Mesma URL canônica | HTTP 302 → 200 | `authenticated` |
| Ausente | Ausente | HTTP 302 → 200 | `authenticated` |
| URL canônica do MCP | Outro recurso HTTPS | HTTP 302 → 200 | `authenticated` |

Em cada caso, a assinatura foi verificada pelo JWKS. O emissor e `client_id` corresponderam aos valores esperados, o token estava dentro da validade e `sub` estava presente. O campo `resource` não apareceu nos detalhes retornados pela API de consentimento. A rodada não determinou se ele foi armazenado internamente. O valor divergente na troca não foi rejeitado. Tokens, códigos, senhas e identificadores da conta foram omitidos do registro.

A conclusão vale para o fluxo de código de autorização do projeto hospedado, sem hook. Fluxos de refresh, hooks e a integração real com o ChatGPT ficaram fora desta rodada. Um hook de audiência fixa não demonstraria, por si só, que o provedor respeita o recurso solicitado. Para a próxima fase, comparar provedores com vínculo comprovado ao recurso antes de aprovar a integração externa.

Referências: [RFC 8707](https://www.rfc-editor.org/rfc/rfc8707), [autenticação MCP na OpenAI](https://developers.openai.com/plugins/build/auth), [fluxos OAuth do Supabase](https://supabase.com/docs/guides/auth/oauth-server/oauth-flows) e [issue Supabase Auth #2610](https://github.com/supabase/auth/issues/2610).


## Decisão de Anderson — protótipo Auth0 aprovado (06/12/2026)

A PoC nativa do Supabase Auth sem hook foi reprovada quanto à vinculação de audiência ao recurso. Preservar Supabase como PostgreSQL; não alterar autenticação web, API, MCP, Caddy ou containers. Anderson aprovou investigar e testar Auth0 como próximo provedor, com prioridade absoluta ao plano gratuito. A aprovação não equivale à autorização de implantação definitiva ou contratação paga.

### Tarefa concluída — Codex: PoC Auth0 isolada

1. Confirmar na documentação oficial atual do Auth0 e da OpenAI a disponibilidade no plano gratuito de Resource Parameter Compatibility Profile (RFC 8707), API personalizada, PKCE S256, JWKS, escopos e registro estático de cliente; identificar limitações de tenant, funcionalidades beta e custos. Registrar links e data. Se algum recurso indispensável exigir pagamento, interromper e reportar.
2. Usar tenant de teste isolado, cliente público de teste pré-registrado, redirect URI loopback controlada e conta fictícia. Antes de criar recursos externos ou habilitar configurações, apresentar as mudanças necessárias ao responsável; não habilitar DCR público nem contratar serviços.
3. Configurar API de teste com identificador correspondente exatamente à URL canônica MCP definida no estudo anterior, perfil de compatibilidade resource e escopo de leitura (por exemplo, mcp:read), se suportados. A URL funciona como identificador OAuth; não publicar endpoint real nesta PoC.
4. Executar Authorization Code com PKCE S256 e state; validar assinatura via JWKS, emissor, audiência, expiração, cliente e escopos. Não aceitar token genérico ou de outro recurso.
5. Registrar matriz de testes: recurso correto em autorização e token; recurso ausente; recurso desconhecido; divergência entre autorização e troca; token destinado a outra API; PKCE incorreto; escopo insuficiente. Distinguir rejeição pelo provedor de rejeição pela política do Resource Server. Não exigir que ausência de resource sempre falhe se o protocolo/provedor permitir recurso padrão; o fluxo MCP deverá exigir token vinculado ao recurso correto. Se refresh estiver disponível, verificar que não amplia audiência ou escopos.
6. Confirmar compatibilidade de cliente estático com ChatGPT; não presumir suporte a CIMD/DCR. Registrar metadados observados e comportamento efetivo de resource. Se houver incompatibilidade, interromper e propor alternativas sem relaxar validação.
7. Atualizar STATUS.md, com resultado aprovado/reprovado/inconclusivo, evidências sanitizadas, referências, custos, limitações e próximo passo. Commit e push apenas na feature/oauth-mcp.

Não publicar tokens, códigos, cookies, credenciais ou identificadores pessoais. Não modificar VM, servidor MCP, banco de dados, Caddy, Docker ou main nesta tarefa. O teste de integração real com ChatGPT será posterior à aprovação da arquitetura.

## Resultado da PoC Auth0 — Codex (06/12/2026)

**Aprovada para vinculação de audiência no fluxo principal. Inconclusiva para adoção definitiva.** O Auth0 emitiu um JWT que contém o recurso MCP canônico quando o cliente envia `resource` na autorização e na troca. Na troca divergente, devolveu HTTP 200 com a audiência original. O teste demonstrou que o parâmetro divergente não ampliou a audiência, mas o provedor também não sinalizou a divergência. A decisão de arquitetura segue pendente.

### Ambiente e custo

O painel mostrou plano atual Free e um trial adicional ativo. O teste usou tenant de desenvolvimento isolado, um cliente público Native pré-registrado, um usuário fictício em conexão dedicada com cadastro público fechado, callback loopback e duas APIs fictícias RS256 com autorização delegada ao cliente de teste. A API principal usou `https://laborat-anderson.ddns.net/mcp` e `mcp:read`. A API de controle usou um identificador distinto. O perfil Resource Parameter Compatibility e o emissor na resposta já estavam habilitados. DCR ficou desativado. A API principal teve acesso offline e o cliente teve rotação de refresh e grant Authorization Code. Nenhum plano pago ou add-on foi contratado. O preço oficial inclui Auth for MCP no Free. Como o trial estava ativo, esta rodada não mede o comportamento após seu término. [Preços do Auth0](https://auth0.com/pricing) · [Perfil Resource Parameter Compatibility](https://auth0.com/ai/docs/mcp/guides/resource-param-compatibility-profile)

### Evidências observadas

`/.well-known/openid-configuration` e `/.well-known/jwks.json` retornaram HTTP 200. A descoberta confirmou emissor, `/authorize`, `/oauth/token`, PKCE S256, método `none` e indicação de emissor no callback. O documento observado não anunciou CIMD nem endpoint de registro. Os sete callbacks tiveram `state` correspondente e emissor esperado. Os JWTs emitidos foram verificados localmente por RS256/JWKS, emissor, expiração, cliente (`azp` ou `client_id`), audiência e escopo. O validador exigiu a presença do identificador canônico em `aud` e o escopo `mcp:read`.

| Cenário | Resposta do Auth0 | Política do Resource Server simulado |
|---|---|---|
| Recurso canônico na autorização e na troca | Troca 200. JWT com audiências canônica e UserInfo, incluindo `mcp:read` | Aceitou |
| Recurso ausente nas duas etapas | Troca 200 com access token opaco | Rejeitou |
| Recurso desconhecido | Callback com `access_denied` na autorização | Sem token para avaliar |
| Autorização canônica e troca com outra API registrada | Troca 200. JWT manteve audiência canônica e UserInfo e preservou `mcp:read` | Aceitou o token para o MCP. A outra API não apareceu em `aud` |
| Token emitido para a API de controle | Troca 200. JWT com audiências de controle e UserInfo, incluindo `mcp:read` | Rejeitou por audiência |
| Verificador PKCE incorreto | Troca 403 com `invalid_grant` | Sem token para avaliar |
| Recurso canônico com escopo `openid` apenas | Troca 200. JWT para audiência canônica e UserInfo, sem `mcp:read` | Rejeitou por escopo |

O refresh nominal retornou HTTP 200, com audiência canônica e os escopos originais. Na tentativa combinada de solicitar a API de controle e `mcp:write`, retornou HTTP 200 com audiência canônica e sem escopos. O validador recusou esse JWT por escopo. O ensaio combinado mostrou ausência de ampliação nesse cenário. Ele não separou os efeitos das duas alterações do pedido de refresh.

### Conclusão e limites

O parâmetro na autorização selecionou a API correta, confirmado pela diferença entre os fluxos principal e de controle. A troca divergente não demonstrou tratamento explícito do `resource` no token endpoint. Os resultados não sustentam afirmar conformidade integral ou uma falha de isolamento entre as APIs. O cliente estático público funcionou no cliente local e é uma modalidade documentada pela OpenAI. O login real no ChatGPT, o callback de produção e a confirmação pós-trial ficaram fora desta rodada. Recomenda-se confirmar com o Auth0 o comportamento da troca divergente e repetir com o tenant sem o trial antes de decidir a adoção. Se a arquitetura exigir rejeição explícita da divergência, comparar outro provedor antes de implementar.

Somente este documento integra o commit. A VM, os containers, o Supabase e o código funcional ficaram fora da execução. O servidor temporário local foi encerrado. Os recursos de teste do Auth0 permanecem no tenant isolado. Nenhum código de autorização, token, cookie, senha ou identificador pessoal foi publicado.

Referências: [RFC 8707, seção 2.2](https://www.rfc-editor.org/rfc/rfc8707.html#section-2.2) · [Perfil de compatibilidade do Auth0](https://auth0.com/ai/docs/mcp/guides/resource-param-compatibility-profile) · [Changelog Auth0](https://auth0.com/changelog?version=v202643) · [PKCE para clientes públicos](https://support.auth0.com/center/s/article/combining-pkce-and-a-client-secret-for-auth0-applications) · [Autenticação MCP na OpenAI](https://developers.openai.com/plugins/build/auth)


## Decisão de arquitetura — Auth0 (06/12/2026)

Anderson aprovou o Auth0 como provedor de autorização para o laboratório e autorizou avançar com a implementação local. O Supabase permanece como PostgreSQL, sem alteração de sua autenticação. A publicação externa continua condicionada aos testes, revisão de segurança e confirmação de que as funcionalidades necessárias permanecem no plano gratuito após o trial. A troca divergente observada na PoC não ampliou audiência, mas não comprova conformidade integral com RFC 8707; registrar essa ressalva e consultar o provedor antes da exposição externa. Não contratar plano pago.

### Tarefa concluída — Codex: implementar Resource Server MCP local

1. Sincronizar feature/oauth-mcp, conferir árvore limpa, ler AGENTS.md e STATUS.md, inspecionar código, configuração efetiva e interfaces reais do SDK instalado. Preservar main.
2. Implementar módulo de validação JWT/JWKS usando biblioteca consolidada, com dependência fixada e revisada. Configurar issuer HTTPS confiável, JWKS fixo do tenant aprovado, audiência canônica MCP, lista explícita de client IDs autorizados e escopo mcp:read por configuração externa. Validar RS256 (lista fixa de algoritmos), assinatura, iss, aud, exp, nbf quando presente, sub e identidade do cliente conforme claims documentados pelo Auth0; rejeitar tokens opacos, claims malformados, algoritmos indevidos, clientes não autorizados e chaves desconhecidas. Não confiar em URLs de chaves fornecidas pelo token. Validar audiência por presença do identificador exato na lista de aud (UserInfo adicional observado na PoC é permitido), nunca por prefixo. Não transformar um claim não verificado em recurso autorizado. Aplicar timeout, cache e atualização limitada de JWKS, falhando de modo fechado quando não houver chave válida. Não registrar tokens.
3. Integrar TokenVerifier e AuthSettings do SDK MCP 2.3.0; configurar issuer_url, resource_server_url, required_scopes e validate_token_resource=True conforme interfaces verificadas. Expor Protected Resource Metadata apenas no ambiente de testes interno. Garantir que chamadas sem autenticação ou autorização não executem ferramentas. Não criar servidor de autorização próprio: Auth0 emite tokens e o MCP apenas os valida.
4. Manter verificar_api e listar_pessoas e a comunicação X-MCP-Token com FastAPI inalteradas. Não encaminhar Bearer OAuth à API ou ao banco. Preservar sessão web e CSRF.
5. Criar testes automatizados com chaves e JWTs fictícios: válido, ausente, opaco, assinatura inválida, alg indevido, issuer incorreto, audiência incorreta, audiência múltipla válida, expiração, nbf futuro, cliente não autorizado, escopo insuficiente, JWKS indisponível e rotação de chave. Testar também metadados RFC 9728, desafios HTTP 401/403 conforme SDK, rejeição antes da execução das ferramentas, e fluxo Streamable HTTP com cliente compatível. Evitar chamadas ao banco real nos testes automatizados.
6. Preparar configuração de exemplo sem segredos, documentar parâmetros e alterações necessárias no Compose local. Validar sintaxe e executar testes em ambiente isolado sem publicar portas. Não alterar Caddy ativo, liberar rota pública, reiniciar containers ativos ou modificar permissões do token existente nesta tarefa. Preparar procedimento separado de correção 0644 → 0640 com grupo compatível e verificação/rollback, sem ler ou imprimir o valor.
7. Registrar resultados reais e pendências em STATUS.md, atualizar documentação pertinente, revisar diff e segredos, commit e push somente na feature. Se alguma interface do SDK divergir ou teste falhar, documentar e não afrouxar requisitos. Entregar instruções de implantação local e rollback para revisão antes de alterar serviços ativos.

Critério de aceitação: testes locais positivos e negativos demonstram isolamento de audiência/cliente/escopo e autenticação obrigatória; configuração segura e documentação reproduzível; nenhum impacto no ambiente ativo. Não declarar integração ChatGPT concluída até teste real posterior.

### Entrega do Resource Server local — Codex (06/12/2026)

- Branch `feature/oauth-mcp`, a partir de `cf1f97b`. `mcp_server/oauth_resource.py` valida JWT RS256 com PyJWT 2.15.1 e JWKS derivado do emissor HTTPS configurado. O verificador exige cliente explicitamente autorizado e audiência canônica exata, inclusive em listas. A configuração incompleta impede a inicialização. A busca de chaves tem timeout de três segundos, cache de cinco minutos e intervalo mínimo de 15 segundos entre tentativas.
- `mcp_server/server.py` integra as interfaces instaladas de `TokenVerifier` e `AuthSettings` com validação explícita do recurso e escopo `mcp:read`. `mcp_server/requirements.txt` fixa a nova dependência e `mcp_server/Dockerfile` inclui o módulo. As ferramentas e o uso de `X-MCP-Token` foram preservados.
- `mcp_server/tests/test_oauth_resource.py` passou nos oito testes em Python 3.13 com o SDK MCP 2.3.0, usando ASGI em memória, JWKS fictício e API simulada. A suíte cobre JWTs positivos e negativos, rotatividade e indisponibilidade de chaves, metadados RFC 9728, 401/403, bloqueio antes das ferramentas e chamadas autenticadas às duas ferramentas via Streamable HTTP. A compilação Python e `pip check` passaram.
- `mcp_server/.env.example` e `compose.oauth.example.yaml` documentam configuração fictícia. O Compose 5.6.1 validou a mesclagem do arquivo base com o exemplo por `config --quiet`. Nenhum container foi iniciado localmente. A inspeção via SSH foi somente leitura e confirmou o MCP ativo sem porta publicada e a API saudável.
- `README.md`, `docs/09-servidor-mcp.md` e [docs/14-oauth-resource-server.md](docs/14-oauth-resource-server.md) registram configuração, implantação interna futura, rollback da imagem e procedimento separado para ajustar o grupo e o modo do token interno. Nenhuma dessas mudanças foi aplicada à VM.
- Pendências para implantação externa: revisar proxy e hosts/origens, verificar o Auth0 Free pós-trial, esclarecer o parâmetro divergente na troca, validar a aplicação web real e testar o callback e o conector ChatGPT. Referências oficiais estão no guia de implantação.

## Implantação HTTPS e Auth0 — Codex (06/12/2026)

Anderson autorizou a implantação na VM e a publicação HTTPS. A VM avançou na branch `feature/oauth-mcp` para `26fa7b1`, base da imagem implantada. A configuração local passou a incluir `compose.oauth.example.yaml` ao final da lista efetiva do Compose e recebeu o emissor Auth0, o recurso canônico, o ID do cliente autorizado e o escopo `mcp:read`. A configuração passou em `docker compose config --quiet`. Somente o MCP foi reconstruído e recriado. A FastAPI seguiu saudável com o mesmo tempo de atividade, usando a configuração existente do Supabase e da autenticação.

`caddy/Caddyfile` encaminha os caminhos exatos `/mcp` e `/.well-known/oauth-protected-resource/mcp` para `mcp:8001`, com preservação do caminho. A porta 8001 permanece na rede Docker. Os caminhos `/mcp/*`, `/internal/mcp` e `/internal/mcp/*` retornam 404. O Caddy validou e recarregou a configuração em execução. O cliente público existente do Auth0 recebeu o callback oficial do ChatGPT na lista de URLs permitidas, mantendo o callback loopback usado no teste. Nenhuma contratação foi realizada.

| Teste na implantação | Resultado |
|---|---|
| Descoberta pública por HTTPS | HTTP 200 com o emissor Auth0, recurso canônico e `mcp:read` |
| `/mcp` sem Bearer ou com token opaco | HTTP 401 com desafio Bearer |
| Rota pública `/mcp/pessoas` | HTTP 404 |
| Rota preexistente `/health` | HTTP 200 com estado `ok` |
| Authorization Code + PKCE S256 com conta fictícia, `state` e emissor verificados | Troca por access token Auth0 HTTP 200 |
| Inicialização Streamable HTTP através do Caddy, protocolo `2025-11-25` | HTTP 200 e sessão estabelecida |
| `tools/list` e chamadas autenticadas | `verificar_api` retornou `ok` e `listar_pessoas` com limite 1 retornou um registro no formato esperado |

### Cadastro no ChatGPT

- URL MCP: `https://laborat-anderson.ddns.net/mcp`.
- Autenticação: OAuth com cliente público pré-registrado. Use o Client ID da aplicação Auth0 `laboratorio-mcp-rfc8707-poc` e deixe o segredo em branco. O método do cliente é `none`.
- Recurso OAuth: a mesma URL MCP. Escopo exigido: `mcp:read`.
- Metadados do recurso: `https://laborat-anderson.ddns.net/.well-known/oauth-protected-resource/mcp`. O emissor e seus endpoints são descobertos a partir desse documento.
- Callback registrado: `https://chatgpt.com/connector_platform_oauth_redirect`. Se a tela de cadastro apresentar uma URL de retorno específica, registre essa URL exata em **Allowed Callback URLs** no Auth0.

O cadastro e o login dentro do ChatGPT seguem pendentes. A evidência de OAuth usa o cliente de teste, com o trial Auth0 ativo. Ainda falta confirmar o comportamento no Free após o trial. A implantação preserva a validação de audiência exata pelo MCP. O teste da sessão web com credenciais e a investigação da troca divergente de `resource` seguem sem nova execução nesta entrega.

### Reversão da implantação

Primeiro feche a rota externa para evitar encaminhar tráfego durante a restauração da imagem anterior. Se qualquer etapa falhar, interrompa a sequência e verifique a configuração efetiva.

```sh
cd /home/ubuntu/laboratorio-mcp
backup=/home/ubuntu/.config/laboratorio-mcp/mcp/rollback-oauth-yV6HnSQ0
cp -p "$backup/Caddyfile" caddy/Caddyfile
sudo docker compose exec -T caddy caddy validate --config /etc/caddy/Caddyfile
sudo docker compose exec -T caddy caddy reload --config /etc/caddy/Caddyfile
# Confirme que /mcp não chega ao Resource Server antes de continuar.
cp -p "$backup/env" .env
sudo docker tag "$(cat "$backup/image-tag")" laboratorio-mcp-mcp:latest
sudo docker compose config --quiet
sudo docker compose up -d --no-deps --no-build --force-recreate mcp
sudo docker compose ps
```

Confirme a saúde da FastAPI, a ausência de porta publicada no MCP e o retorno ao comportamento anterior. Se o conector for descontinuado, retire somente o callback do ChatGPT de **Allowed Callback URLs** no Auth0. A imagem e as cópias locais necessárias foram verificadas. A reversão não foi executada. O Git registra somente o Caddyfile e a documentação desta implantação.

Referências oficiais: [Cadastro de servidor MCP no ChatGPT](https://developers.openai.com/api/docs/guides/custom-mcp-server) · [OAuth e callbacks no ChatGPT](https://developers.openai.com/plugins/build/auth) · [Proxy reverso do Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy).

## Riscos e pendências técnicas

- O token interno MCP está em arquivo com modo 0644, segundo o diagnóstico. Avaliar proprietário, grupo, UID/GID dos containers e montagem de secrets antes de restringir permissões; não aplicar chmod 0600 ou 0640 cegamente.
- O conector no ChatGPT e a disponibilidade dos recursos Auth0 após o trial ainda precisam de validação.
- Preserve o bloqueio no Caddy aos caminhos internos da FastAPI. A consulta pelo MCP passa pela ferramenta autorizada.
- O Compose local não versionado contém parte da configuração efetiva; preservar suas funções e nunca publicar valores de credenciais.
- Não afirmar ausência absoluta de segredos ou segurança integral com base na auditoria anterior, que foi limitada.

## Plano de trabalho

- [x] Preservar código e histórico no GitHub.
- [x] Publicar documentação inicial, diagramas e relatório de auditoria.
- [x] Criar branch feature/oauth-mcp e AGENTS.md.
- [x] Registrar diagnóstico operacional informado pelo Codex.
- [x] Estudar viabilidade do Supabase Auth com referências oficiais e interfaces reais do SDK MCP 2.3.0.
- [x] Comparar alternativas e obter aprovação de Anderson para a arquitetura e a publicação externa com Auth0.
- [x] Implementar descoberta OAuth, validação de access tokens e uso de cliente pré-registrado com Authorization Code e PKCE S256.
- [x] Verificar emissor, audiência/recurso, expiração e escopos com tokens e JWKS fictícios.
- [ ] Corrigir permissões do segredo interno de forma compatível com os processos.
- [x] Configurar rota HTTPS externa específica no Caddy, sem publicar diretamente a porta 8001.
- [x] Validar sintaxe, dependências, testes locais e comunicação MCP → API.
- [ ] Validar uma sessão autenticada da aplicação web.
- [x] Testar rejeição de acesso sem token, token inválido, expirado e escopo insuficiente em ambiente isolado.
- [x] Testar Streamable HTTP pelo HTTPS público com cliente de teste e token real do Auth0.
- [ ] Configurar e testar conector ChatGPT autenticado, com dados fictícios.
- [x] Atualizar documentação e registrar evidências sanitizadas.
- [ ] Revisar alterações e solicitar aprovação para integrar feature em main.
- [ ] Somente após conclusão e autorização, desativar recursos exclusivos do laboratório preservando VM e Supabase.

## Próxima tarefa — Codex (concluída em 06/12/2026)

Realizar estudo de viabilidade, sem alterações funcionais ou operacionais:

1. Consultar documentação oficial da OpenAI, MCP e Supabase; conferir as interfaces da versão instalada do SDK.
2. Avaliar Authorization Code, PKCE S256, descoberta, registro/identificação de clientes, audiência/recurso, emissor, expiração e escopos.
3. Confirmar plano gratuito e eventuais limitações.
4. Identificar arquivos a alterar, estratégia de testes e compatibilidade de permissões do token interno.
5. Registrar resultados, referências, riscos e recomendação neste STATUS.md, distinguindo evidências de propostas.
6. Commitar na feature/oauth-mcp e apresentar os resultados a Anderson e ao ChatGPT.

Não habilitar serviços, modificar código funcional ou credenciais, publicar novas rotas, alterar permissões nem reiniciar containers nesta tarefa de investigação.

Resultado: estudo concluído e documentado acima, sem alterações funcionais ou operacionais. Decisão posterior: PoC Supabase executada e reprovada na configuração nativa; PoC Auth0 aprovada como próxima tarefa ativa.

## Registro de entregas

| Data | Agente | Entrega |
|---|---|---|
| 06/12/2026 | ChatGPT | AGENTS.md publicado em main e feature/oauth-mcp |
| 06/12/2026 | Codex (relato recebido) | Diagnóstico Git, Docker, API, MCP e Caddy; risco de permissão 0644 |
| 06/12/2026 | ChatGPT | Criação de STATUS.md na feature, consolidação do diagnóstico e próximo estudo |
| 06/12/2026 | Codex | PoC sem hook no Supabase isolado: três fluxos PKCE, audiência genérica e troca divergente aceita |
| 06/12/2026 | Codex | Estudo documental de viabilidade OAuth, inspeção das interfaces reais do SDK 2.3.0 e das permissões do token; recomendação condicional de protótipo com Supabase Auth, sem mudanças funcionais |
| 06/12/2026 | ChatGPT | Registro da aprovação da PoC Auth0 e critérios de teste |
| 06/12/2026 | Codex | PoC Auth0 isolada: sete cenários e dois testes de refresh, com vínculo de audiência no fluxo principal e ressalva na troca divergente |

| 06/12/2026 | ChatGPT | Aprovação de Auth0 e especificação da implementação local do Resource Server |
| 06/12/2026 | Codex | Resource Server Auth0 local, oito testes isolados e guia de implantação e rollback |
| 06/12/2026 | Codex | Implantação HTTPS do MCP na VM com Auth0, duas ferramentas validadas e callback do ChatGPT registrado |

## Como atualizar este arquivo

Ao concluir cada tarefa, registrar data, agente, branch, commit pertinente, arquivos alterados, decisões, testes realmente executados, resultados, bloqueios e próxima ação. Preservar o histórico das decisões e distinguir proposta de implementação aprovada. Não inserir credenciais, dados pessoais de teste, cookies ou logs privados. Conferir o estado remoto antes de editar para evitar conflitos.


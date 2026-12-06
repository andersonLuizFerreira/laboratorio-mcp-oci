# 14. Resource Server MCP com Auth0

O Auth0 emite access tokens. O MCP valida cada Bearer antes de executar as ferramentas. A chamada MCP → FastAPI continua usando exclusivamente `X-MCP-Token`. A sessão web e a proteção CSRF permanecem na FastAPI.

## Configuração

Use `mcp_server/.env.example` como modelo para um arquivo local ignorado pelo Git.

| Parâmetro | Valor esperado |
|---|---|
| `MCP_OAUTH_ISSUER` | Emissor HTTPS do tenant Auth0 aprovado, com barra final exatamente como na descoberta OIDC |
| `MCP_OAUTH_RESOURCE` | URL HTTPS canônica da API no Auth0, com caminho exato `/mcp` e sem barra final |
| `MCP_OAUTH_CLIENT_IDS` | IDs públicos dos clientes autorizados, separados por vírgula |
| `MCP_OAUTH_SCOPE` | `mcp:read`, padrão e único escopo aceito para esta aplicação |
| `MCP_BIND_HOST` | Padrão `127.0.0.1` no processo local. A imagem Docker usa `0.0.0.0` na rede interna do container |

O JWKS é derivado do emissor fixo, em `/.well-known/jwks.json`. A busca usa HTTPS, sem redirecionamento, com limite de 128 KiB e timeout total de três segundos. A aplicação usa o cache por até cinco minutos. Rotação e IDs desconhecidos podem disparar uma busca, limitada a uma tentativa a cada 15 segundos por processo. Uma falha não estende a validade do cache. Para tokens Auth0 padrão, o cliente vem de `azp`. Para o perfil RFC 9068, vem de `client_id`. Quando ambos estiverem presentes, devem coincidir. O valor canônico deve estar presente em `aud`, inclusive quando o Auth0 também inclui a audiência UserInfo.

O SDK serve os metadados RFC 9728 em `/.well-known/oauth-protected-resource/mcp`. Token ausente ou inválido resulta em HTTP 401. Token válido sem `mcp:read` resulta em HTTP 403. Ambos anunciam `resource_metadata` no desafio Bearer.

## Testes isolados

No diretório `mcp_server`, crie uma venv, instale as dependências e rode a suíte.

```sh
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -m unittest discover -s tests -v
```

Os testes geram chaves de uso efêmero, simulam o JWKS e a API e usam Streamable HTTP via ASGI em memória, sem publicar portas. A descoberta e o login real pelo ChatGPT pertencem à validação posterior.

## Implantação interna e rollback propostos

1. Para validar o exemplo em um host com Compose, copie `mcp_server/.env.example` para `mcp_server/.env.oauth-local` e substitua os valores fictícios. Na raiz, execute:

   ```sh
   docker compose -p laboratorio-mcp-oauth-local --env-file mcp_server/.env.oauth-local \
     -f compose.yaml -f compose.oauth.example.yaml config --quiet
   ```

   Os arquivos acima descrevem somente o MCP. Para executar as ferramentas nesse projeto isolado, conecte um serviço fictício chamado `api` e monte um segredo descartável em `/run/secrets/mcp_api_token`. Teste a partir da própria rede do projeto e mantenha a configuração sem `ports` e sem Caddy.
2. Para uma implantação futura na VM, sob autorização separada, capture o commit, a lista ordenada de arquivos Compose efetivos e o ID da imagem MCP em execução. Preserve a imagem anterior com uma etiqueta local de rollback. Adicione apenas o override OAuth ao final da lista real, preservando o override local e as montagens de segredos. Insira as variáveis OAuth pelo mecanismo local de interpolação e valide com `docker compose config --quiet`. Inspecione a ausência de portas publicadas no MCP.
3. Após revisar a configuração, construa e recrie apenas o serviço MCP com `docker compose up -d --no-deps --build mcp`, usando a lista efetiva de arquivos. Na rede interna, confira metadados, 401 sem Bearer, 403 sem escopo, sucesso com token válido e funcionamento das duas ferramentas com dados fictícios. Registre a resposta sem credenciais.
4. Para reverter, restaure a lista original de arquivos/variáveis e selecione a imagem de rollback com um override local `services.mcp.image`. Recrie apenas `mcp` com `docker compose up -d --no-deps --no-build --force-recreate mcp`. Confirme que a imagem é a anterior, que o serviço volta ao estado interno conhecido e que a API continua saudável. Preserve volumes e mantenha a rota externa fechada.

### Ajuste separado do segredo interno

Em uma janela futura autorizada, registre modo, UID e GID com `stat` e confira `id` nos containers API e MCP. O diagnóstico anterior registrou modo `0644`, arquivo com grupo `1001` e processos com GID `10001`. Confirme os valores e a montagem vigentes antes de agir. Se o GID efetivo ainda for compartilhado, mantenha o dono atual, use `chgrp` com o GID confirmado e aplique modo `0640`. Verifique a leitura com `test -r /run/secrets/mcp_api_token` no contexto padrão dos dois containers e repita após eventual recriação autorizada. Rode uma consulta fictícia para checar a integração. Para reverter, restaure o GID e o modo anotados e repita as verificações. Use apenas metadados de arquivo durante o procedimento.

## Pendências antes da exposição externa

Revalidar os recursos no Free sem o trial, consultar o Auth0 sobre a troca com `resource` divergente, revisar DNS rebinding e os hosts/origens permitidos para o futuro proxy e testar o cliente ChatGPT com o callback oficial aprovado. A configuração atual não encaminha `/mcp` nem seus metadados pelo Caddy.

Referências: [Autorização no SDK MCP](https://py.sdk.modelcontextprotocol.io/run/authorization/) · [Perfis de access token no Auth0](https://support.auth0.com/center/s/article/receive-the-client-id-claim-instead-of-the-azp-claim-in-an-auth0-access-token) · [PyJWT](https://pyjwt.readthedocs.io/en/stable/changelog.html) · [Autenticação MCP na OpenAI](https://developers.openai.com/plugins/build/auth)

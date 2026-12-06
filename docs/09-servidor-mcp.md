# 9. Servidor Model Context Protocol (MCP)

## Objetivo desta etapa

O laboratório contém uma implementação de servidor MCP em Python. O servidor foi criado para expor ferramentas que consultam a API FastAPI, mantendo o acesso ao PostgreSQL indireto: o servidor MCP não conecta diretamente ao banco.

Esta documentação descreve o código versionado no repositório. Ela não afirma que um cliente MCP externo tenha sido conectado ou que o endpoint tenha sido publicado na Internet.

## Componentes envolvidos

- `mcp_server/server.py`: inicialização do servidor MCP e definição das ferramentas.
- `mcp_server/oauth_resource.py`: validação de access tokens Auth0 na entrada HTTP.
- `mcp_server/requirements.txt`: dependências Python `mcp==2.3.0` e `PyJWT[crypto]==2.15.1`.
- `mcp_server/Dockerfile`: imagem e comando de inicialização do serviço.
- `backend/app/main.py`: endpoint interno `GET /mcp/pessoas`, protegido por token.
- `compose.yaml` e `compose.override.yaml`: definição do container MCP e montagem do segredo.
- `/home/ubuntu/.config/laboratorio-mcp/mcp/api_token`: caminho de origem do segredo na configuração da VM; o arquivo real não faz parte do repositório.

## Ferramentas MCP implementadas

### `verificar_api`

Faz uma requisição HTTP para `GET http://api:8000/health` usando a rede interna do Docker e retorna o campo `status` da resposta JSON.

A rota de saúde da API não exige sessão de usuário nem token MCP no código atual.

### `listar_pessoas`

Recebe dois argumentos:

| Argumento | Tipo | Padrão | Validação |
|---|---|---:|---|
| `limite` | inteiro | 20 | mínimo 1, máximo 100 |
| `offset` | inteiro | 0 | mínimo 0 |

A ferramenta lê o token do arquivo montado em `/run/secrets/mcp_api_token`, monta a query string e chama `GET /mcp/pessoas` com o cabeçalho `X-MCP-Token`.

A resposta contém somente `id` e `nome` das pessoas. O telefone, disponível na API de uso humano, não é retornado por essa rota MCP.

## Fluxo de uma consulta

```mermaid
sequenceDiagram
    participant Cliente as Cliente MCP
    participant Servidor as Servidor MCP
    participant API as FastAPI
    participant Banco as PostgreSQL no Supabase

    Cliente->>Servidor: chamada da ferramenta listar_pessoas
    Servidor->>Servidor: lê segredo mcp_api_token
    Servidor->>API: GET /mcp/pessoas + X-MCP-Token
    API->>API: compara token com compare_digest
    API->>Banco: SELECT id, nome com LIMIT/OFFSET
    Banco-->>API: registros
    API-->>Servidor: JSON com id e nome
    Servidor-->>Cliente: resultado da ferramenta
```

A ferramenta `verificar_api` segue um fluxo mais simples: o servidor MCP consulta diretamente `/health` na API e devolve o status.

## Proteção do endpoint interno

A API lê o token esperado do arquivo `/run/secrets/mcp_api_token`. Se o arquivo não puder ser lido ou estiver vazio, a rota responde com erro de indisponibilidade. O cabeçalho recebido é comparado com o segredo usando `hmac.compare_digest`.

O endpoint `GET /mcp/pessoas`:
- exige o cabeçalho `X-MCP-Token`;
- aceita paginação por `limite` e `offset`;
- limita `limite` ao intervalo de 1 a 100;
- consulta apenas `id` e `nome`;
- desabilita cache com `Cache-Control: no-store`;
- retorna erro genérico quando ocorre falha de banco.

O usuário da aplicação acessa o banco por meio da função `conectar()` e das permissões concedidas ao papel `app_laboratorio`.

## Transporte e execução

O código inicia o servidor com:
- transporte `streamable-http`;
- endereço de escuta `127.0.0.1` na execução direta e `0.0.0.0` dentro da imagem Docker;
- porta interna `8001`;
- `stateless_http=True`;
- `json_response=True`.

O Dockerfile utiliza Python 3.12 slim e executa o processo como usuário não privilegiado `10001:10001`. O servidor exige configuração OAuth na inicialização. Consulte o [guia do Resource Server](14-oauth-resource-server.md) para preparar o ambiente local.

## Rede e estado de exposição observado no Compose

Na configuração versionada:
- o serviço MCP está na rede padrão interna do Compose;
- não há mapeamento da porta 8001 do container MCP para a VM;
- a API é publicada em `127.0.0.1:8000`;
- o Caddy publica as portas 80 e 443;
- o Caddyfile atual encaminha as requisições para a API e responde 404 para o caminho `/internal/mcp`.

Consequentemente, o código do servidor MCP e o transporte Streamable HTTP estão implementados, mas os arquivos Compose/Caddy versionados não demonstram um endpoint MCP acessível por um cliente externo. A existência de um processo MCP no container, por si só, não comprova conexão externa ou teste bem-sucedido de cliente.

## Como reproduzir em outro ambiente

A reprodução exige, no mínimo:
1. Docker e Docker Compose instalados.
2. Configuração válida da API e conexão PostgreSQL.
3. Arquivos de segredo criados fora do Git e com permissões adequadas.
4. Variáveis de ambiente da API configuradas conforme o Compose e o código.
5. Build dos serviços e verificação dos healthchecks.
6. Testes separados da API, do processo MCP e do transporte com um cliente MCP compatível.

Não reutilize credenciais da VM original. Crie um token novo para cada instalação e mantenha-o fora do repositório.

## Testes e evidências

Os testes automatizados usam o cliente Streamable HTTP do SDK contra a aplicação ASGI em memória. Eles cobrem as duas ferramentas, os metadados OAuth e os desafios de autenticação. A verificação com um cliente MCP externo continua pendente.

Registre resultados de testes futuros nesta documentação, incluindo versão do cliente, configuração de conexão sem segredos, ferramenta executada e resultado observado.

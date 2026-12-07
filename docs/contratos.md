# Contratos HTTP, MCP e autenticação

## API web

| Método e caminho | Entrada ou autorização | Resposta de sucesso |
|---|---|---|
| GET / | Pública | Página HTML |
| GET /static/main.js | Pública | Código da interface |
| GET /health | Pública | 200, `{"status":"ok"}` |
| POST /login | JSON com `usuario` e `senha`, cabeçalho `X-Login-Request: 1` | 200, cookie de sessão, mensagem e `csrf_token` |
| GET /sessao | Cookie válido | 200, `autenticado` e `csrf_token` |
| POST /logout | Cookie e CSRF | 200, encerra sessão e remove cookie |
| GET /pessoas | Cookie, paginação opcional | 200, lista com ID, nome e telefone |
| GET /pessoas/{id} | Cookie e ID positivo | 200, pessoa |
| POST /pessoas | Cookie, CSRF, nome e telefone | 201, pessoa criada |
| PUT /pessoas/{id} | Cookie, CSRF, ID positivo, nome e telefone | 200, pessoa atualizada |
| DELETE /pessoas/{id} | Cookie, CSRF e ID positivo | 200, pessoa excluída |
| GET /mcp/pessoas | Acesso interno com `X-MCP-Token` | 200, lista de ID e nome |
| GET /mcp/contatos/busca | `X-MCP-Token`, exatamente um de nome ou telefone | 200, lista de contatos |
| POST /mcp/contatos | Credencial interna exclusiva de escrita | 201, contato criado |
| PATCH /mcp/contatos/{id} | Credencial interna exclusiva de escrita, ID e ao menos um campo | 200, contato editado |

O corpo abaixo serve tanto para cadastrar quanto para atualizar uma pessoa. O ID vem do banco na criação e do caminho na atualização.

```json
{"nome":"Pessoa de Teste","telefone":"(00) 00000-0000"}
```

Nome aceita de 1 a 150 caracteres e telefone de 1 a 30, após remoção de espaços nas pontas. Os modelos de entrada rejeitam campos extras. A interface guarda o CSRF em memória e o apresenta em `X-CSRF-Token` nas mutações após o login. O cookie `sessao` tem caminho `/`, duração de oito horas, `HttpOnly`, `Secure` e `SameSite=Strict`. O verificador de senha usa pwdlib com suporte a Argon2. O processo admite cinco tentativas de login por janela de 60 segundos, compartilhadas pelos usuários. Ao exceder o limite, responde 429 com `Retry-After`.

### Como interpretar respostas de erro

| HTTP | Significado no contrato web |
|---|---|
| 401 | Credenciais de login inválidas ou sessão ausente, expirada ou encerrada |
| 403 | Cabeçalho de login ausente ou incorreto, falha de CSRF ou credencial interna inválida |
| 404 | O ID positivo solicitado não corresponde a uma pessoa |
| 422 | Parâmetro, tamanho, campo obrigatório ou estrutura do corpo inválidos |
| 429 | Limite de tentativas atingido na janela de login |
| 503 | Falha de acesso ao banco ou à credencial interna necessária à consulta |

## Contrato das ferramentas

| Ferramenta | Argumentos | Resultado lógico |
|---|---|---|
| `verificar_api` | `{}` | `{"status":"ok"}`, obtido de `GET /health` |
| `listar_pessoas` | `{"limite":20,"offset":0}` por padrão | Lista de objetos como `{"id":1,"nome":"Pessoa de Teste"}` |
| `buscar_contatos` | Exatamente um de `nome` ou `telefone` | Até 20 contatos correspondentes, com ID, nome e telefone |
| `cadastrar_contato` | `nome` e `telefone`; exige `mcp:write` | Contato criado ou conflito |
| `editar_contato` | ID e ao menos um de `nome` ou `telefone`; exige `mcp:write` | Contato alterado ou conflito |

`limite` aceita 1 a 100. `offset` começa em zero. Para percorrer os dados, some ao deslocamento o número de itens lidos e encerre quando uma página trouxer menos itens que o limite. A ferramenta de saúde faz uma chamada à API com timeout de três segundos. A de pessoas usa dez segundos e lê o token de serviço do arquivo montado. O SQL interno já seleciona somente as duas colunas expostas.

A busca por nome procura o trecho informado sem diferenciar maiúsculas e
minúsculas. A busca por telefone mantém somente os dígitos do argumento e do
valor armazenado; ela não acrescenta nem adivinha DDI. Uma busca pode devolver
zero, um ou vários itens, e o cliente não deve escolher silenciosamente entre
vários resultados. Nome e telefone normalizados são únicos no PostgreSQL. Um
conflito responde HTTP 409 e orienta uma consulta seguida de edição por ID.

Não há ferramenta MCP de exclusão. O token interno de leitura não é aceito nas
rotas internas de escrita. Além dessa separação, cada ferramenta de mutação
verifica `mcp:write` no access token da chamada.

## UML de sequência da autorização

```mermaid
sequenceDiagram
    participant C as ChatGPT
    participant M as MCP via Caddy
    participant I as Auth0
    participant A as FastAPI
    C->>M: Acessa /mcp sem token
    M-->>C: 401 e desafio Bearer com resource_metadata
    C->>M: Lê metadados públicos do recurso
    M-->>C: Emissor, recurso e escopo
    C->>I: Autoriza com PKCE S256 e login do usuário
    I-->>C: Código no callback cadastrado
    C->>I: Troca código com code verifier
    I-->>C: Access token
    C->>M: Chama listar_pessoas com Bearer
    M->>I: Consulta JWKS quando necessário
    M->>M: Verifica assinatura, claims, cliente e escopo
    M->>A: GET /mcp/pessoas com token interno
    A-->>M: IDs e nomes
    M-->>C: Resultado da ferramenta
```

O token OAuth autoriza o transporte MCP. O cookie autoriza o navegador. A credencial compartilhada entre serviços autoriza a rota interna de pessoas. A API nunca precisa receber o JWT do usuário do ChatGPT. O SDK publica os metadados em `/.well-known/oauth-protected-resource/mcp`. O Caddy encaminha esse caminho e o caminho exato `/mcp` ao serviço MCP e devolve 404 para os caminhos internos bloqueados.

O verificador exige RS256, chave RSA de pelo menos 2048 bits, emissor canônico, audiência contendo a URL do recurso, expiração e sujeito válido. O cliente de `azp` ou `client_id` precisa constar na lista permitida. Quando ambos existem, devem coincidir. O transporte exige `mcp:read`; somente as ferramentas de mutação exigem também `mcp:write`. O cache de chaves dura até cinco minutos e limita novas buscas a uma por intervalo de 15 segundos. Uma falha de rede não estende a validade das chaves.

# Arquitetura e modelagem

## Requisitos e decisões

| Ator ou requisito | Decisão de implementação | Consequência observável |
|---|---|---|
| Operador mantém um cadastro | HTML e JavaScript servidos pelo FastAPI, sob a mesma origem | O navegador recupera a sessão ao recarregar a página |
| ChatGPT mantém uma agenda | Três ferramentas de leitura e duas mutações com escopo adicional | Busca expõe ID, nome e telefone; escrita exige `mcp:write` |
| Persistência compartilhada | A API concentra o acesso SQL ao Supabase | Cada alteração confirmada pode ser lida pelos dois clientes |
| Acesso externo | Caddy termina HTTPS e escolhe o upstream pelo caminho | API e MCP comunicam-se por nomes de serviço na rede Docker |
| Autorização delegada | Auth0 autentica o usuário e emite o access token | O servidor MCP verifica o JWT antes da operação |
| Implantação pequena | API com um worker, MCP HTTP sem estado entre chamadas | O limitador de login em memória tem escopo de processo |

A página web usa uma credencial de operador configurada por arquivo. As sessões têm validade individual, mas o modelo de dados não associa cada pessoa a um proprietário ou organização. É um cadastro compartilhado.

O frontend usa HTML, JavaScript e o CSS do Bootstrap 5.3.8 via CDN. Após autenticar, chama `GET /pessoas` com os parâmetros padrão. A tela exibe a primeira página de até 20 pessoas. A API aceita paginação explícita para clientes que precisam percorrer todo o cadastro.

## Modelo relacional

```mermaid
erDiagram
    PESSOAS {
        bigint id PK
        varchar nome
        varchar telefone
        varchar nome_normalizado UK
        varchar telefone_normalizado UK
    }
    SESSOES {
        text token_hash PK
        text csrf_token
        timestamptz expira_em
    }
```

As tabelas são independentes. O PostgreSQL gera o ID por identidade e rejeita nome ou telefone vazio após aparar espaços. O telefone é texto para preservar zeros e símbolos. A chave de sessão é o SHA-256 do token aleatório enviado no cookie. A consulta de sessão exige que a expiração seja posterior ao horário atual do banco. O logout exclui a linha correspondente. A expiração por tempo torna a sessão inválida mesmo enquanto a linha permanece armazenada.

## UML de classes do servidor MCP

```mermaid
classDiagram
    class OAuthConfig {
        issuer
        resource
        client_ids
        scope
        from_env()
        validate()
    }
    class Auth0TokenVerifier {
        verify_token(token)
        _find_key(kid)
        _fetch_keys()
    }
    class MCPServer {
        tool()
        run()
    }
    Auth0TokenVerifier --> OAuthConfig : consulta
    MCPServer --> Auth0TokenVerifier : delega validacao
```

A função de composição `create_server` liga configuração, verificador e ferramentas. A injeção de um verificador e de um transporte HTTP permite testar rotação de chaves, falhas do provedor e chamadas às ferramentas com dependências simuladas.

## Escrita pelo navegador

```mermaid
sequenceDiagram
    actor O as Operador
    participant W as Navegador
    participant A as FastAPI
    participant B as PostgreSQL
    O->>W: Preenche nome e telefone
    W->>A: POST /pessoas com cookie e CSRF
    A->>B: Busca sessão pelo hash e verifica expiração
    B-->>A: Token CSRF esperado
    A->>A: Confere CSRF e dados da requisição
    A->>B: INSERT com parâmetros e RETURNING
    B-->>A: ID, nome e telefone
    A-->>W: HTTP 201 e registro criado
```

A API abre conexões com timeout de cinco segundos. Os blocos de contexto do Psycopg delimitam transações e liberam a conexão. As listagens ordenam por ID antes de aplicar limite e deslocamento. Em um cadastro alterado entre requisições, páginas por deslocamento podem mudar de composição.
A agenda conserva nome e telefone como informados e mantém colunas
normalizadas para garantir unicidade também sob cadastros simultâneos. O nome
normalizado usa caixa minúscula; o telefone normalizado contém somente dígitos,
sem inferir DDI. A migração recusa duplicatas preexistentes em vez de apagar,
mesclar ou escolher registros.

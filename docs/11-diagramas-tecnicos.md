# 11. Diagramas técnicos

Os diagramas abaixo foram elaborados a partir dos arquivos versionados do projeto. Eles representam a arquitetura lógica e os fluxos descritos no código; não substituem uma captura de configuração ativa da VM.

## 1. Arquitetura de implantação

```mermaid
flowchart TB
    Browser[ navegador / usuário ]
    Internet[Internet]
    subgraph OCI["Oracle Cloud - VM Ubuntu 24.04"]
      subgraph Docker["Rede Docker do projeto"]
        Caddy["Caddy<br/>HTTP 80 / HTTPS 443"]
        API["FastAPI<br/>porta 8000"]
        MCP["Servidor MCP<br/>porta interna 8001"]
      end
      Secrets["Arquivos de segredo<br/>fora do Git"]
    end
    Supabase[(PostgreSQL gerenciado<br/>Supabase)]

    Browser --> Internet --> Caddy
    Caddy --> API
    MCP --> API
    API --> Supabase
    Secrets -.montagem Docker secrets.-> API
    Secrets -.montagem Docker secrets.-> MCP
```

### Observações

- A porta 8000 da API é publicada em loopback na VM, conforme o Compose versionado.
- Caddy recebe tráfego nas portas 80 e 443.
- MCP escuta na porta 8001 dentro do container, mas o Compose não publica essa porta no host.
- A API conecta ao PostgreSQL gerenciado no Supabase.
- Os segredos são montados a partir de arquivos externos ao repositório.

## 2. Fluxo de autenticação da interface

```mermaid
sequenceDiagram
    actor Usuario
    participant Browser as Navegador
    participant API as FastAPI
    participant Auth as auth.py
    participant DB as PostgreSQL

    Usuario->>Browser: informa usuário e senha
    Browser->>API: POST /login + X-Login-Request
    API->>Auth: verificar credenciais
    Auth->>Auth: verifica hash da senha
    Auth-->>API: credenciais válidas
    API->>Auth: criar_sessao()
    Auth->>Auth: gera token de sessão e CSRF
    Auth->>DB: grava hash da sessão, CSRF e expiração
    DB-->>Auth: confirmação
    Auth-->>API: tokens
    API-->>Browser: cookie HttpOnly/Secure + token CSRF
    Browser-->>Usuario: área autenticada

    Browser->>API: operação protegida com cookie
    API->>Auth: exigir_sessao()
    Auth->>DB: consulta hash e validade
    DB-->>Auth: sessão válida
    Auth-->>API: validação
    API-->>Browser: resposta da operação
```

Para métodos que alteram dados, o navegador também envia o cabeçalho X-CSRF-Token. O cookie de sessão é configurado como HttpOnly, Secure e SameSite Strict, com duração de oito horas.

## 3. Fluxo da integração MCP

```mermaid
sequenceDiagram
    participant Client as Cliente MCP compatível
    participant MCP as Servidor MCP
    participant API as FastAPI
    participant DB as PostgreSQL

    Client->>MCP: chamada listar_pessoas(limite, offset)
    MCP->>MCP: lê /run/secrets/mcp_api_token
    MCP->>API: GET /mcp/pessoas + X-MCP-Token
    API->>API: compara token com compare_digest
    API->>DB: SELECT id, nome LIMIT/OFFSET
    DB-->>API: registros
    API-->>MCP: JSON
    MCP-->>Client: resultado da ferramenta
```

O diagrama representa o fluxo implementado nos arquivos. A configuração versionada não publica a porta 8001 para acesso externo; o diagrama não significa que um cliente externo tenha sido conectado no ambiente original.

## 4. Modelo lógico simplificado do banco

```mermaid
erDiagram
    PESSOAS {
        bigint id PK
        varchar nome
        varchar telefone
    }
    SESSOES {
        text token_hash PK
        text csrf_token
        timestamptz expira_em
    }
```

As tabelas não possuem relacionamento por chave estrangeira no esquema versionado. A tabela pessoas armazena os registros de pessoas. A tabela sessoes armazena o hash do token de sessão, o token CSRF e a expiração.

## 5. Ciclo de publicação

```mermaid
flowchart LR
    A[Alteração local] --> B[git status]
    B --> C[Revisão de diff e arquivos]
    C --> D[Commit]
    D --> E[Push para GitHub]
    E --> F[Revisão no repositório público]
```

Antes de cada publicação, revisar arquivos staged, segredos, dumps, logs e dados pessoais. O .gitignore reduz o risco de inclusão acidental, mas não substitui auditoria do conteúdo e do histórico.

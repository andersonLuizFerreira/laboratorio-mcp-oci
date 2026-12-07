# Laboratório MCP OCI

**Anderson Luiz Ferreira · Engenharia de Software**

Uma mesma base de pessoas fictícias atende dois clientes com permissões diferentes. No navegador, o operador cadastra, consulta, edita e exclui pessoas. No ChatGPT, o conector **Laboratório MCP WEB** consulta a saúde da API, preserva a listagem resumida e permite buscar contatos. Cadastro e edição explícita por ID exigem consentimento adicional para `mcp:write`; não existe ferramenta MCP de exclusão.

```mermaid
flowchart TD
    Web[Navegador] -->|HTTPS| Caddy
    Chat[ChatGPT] -->|OAuth e Streamable HTTP| Caddy
    Chat -->|Login e consentimento| Auth0
    subgraph OCI[VM Ubuntu na Oracle Cloud]
        Caddy -->|Interface e REST| API[FastAPI]
        Caddy -->|/mcp e metadados| MCP[Servidor MCP]
        MCP -->|HTTP interno| API
    end
    MCP -->|Chaves públicas| Auth0
    API -->|SQL com TLS| DB[(PostgreSQL no Supabase)]
```

## Como explorar o projeto

Para estudar o desenho do sistema, acompanhe o caminho de uma leitura no diagrama e compare com a escrita de uma pessoa no capítulo de arquitetura. Para executar uma cópia, comece pela implantação e termine com o teste de leitura cruzada. Esse teste confirma que o registro criado no navegador chega ao ChatGPT com os campos previstos pelo contrato MCP.

## Leitura do manual

| Para entender ou executar | Capítulo |
|---|---|
| Atores, limites, decisões e modelo de dados | [Arquitetura e modelagem](docs/arquitetura.md) |
| HTTP, sessão, ferramentas e fluxo OAuth | [Contratos e segurança](docs/contratos.md) |
| Reproduzir o projeto em uma VM própria | [Implantação passo a passo](docs/implantacao.md) |
| Configurar o ChatGPT, testar e diagnosticar | [Integração e operação](docs/operacao.md) |

## Percurso pelo código

Comece em [main.js](backend/frontend/main.js). A submissão do formulário escolhe entre criação e edição com base no ID em edição. Siga a chamada até [main.py](backend/app/main.py), onde o FastAPI valida a entrada, exige a sessão e executa SQL parametrizado. [db.py](backend/app/db.py) abre a conexão com o PostgreSQL. O caminho do ChatGPT começa em [server.py](mcp_server/server.py), usa o [verificador de access tokens](mcp_server/oauth_resource.py) e chega à mesma API por uma rota interna com um modelo de resposta reduzido.

## Resultado verificável

As evidências da revisão base para `verificar_api` e `listar_pessoas` permanecem documentadas. A agenda com busca e escrita ainda requer execução independente da suíte, PostgreSQL de teste e homologação pelo ChatGPT antes de qualquer integração à `main` ou implantação. Consulte [STATUS.md](STATUS.md) e o [roteiro de aceitação](docs/operacao.md).

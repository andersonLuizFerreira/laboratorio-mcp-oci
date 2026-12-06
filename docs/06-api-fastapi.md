# 6. API FastAPI

## Objetivo

A API foi criada para disponibilizar operações HTTP sobre os dados do laboratório e servir como base de estudo para integrações posteriores.

## Endpoints registrados

| Método | Rota | Finalidade |
|---|---|---|
| GET | `/health` | Verificação de saúde da API |
| GET | `/pessoas` | Listagem paginada |
| POST | `/pessoas` | Cadastro de pessoa |
| GET | `/pessoas/{id}` | Consulta por identificador |

A listagem utilizava parâmetros de paginação `limit` e `offset`.

## Execução

A aplicação era executada em container Docker e recebia configurações por variáveis de ambiente. O Caddy fazia o encaminhamento das requisições externas para a API.

Os detalhes de inicialização, dependências, estrutura dos módulos e autenticação devem ser documentados após recuperar e revisar os arquivos Python reais.

## Segurança

O histórico do laboratório inclui estudo de autenticação por sessão/cookie e planejamento de uma rota de acesso para integrações automatizadas. Não se deve presumir que uma autenticação específica esteja implementada sem verificar o código.

Para uma integração futura, considerar:
- autenticação própria para serviços;
- tokens com escopo e validade definidos;
- usuário de banco com privilégios mínimos;
- validação de entrada;
- limites de requisição e logs sem segredos;
- separação entre autenticação de usuários e autenticação máquina-a-máquina.

# 1. Visão geral

## Contexto

O Laboratório MCP OCI foi criado como ambiente de aprendizado para compreender, na prática, os componentes necessários para hospedar serviços web em uma máquina virtual na nuvem e preparar uma API para futuras integrações com MCP.

O foco foi aprender a administrar a infraestrutura e entender a relação entre sistema operacional, containers, aplicação, proxy reverso e banco de dados.

## Objetivos de aprendizagem

1. Criar e acessar uma VM Linux na Oracle Cloud Infrastructure.
2. Administrar o Ubuntu por SSH e terminal.
3. Instalar e operar Docker e Docker Compose.
4. Executar uma API Python com FastAPI em container.
5. Publicar o acesso HTTP/HTTPS por meio do Caddy.
6. Configurar uma conexão segura com PostgreSQL.
7. Migrar o banco local para o Supabase.
8. Versionar código e configurações com Git.
9. Documentar decisões, incidentes e procedimentos de manutenção.

## Escopo efetivamente registrado

- VM Oracle Cloud com Ubuntu Server 24.04.
- Docker Compose para os serviços de aplicação e proxy.
- API FastAPI com endpoints de saúde e consulta/cadastro de pessoas.
- PostgreSQL inicialmente em container local.
- Migração do banco para Supabase usando ferramentas PostgreSQL.
- Desativação do container local de PostgreSQL após validação da migração.
- Caddy como proxy reverso.

## Fora do escopo concluído

O repositório contém uma implementação Python de servidor MCP com transporte Streamable HTTP, com as ferramentas `verificar_api` e `listar_pessoas`. A ferramenta de consulta utiliza uma rota FastAPI protegida por token. A configuração Compose versionada não publica a porta MCP para clientes externos; por isso, a implementação do código não deve ser confundida com comprovação de conexão externa ou teste integrado bem-sucedido. Consulte [Servidor MCP](09-servidor-mcp.md).

## Natureza do repositório

Este repositório preserva o aprendizado e os artefatos sanitizados. Não é um ambiente de produção e não deve conter dados reais de clientes ou credenciais.

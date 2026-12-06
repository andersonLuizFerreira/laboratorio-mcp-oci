# Laboratório MCP OCI

Laboratório prático de estudos sobre infraestrutura em nuvem e preparação de serviços para integração com o **Model Context Protocol (MCP)**.

O projeto registra a implantação e a evolução de um ambiente próprio na Oracle Cloud Infrastructure (OCI), utilizando Linux, Docker Compose, FastAPI, Caddy e PostgreSQL gerenciado pelo Supabase.

> **Estado do projeto:** laboratório preservado como portfólio técnico. O repositório contém uma implementação Python de servidor MCP com transporte Streamable HTTP, duas ferramentas e uma rota FastAPI interna protegida por token. A configuração versionada não publica a porta MCP para clientes externos; portanto, não se afirma que uma conexão externa tenha sido concluída.

## Objetivos

- Provisionar e administrar uma máquina virtual Linux na Oracle Cloud.
- Aprender a empacotar e executar serviços com Docker e Docker Compose.
- Publicar uma API Python com FastAPI.
- Configurar um proxy reverso com Caddy e HTTPS.
- Migrar o banco PostgreSQL local para o Supabase.
- Aplicar princípios de segurança, isolamento de serviços e controle de acesso.
- Documentar decisões técnicas, comandos, configurações e lições aprendidas.
- Preparar a base conceitual para estudos posteriores com MCP.

## Tecnologias e serviços

| Tecnologia | Utilização no laboratório |
|---|---|
| Oracle Cloud Infrastructure | Hospedagem da máquina virtual |
| Ubuntu Server 24.04 | Sistema operacional |
| Docker / Docker Compose | Empacotamento e orquestração dos serviços |
| Python / FastAPI | API HTTP |
| Caddy | Proxy reverso e terminação HTTPS |
| PostgreSQL | Banco de dados relacional |
| Supabase | PostgreSQL gerenciado utilizado após a migração |
| Git / GitHub | Versionamento e documentação |

## Arquitetura em alto nível

Na etapa final registrada, a VM hospedava a API FastAPI em container Docker e o Caddy atuava como proxy reverso. O banco PostgreSQL, inicialmente executado em container local, foi migrado para o Supabase. O container local do banco foi desativado para liberar recursos da VM.

A configuração exata de portas, domínios, variáveis de ambiente e serviços deve ser consultada nos exemplos sanitizados e nos documentos deste repositório. Nenhuma credencial real deve ser publicada.

## Estrutura da documentação

- [Visão geral e escopo](docs/01-visao-geral.md)
- [Arquitetura](docs/02-arquitetura.md)
- [Infraestrutura OCI e Ubuntu](docs/03-infraestrutura-oci.md)
- [Docker e Docker Compose](docs/04-docker.md)
- [PostgreSQL e migração para Supabase](docs/05-postgresql-supabase.md)
- [API FastAPI](docs/06-api-fastapi.md)
- [Segurança e publicação](docs/07-seguranca.md)
- [Encerramento do laboratório](docs/08-encerramento.md)
- [Servidor MCP e integração com a API](docs/09-servidor-mcp.md)
- [Resource Server MCP com Auth0: configuração, testes e rollback](docs/14-oauth-resource-server.md)
- [Implementação dos arquivos da aplicação](docs/10-implementacao-dos-arquivos.md)
- [Diagramas técnicos](docs/11-diagramas-tecnicos.md)
- [Guia de reprodução](docs/12-guia-de-reproducao.md)
- [Auditoria de segurança](docs/13-auditoria-de-seguranca.md)

## Segurança

Este repositório é público. Não publique:
- arquivos `.env` reais;
- senhas, tokens, chaves privadas ou certificados;
- strings de conexão com credenciais;
- dumps de banco com dados pessoais;
- endereços ou informações operacionais que não sejam necessárias à reprodução do estudo.

Use arquivos de exemplo, como `.env.example`, com valores fictícios e instruções para configurar os segredos localmente.

## Reprodução

Os documentos descrevem a arquitetura e as etapas realizadas. Os arquivos de implantação só serão publicados depois de comparados com a versão efetivamente utilizada no ambiente e revisados para remover informações sensíveis.

## Status

O código do servidor MCP está presente em `mcp_server/server.py`. Consulte [Servidor MCP e integração com a API](docs/09-servidor-mcp.md) para entender as ferramentas implementadas, a autenticação interna e a limitação de exposição de rede observada na configuração versionada.

Este repositório é um registro técnico e educacional. Ele não representa um serviço atualmente em produção nem oferece garantias de implantação sem adaptação ao ambiente de quem o utilizar.

## Autor

**Anderson Luiz Ferreira**

Projeto de estudo independente — Oracle Cloud, infraestrutura Linux, containers, APIs e fundamentos de integração MCP.

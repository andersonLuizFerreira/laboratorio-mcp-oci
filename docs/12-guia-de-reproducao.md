# 12. Guia de reprodução do laboratório

## Aviso

Este guia é uma referência para reconstruir o ambiente em uma instalação nova. Os arquivos versionados refletem a configuração histórica da VM original e não constituem um instalador pronto para qualquer provedor.

Não reutilize os segredos, domínio ou caminhos absolutos da VM original. Gere credenciais novas para cada instalação.

## 1. Pré-requisitos

- Máquina Linux ou VM compatível com Docker.
- Docker Engine e plugin Docker Compose.
- Git.
- Acesso a uma instância PostgreSQL gerenciada ou local.
- Domínio e DNS apontados para a máquina, caso queira reproduzir o acesso HTTPS público.
- Conhecimento básico de shell, variáveis de ambiente e redes.

## 2. Obter o código

```bash
git clone https://github.com/AndersonLuizFerreira/laboratorio-mcp-oci.git
cd laboratorio-mcp-oci
```

## 3. Preparar a configuração local

A aplicação espera as seguintes configurações, distribuídas entre variáveis de ambiente e arquivos de segredo:

| Variável / arquivo | Uso |
|---|---|
| DB_HOST | Host PostgreSQL |
| DB_PORT | Porta PostgreSQL |
| DB_NAME | Nome do banco |
| DB_USER | Usuário da aplicação |
| DB_PASSWORD_FILE | Caminho do arquivo com senha do banco |
| AUTH_CREDENTIALS_FILE | Caminho do arquivo JSON com usuário e hash de senha |
| /run/secrets/mcp_api_token | Token compartilhado entre servidor MCP e API |

O Compose versionado define alguns caminhos de arquivos e variáveis no override. Revise o arquivo antes de executar e substitua caminhos absolutos específicos da VM original por caminhos válidos na nova instalação.

Crie localmente os arquivos de segredo exigidos pelo Compose. Não adicione esses arquivos ao Git. O arquivo de credenciais de autenticação deve conter os campos esperados pelo código: usuario e senha_hash. Gere um hash compatível com pwdlib/Argon2; não armazene senha em texto puro.

Gere um token MCP aleatório e forneça exatamente o mesmo valor à API e ao servidor MCP por meio do mecanismo de secrets. Não inclua o token em variáveis versionadas, commits ou logs.

## 4. Preparar o banco

Crie o banco PostgreSQL e um usuário de aplicação com privilégios mínimos. Os scripts SQL em database/migrations registram a preparação do papel app_laboratorio e das tabelas sessoes e pessoas.

Leia database/migrations/README.md antes de executar qualquer SQL. Os scripts não são automaticamente executados pelo Compose e não são idempotentes para uma instalação já populada. Aplique cada migração uma única vez e na ordem documentada, depois de verificar o estado do banco.

Configure a conexão TLS conforme o provedor PostgreSQL e as credenciais emitidas para a nova instalação.

## 5. Revisar domínio e proxy

Edite caddy/Caddyfile e substitua o domínio da instalação original pelo domínio que você controla. Configure DNS e regras de rede para permitir HTTP e HTTPS até a VM.

O Caddyfile encaminha requisições para o serviço api na rede Docker. O caminho /internal/mcp responde 404 na configuração atual; não interprete essa regra como publicação do servidor MCP.

## 6. Validar a configuração Compose

Antes de iniciar containers, revise os serviços, volumes, portas, caminhos de secrets e variáveis. Valide a sintaxe e a interpolação:

```bash
docker compose config --quiet
```

Se a validação falhar, corrija a configuração local antes de prosseguir. Evite publicar a saída completa de docker compose config se ela revelar caminhos ou parâmetros operacionais que você deseja manter privados.

## 7. Construir e iniciar

Depois de revisar a configuração e criar todos os secrets:

```bash
docker compose build
docker compose up -d
docker compose ps
```

Acompanhe os logs de cada serviço separadamente:

```bash
docker compose logs --tail=100 api
docker compose logs --tail=100 mcp
docker compose logs --tail=100 caddy
```

Os comandos acima são um roteiro de referência; não foram executados em uma instalação limpa como parte desta documentação.

## 8. Verificações funcionais

Verifique separadamente:

1. API: endpoint /health responde com status ok.
2. Interface: página inicial abre e o login funciona.
3. Sessão: cookie seguro é criado e operações de alteração exigem CSRF.
4. Banco: CRUD de pessoas funciona com o usuário de aplicação.
5. Rota MCP interna: chamada sem token é recusada; chamada com token válido retorna apenas id e nome.
6. Servidor MCP: processo inicia e registra as ferramentas.
7. Cliente MCP: só declare integração externa funcional depois de testar a conexão real com um cliente compatível e executar as ferramentas.

Na configuração versionada, a porta 8001 do MCP não está publicada no host. Para uma conexão externa, será necessário projetar e revisar conscientemente uma forma de exposição segura, autenticação e roteamento. Não basta abrir a porta indiscriminadamente.

## 9. Encerramento e limpeza

Para parar os serviços:

```bash
docker compose down
```

Não acrescente -v sem identificar os volumes e confirmar que os dados podem ser descartados. A remoção de volumes pode apagar dados persistentes.

## Estado de validação

Este documento descreve um procedimento de reprodução derivado dos arquivos versionados. Não há neste repositório evidência de que todos os passos tenham sido executados com sucesso em uma VM nova e independente. Atualize esta seção somente após realizar uma instalação limpa e registrar os resultados.

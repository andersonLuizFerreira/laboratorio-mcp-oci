# 10. Implementação dos arquivos da aplicação

Este documento explica a responsabilidade dos principais arquivos versionados e as decisões de implementação observáveis no código. A descrição se limita ao conteúdo do repositório; não presume testes ou comportamentos que não estejam demonstrados pelos arquivos.

## 1. Backend FastAPI

### backend/app/main.py

É o ponto de entrada da aplicação FastAPI. O arquivo reúne os modelos Pydantic, as rotas HTTP, as dependências de autenticação e as operações de acesso aos dados.

Responsabilidades principais:
- Instanciar FastAPI com o título "Laboratório MCP".
- Servir a página HTML inicial e os arquivos estáticos.
- Validar os dados de entrada com modelos Pydantic.
- Implementar login, consulta de sessão e logout.
- Expor operações CRUD de pessoas protegidas por sessão.
- Expor uma rota de consulta reduzida para o servidor MCP, protegida por token próprio.

#### Modelos de dados

- Pessoa: resposta com id, nome e telefone.
- PessoaEntrada: entrada para cadastro e edição; remove espaços externos, proíbe campos extras e valida limites de tamanho.
- LoginEntrada: usuário e senha com limites de tamanho e proibição de campos extras.
- PessoaResumoMCP: resposta reduzida da integração MCP, contendo somente id e nome.

#### Rotas observadas

| Método | Rota | Proteção | Finalidade |
|---|---|---|---|
| GET | / | Sem sessão | Entrega a página inicial |
| GET | /health | Sem sessão | Verificação de saúde |
| POST | /login | Cabeçalho X-Login-Request: 1 | Valida credenciais e cria sessão |
| GET | /sessao | Cookie de sessão | Verifica sessão e devolve token CSRF |
| POST | /logout | Sessão e CSRF | Encerra a sessão |
| GET | /pessoas | Sessão | Lista pessoas |
| POST | /pessoas | Sessão e CSRF | Cadastra pessoa |
| GET | /pessoas/{pessoa_id} | Sessão | Consulta pessoa por ID |
| PUT | /pessoas/{pessoa_id} | Sessão e CSRF | Atualiza pessoa |
| DELETE | /pessoas/{pessoa_id} | Sessão e CSRF | Exclui pessoa |
| GET | /mcp/pessoas | Token X-MCP-Token | Consulta reduzida para o MCP |

As rotas de pessoas usam paginação por limite e offset. A consulta MCP retorna apenas identificador e nome. As operações SQL utilizam parâmetros, evitando concatenar diretamente valores recebidos do usuário nas instruções SQL.

Falhas de banco são registradas no log e respondidas com mensagens genéricas e status de indisponibilidade, sem devolver detalhes internos do driver ao cliente.

### backend/app/auth.py

Centraliza a autenticação baseada em sessão.

O usuário e o hash da senha são lidos de um arquivo JSON indicado por AUTH_CREDENTIALS_FILE. A senha é verificada com pwdlib e o verificador recomendado pela biblioteca.

Na criação da sessão:
1. Gera um token de sessão aleatório.
2. Gera um token CSRF independente.
3. Calcula o SHA-256 do token de sessão.
4. Armazena o hash, o CSRF e a expiração na tabela public.sessoes.
5. Devolve os tokens para que a API configure o cookie e a proteção CSRF.

A verificação da sessão consulta o hash no banco e confere a validade temporal. Para métodos que alteram dados, exige o cabeçalho X-CSRF-Token.

O controle de tentativas de login mantém uma janela em memória do processo: até cinco tentativas por janela de 60 segundos. Por ser memória local do processo, esse mecanismo não representa um limitador distribuído entre várias instâncias.

### backend/app/db.py

Concentra a abertura de conexões PostgreSQL. Lê a senha do caminho indicado por DB_PASSWORD_FILE e obtém host, porta, banco e usuário das variáveis de ambiente.

A conexão define timeout e nome de aplicação. O arquivo não contém credenciais fixas.

## 2. Interface web

### backend/frontend/main.html

Define a estrutura da interface em português:
- formulário de login;
- área de cadastro e consulta de pessoas;
- campos de nome e telefone;
- botões de cadastrar, editar, cancelar edição, excluir, carregar e sair;
- mensagens de estado para o usuário.

Utiliza Bootstrap 5.3.8 por CDN e carrega /static/main.js.

### backend/frontend/main.js

Controla a interação da página com a API usando fetch.

Responsabilidades observadas:
- enviar login e receber o token CSRF;
- recuperar uma sessão existente ao carregar a página;
- listar registros;
- alternar entre cadastro e edição;
- excluir registros mediante confirmação;
- enviar o token CSRF nas operações de alteração;
- encerrar sessão;
- retornar à tela de login quando a API responde 401.

Os elementos da lista são criados com APIs DOM, e os nomes são inseridos por textContent, não por interpolação em HTML.

## 3. Dependências e imagens Docker

### backend/requirements.txt e backend/requirements.lock

O arquivo de requisitos gerais declara FastAPI, Uvicorn, Psycopg e pwdlib com Argon2. O arquivo lock registra versões específicas das dependências utilizadas na construção da imagem.

### backend/Dockerfile

- Parte da imagem python:3.12-slim-bookworm.
- Define variáveis para evitar arquivos bytecode e manter logs sem buffer.
- Define /app como diretório de trabalho.
- Instala dependências a partir do lock.
- Cria o usuário sem privilégios appuser, UID 10001.
- Copia aplicação e frontend.
- Executa Uvicorn como usuário não privilegiado, escutando na porta 8000 do container.

### backend/.dockerignore

Evita enviar para o contexto de build arquivos temporários, ambiente virtual, diretório Git, .env e diretório de segredos.

### mcp_server/requirements.txt e mcp_server/Dockerfile

A imagem MCP utiliza Python 3.12 slim, instala mcp==2.3.0, copia o servidor e executa o processo como UID/GID 10001. O comando inicia server.py.

## 4. Docker Compose

### compose.yaml

Define o serviço MCP, seu build a partir de ./mcp_server, política de reinício e limite de memória.

### compose.override.yaml

Complementa a configuração:
- define build e execução da API;
- publica a API apenas em 127.0.0.1:8000 na VM;
- injeta caminhos de arquivos de segredo na API;
- monta os segredos necessários;
- define healthcheck da API;
- limita memória e tamanho dos logs;
- define o Caddy com portas públicas 80 e 443;
- monta configuração Caddy como somente leitura e volumes persistentes para dados/configuração;
- monta o token no serviço MCP.

O Compose versionado contém um caminho absoluto para o arquivo de token MCP na VM original. Esse caminho é específico daquela instalação e precisa ser substituído por um caminho local apropriado em outra máquina.

A configuração final versionada não mapeia a porta 8001 do MCP para a VM. Consulte o documento de arquitetura MCP antes de tentar conectar um cliente externo.

## 5. Caddy

### caddy/Caddyfile

Define o domínio utilizado no laboratório. O Caddy responde 404 para o caminho reservado /internal/mcp e encaminha as demais requisições para a API FastAPI na rede Docker.

A configuração do domínio é um dado operacional da instalação original. Para uma reprodução pública, substitua-o por um domínio próprio.

## 6. Migrações SQL

Os arquivos em database/migrations/ registram a criação do usuário da aplicação, da tabela de sessões e da tabela de pessoas.

- 000_criar_usuario.sql: cria o papel app_laboratorio sem privilégios administrativos e concede conexão ao banco e uso do schema.
- 001_criar_sessoes.sql: cria a tabela de sessões e concede SELECT, INSERT e DELETE.
- 002_criar_pessoas.sql: cria a tabela de pessoas, chave primária, restrições de campos não vazios e permissões CRUD, além do uso da sequência.

As migrações são manuais e devem ser executadas em ordem, uma única vez em uma instalação nova. O README de migrações registra que as estruturas já existiam no banco do laboratório. Há comandos históricos nesse README que mencionam um serviço Compose db; a configuração final versionada já não define esse serviço como banco ativo, pois o PostgreSQL foi migrado para Supabase. Portanto, esses comandos históricos não devem ser copiados sem adaptação.

## 7. Arquivos locais que não fazem parte do portfólio

O ambiente original utiliza arquivos externos ao Git, incluindo .env e arquivos no diretório secrets/. O Compose também referencia um token armazenado fora da pasta do projeto. Esses arquivos não devem ser recriados com os valores originais nem enviados ao repositório.

## 8. Limites desta documentação

Este documento descreve o conteúdo dos arquivos atualmente versionados. Não substitui testes automatizados, revisão de segurança, validação de configuração Compose ou um procedimento completo de instalação em ambiente limpo.

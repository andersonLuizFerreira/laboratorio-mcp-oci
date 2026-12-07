# Implantação em uma VM própria

O procedimento usa Bash em Ubuntu, Docker Engine com Compose v2, Git, OpenSSL, cliente psql, um domínio sob seu controle, um projeto Supabase e um tenant Auth0. Execute-o em uma VM de estudo e banco dedicados. Os exemplos usam arquivos locais privados para os valores específicos do ambiente.

## 1. Rede e código

Execute os comandos no diretório do projeto, salvo indicação em contrário. Antes de prosseguir, confirme que seu usuário consegue executar `docker info` e que o cliente `psql` está disponível.

Na OCI, crie uma VM Ubuntu em sub-rede com IP público e rota para um Internet Gateway. Permita TCP 80 e 443 nas regras de entrada da OCI e do firewall do host. Restrinja SSH à sua origem administrativa. Aponte o registro DNS do seu domínio ao IP público. A VM precisa alcançar o pooler do Supabase, o emissor Auth0 e os serviços de emissão de certificados por suas portas correspondentes.

```bash
git clone --branch main https://github.com/andersonLuizFerreira/laboratorio-mcp-oci.git
cd laboratorio-mcp-oci
docker compose version
umask 077
mkdir -p secrets
```

Substitua o domínio da primeira linha de [caddy/Caddyfile](../caddy/Caddyfile) pelo seu. Preserve os caminhos dos matchers e os nomes de upstream. Caddy usa os volumes `caddy_data` e `caddy_config` e gerencia o certificado HTTPS.

## 2. Preparar PostgreSQL no Supabase

No painel de conexão do projeto, obtenha o host, a porta, o nome do banco, o formato de usuário do **session pooler** e o certificado da autoridade certificadora. Salve o certificado em `secrets/supabase-ca.crt`. No mesmo shell, defina os parâmetros da conexão administrativa usando os dados do painel. A senha entra pelo prompt do psql.

```bash
export PGHOST='host-do-pooler' PGPORT='5432' PGDATABASE='postgres'
export PGUSER='postgres.referencia-do-projeto'
export PGSSLMODE=verify-full PGSSLROOTCERT="$PWD/secrets/supabase-ca.crt"
psql -W -c 'SELECT current_database(), current_user'
```

O primeiro SQL concede `CONNECT` ao banco chamado `laboratorio`. Para um projeto cujo banco é `postgres`, gere a cópia ajustada abaixo. Use apenas em banco novo, com uma conta autorizada a criar papéis e tabelas. Cada script tem a própria transação. Em caso de erro, identifique o último script confirmado antes de retomar.

```bash
sed 's/ON DATABASE laboratorio/ON DATABASE postgres/' \
  database/migrations/000_criar_usuario.sql > secrets/000-role.sql
psql -W -v ON_ERROR_STOP=1 -f secrets/000-role.sql
psql -W -v ON_ERROR_STOP=1 -f database/migrations/001_criar_sessoes.sql
psql -W -v ON_ERROR_STOP=1 -f database/migrations/002_criar_pessoas.sql
psql -W -v ON_ERROR_STOP=1 -f database/migrations/003_agenda_unicidade.sql
psql -W -c '\password app_laboratorio'
```

Guarde a senha atribuída a `app_laboratorio` em `secrets/app_password`. Defina no Compose o usuário do pooler correspondente a esse papel, normalmente `app_laboratorio.referencia-do-projeto`. A API precisa de USAGE no schema e na sequência de pessoas, CRUD em pessoas e SELECT, INSERT e DELETE em sessões. Se a Data API do Supabase estiver ativa, revise separadamente as permissões de `anon` e `authenticated` sobre essas tabelas. O projeto usa a conexão PostgreSQL do papel de aplicação.

## 3. Configurar o Auth0

1. Crie uma API no tenant, com identificador igual à URL externa completa, por exemplo `https://lab.exemplo.org/mcp`. Escolha assinatura RS256 e defina as permissões `mcp:read` e `mcp:write`.
2. Configure o perfil de compatibilidade do parâmetro OAuth `resource` para que esse identificador selecione a API. O access token precisa conter a URL em `aud` e a permissão em `scope`.
3. Crie uma aplicação pública do tipo **Native**, com Authorization Code, PKCE S256 e método de autenticação no token endpoint `none`. Autorize o cliente a solicitar acesso delegado à API e habilite a conexão de usuários que contém sua conta de teste.
4. Cadastre em **Allowed Callback URLs** a URI exata informada pelo ChatGPT durante a configuração do conector. Preserve esquema, domínio e caminho.
5. Anote o emissor HTTPS com barra final e o Client ID público. Configure-os no arquivo `.env` da etapa 5.

## 4. Preparar credenciais de execução

Execute a partir da raiz do clone. Os dois serviços Python usam UID 10001. A API lê o JSON com usuário e hash ao iniciar. Os dois serviços leem o mesmo segredo interno quando a ferramenta de pessoas é chamada. Os arquivos privados montados devem ser legíveis por esse UID dentro dos containers. Para Docker convencional em Linux, os comandos abaixo atribuem leitura ao grupo 10001. Em instalações com mapeamento de usuários, ajuste para o grupo efetivamente mapeado.

```bash
read -rsp 'Senha do papel app_laboratorio: ' db_pass; echo
printf '%s' "$db_pass" > secrets/app_password
unset db_pass
openssl rand -hex 32 > secrets/mcp_api_token
openssl rand -hex 32 > secrets/mcp_api_write_token
docker build -t laboratorio-api-setup ./backend
docker run --rm -it --user "$(id -u):$(id -g)" \
  -v "$PWD/secrets:/config" laboratorio-api-setup \
  python -c 'import getpass,json; from pathlib import Path; from pwdlib import PasswordHash; u=input("Usuário web: "); p=getpass.getpass("Senha web: "); assert u and p; Path("/config/auth_credentials").write_text(json.dumps({"usuario":u,"senha_hash":PasswordHash.recommended().hash(p)}))'
sudo chgrp 10001 secrets/{app_password,auth_credentials,mcp_api_token,mcp_api_write_token,supabase-ca.crt}
chmod 0640 secrets/{app_password,auth_credentials,mcp_api_token,mcp_api_write_token,supabase-ca.crt}
```

## 5. Completar a configuração do Compose

A base define o serviço MCP. O override do repositório define a API, o proxy e as montagens. O exemplo OAuth injeta as configurações do emissor. Para completar o conjunto em uma instalação própria, crie **`secrets/ambiente.yaml`** com este conteúdo. Os caminhos relativos do projeto Compose são resolvidos a partir do primeiro arquivo da lista.

```yaml
services:
  api:
    environment:
      DB_HOST: ${LAB_DB_HOST:?informe o host do pooler}
      DB_PORT: ${LAB_DB_PORT:-5432}
      DB_NAME: ${LAB_DB_NAME:-postgres}
      DB_USER: ${LAB_DB_USER:?informe o usuario do pooler}
      PGSSLMODE: verify-full
      PGSSLROOTCERT: /run/secrets/supabase_ca
    secrets:
      - supabase_ca

secrets:
  app_password:
    file: ./secrets/app_password
  mcp_api_token:
    file: ./secrets/mcp_api_token
  mcp_api_write_token:
    file: ./secrets/mcp_api_write_token
  supabase_ca:
    file: ./secrets/supabase-ca.crt
```

Crie **`.env`** na raiz, substitua os exemplos e mantenha todas as partes do Compose na ordem indicada. O separador da lista abaixo é o usado em Linux.

```dotenv
COMPOSE_FILE=compose.yaml:compose.override.yaml:compose.oauth.example.yaml:secrets/ambiente.yaml
LAB_DB_HOST=host-do-pooler
LAB_DB_PORT=5432
LAB_DB_NAME=postgres
LAB_DB_USER=app_laboratorio.referencia-do-projeto
MCP_OAUTH_ISSUER=https://seu-tenant.auth0.com/
MCP_OAUTH_RESOURCE=https://lab.exemplo.org/mcp
MCP_OAUTH_CLIENT_IDS=seu-client-id-publico
MCP_OAUTH_SCOPE=mcp:read
MCP_OAUTH_WRITE_SCOPE=mcp:write
```

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose exec -T api python -c 'from app.db import conectar; c=conectar(); print(c.execute("select current_user, current_database()").fetchone()); c.close()'
```

O serviço API escuta na porta 8000 e a publicação no host usa loopback. MCP escuta em 8001 na rede Docker. Apenas o Caddy publica as portas HTTP e HTTPS nas interfaces externas. O healthcheck da API condiciona a inicialização do proxy ao primeiro estado saudável. Confirme o banco com a consulta acima e prossiga para [integração e operação](operacao.md).

Antes de aplicar a migração 003 em ambiente existente, faça uma cópia
recuperável e execute consultas de diagnóstico para nomes e telefones
normalizados duplicados. A migração aborta integralmente ao encontrar qualquer
duplicata; resoluções de dados exigem decisão manual do responsável.

Para reversão antes de produção, restaure a revisão anterior dos serviços e o
backup do banco. Não remova isoladamente a restrição ou os índices enquanto código
novo puder estar ativo. Em homologação descartável, também é possível restaurar
o banco integralmente a partir do backup anterior à migração.

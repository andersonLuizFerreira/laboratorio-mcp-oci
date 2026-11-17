# Migrações do banco

Os arquivos SQL registram alterações na estrutura do banco.
Devem ser aplicados em ordem, uma única vez por banco.

A execução é manual. O Docker Compose não aplica automaticamente
os arquivos desta pasta.

No ambiente atual, as duas tabelas já existem.
Não executar novamente essas migrações nesse banco.

## Pré-requisitos para outra instalação

- Banco laboratorio existente.
- Executar 000_criar_usuario.sql antes das migrações das tabelas.
- Executar os comandos na raiz do projeto.

Documenta criação do usuário e permissões de acesso ao banco

## 000_criar_usuario.sql

Cria o usuário da API sem privilégios administrativos e concede
CONNECT no banco laboratorio e USAGE no schema public.

Pré-requisito: banco laboratorio existente.

No ambiente atual, esse usuário já existe.
Não executar novamente nesse banco.

Em outra instalação onde o usuário ainda não existe:

```bash
sudo docker compose exec -T db psql -U postgres -d laboratorio -v ON_ERROR_STOP=1 < database/migrations/000_criar_usuario.sql
```

Depois, abra o psql como administrador:

```bash
sudo docker compose exec db psql -U postgres -d laboratorio
```

Defina a senha de forma interativa:

```text
\password app_laboratorio
```

A senha deve ser a mesma configurada no arquivo
secrets/app_password dessa instalação.

Para sair:

```text
\q
```

A senha não deve ser incluída nos arquivos SQL nem no Git.
Depois dessa preparação, aplique 001 e 002 em ordem.

## 001_criar_sessoes.sql

Registra a tabela de sessões e suas permissões.
Essa alteração já foi executada manualmente no ambiente atual.

Em outro banco onde a tabela ainda não existe:

```bash
sudo docker compose exec -T db psql -U postgres -d laboratorio -v ON_ERROR_STOP=1 < database/migrations/001_criar_sessoes.sql
```

## 002_criar_pessoas.sql

Registra a estrutura da tabela pessoas, suas restrições,
permissões de CRUD e USAGE na sequência public.pessoas_id_seq.

A tabela foi criada manualmente antes da adoção das migrações.
A numeração representa a ordem de registro dos arquivos.

Em outro banco onde a tabela ainda não existe:

```bash
sudo docker compose exec -T db psql -U postgres -d laboratorio -v ON_ERROR_STOP=1 < database/migrations/002_criar_pessoas.sql
```
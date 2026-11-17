# Migrações do banco

Os arquivos SQL registram alterações na estrutura do banco.
Devem ser aplicados em ordem, uma única vez por banco.

A execução é manual. O Docker Compose não aplica automaticamente
os arquivos desta pasta.

No ambiente atual, as duas tabelas já existem.
Não executar novamente essas migrações nesse banco.

## Pré-requisitos para outra instalação

- Banco laboratorio existente.
- Usuário app_laboratorio existente.
- Executar os comandos na raiz do projeto.

A criação do usuário e suas permissões no banco e no schema
ainda precisam ser documentadas para reproduzir a instalação completa.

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
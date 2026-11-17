# Migrações do banco

Os arquivos SQL registram alterações na estrutura do banco.
Devem ser aplicados em ordem, uma única vez por banco.

## 001_criar_sessoes.sql

Pré-requisitos:
- Banco laboratorio existente.
- Usuário app_laboratorio existente.

No ambiente atual, essa alteração já foi executada manualmente.
O arquivo foi criado depois para registrar a estrutura no Git.
Não executar novamente nesse banco.

Em uma instalação na qual a tabela sessoes ainda não existe,
execute na raiz do projeto:

```bash
sudo docker compose exec -T db psql \
  -U postgres \
  -d laboratorio \
  -v ON_ERROR_STOP=1 \
  < database/migrations/001_criar_sessoes.sql
```

Esse procedimento é manual. O Docker Compose não aplica
automaticamente os arquivos desta pasta.
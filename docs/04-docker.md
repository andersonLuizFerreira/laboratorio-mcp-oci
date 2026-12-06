# 4. Docker e Docker Compose

## Finalidade

Docker foi utilizado para empacotar e executar os serviços do laboratório em containers, isolando dependências e simplificando a inicialização e a manutenção.

O Docker Compose descreve os serviços, redes, volumes, variáveis de ambiente e verificações de saúde que compõem a aplicação.

## Serviços registrados

A configuração do laboratório utilizou:
- serviço da API FastAPI;
- serviço Caddy para proxy reverso;
- serviço PostgreSQL local na etapa inicial, posteriormente desativado após a migração para Supabase.

O Compose ainda continha referência ao serviço de banco na etapa em que o container local já estava parado. Portanto, antes de publicar um arquivo Compose como exemplo funcional, é necessário revisar e atualizar essa configuração para refletir a arquitetura final.

## Comandos de operação

```bash
# Listar containers do projeto
docker compose ps

# Iniciar serviços
docker compose up -d

# Ver logs
docker compose logs

# Acompanhar logs de um serviço
docker compose logs -f api

# Reiniciar um serviço
docker compose restart api

# Parar os serviços
docker compose down

# Consultar uso de recursos
docker stats
```

Os nomes dos serviços acima são exemplos e devem ser ajustados ao Compose efetivamente publicado.

## Boas práticas

- Não gravar senhas diretamente no YAML.
- Utilizar variáveis de ambiente e arquivos de segredo protegidos.
- Não publicar portas internas sem necessidade.
- Definir healthchecks quando aplicável.
- Manter imagens e dependências atualizadas.
- Persistir dados que precisem sobreviver à recriação de containers.
- Revisar volumes antes de qualquer comando que possa remover dados.

## Arquivos a recuperar

A versão real do `compose.yaml`, eventuais arquivos de override, Dockerfiles e configurações do Caddy precisam ser recuperados do repositório de trabalho/VM e auditados antes de serem adicionados a este portfólio.

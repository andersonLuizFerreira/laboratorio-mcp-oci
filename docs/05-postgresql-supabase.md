# 5. PostgreSQL e migração para Supabase

## Etapa inicial: PostgreSQL local

No início do laboratório, o PostgreSQL era executado em um container Docker. O banco utilizado nos testes chamava-se `laboratorio`.

Entre as estruturas registradas estavam:
- tabela `pessoas`;
- tabela `sessoes`;
- sequência associada ao identificador de pessoas.

Foram configuradas permissões específicas para o usuário de aplicação, evitando utilizar o superusuário do PostgreSQL pela API.

## Migração para Supabase

O banco foi migrado para o PostgreSQL gerenciado pelo Supabase.

O procedimento registrado incluiu:
1. Geração de dump em formato customizado com `pg_dump -Fc`.
2. Conexão ao endpoint de banco do Supabase utilizando SSL.
3. Restauração com `pg_restore`.
4. Consultas de validação após a restauração.
5. Verificação das tabelas e dos registros.
6. Desativação do container PostgreSQL local para liberar recursos da VM.

## Comandos de referência

Os comandos abaixo são modelos. Substitua os placeholders por valores obtidos de forma segura; nunca coloque senhas reais no histórico do terminal ou em arquivos públicos.

```bash
# Exportar banco em formato customizado
pg_dump -Fc -h HOST -U USUARIO -d BANCO -f laboratorio.dump

# Restaurar em destino PostgreSQL
pg_restore -h HOST_DESTINO -U USUARIO_DESTINO -d BANCO_DESTINO --no-owner laboratorio.dump
```

O uso de SSL e os parâmetros específicos devem seguir as instruções atuais do provedor e o método de conexão escolhido.

## Segurança e privilégios

- Utilizar usuário de aplicação com permissões mínimas.
- Não utilizar o usuário administrador do banco na aplicação.
- Exigir TLS quando aplicável ao endpoint remoto.
- Não publicar dumps de produção ou contendo dados pessoais.
- Guardar strings de conexão em secrets ou variáveis protegidas.

## Limites do registro

Os nomes de tabelas e etapas acima são baseados no histórico do laboratório. Antes de publicar scripts SQL ou arquivos de migração, conferir a versão final do esquema e remover dados reais.

# 7. Segurança e publicação pública

## Objetivo

Este repositório é público. Todo arquivo deve ser revisado antes de ser enviado para evitar exposição de credenciais, dados pessoais e detalhes operacionais desnecessários.

## Nunca publicar

- arquivos `.env` reais;
- senhas e tokens;
- chaves SSH privadas;
- certificados privados e chaves TLS;
- URLs de conexão que contenham usuário ou senha;
- dumps de banco com dados pessoais;
- logs que revelem tokens, cookies ou informações de clientes;
- arquivos de configuração pessoal.

## Arquivos de exemplo

Quando necessário, publicar um `.env.example` com nomes de variáveis e valores fictícios, por exemplo:

```dotenv
DATABASE_URL=postgresql://usuario:senha@host:5432/banco
APP_ENV=development
API_TOKEN=SUBSTITUA_POR_UM_TOKEN_LOCAL
```

Esse exemplo não é uma credencial válida. O arquivo real deve permanecer fora do Git e ser protegido no servidor.

## Auditoria antes de cada publicação

1. Conferir `git status`.
2. Conferir a lista de arquivos staged com `git diff --cached --name-only`.
3. Revisar alterações com `git diff --cached`.
4. Procurar padrões de segredos e arquivos proibidos.
5. Conferir se dados pessoais ou dumps foram incluídos.
6. Revisar também o histórico Git quando houver suspeita de segredo anteriormente commitado.

Adicionar um arquivo ao `.gitignore` não remove versões que já estejam no histórico. Se uma credencial tiver sido publicada, revogue/rotacione-a imediatamente e trate a limpeza do histórico como etapa separada.

## Licença

Nenhuma licença foi escolhida nesta etapa. A licença deve ser definida pelo autor antes de conceder permissões explícitas de reutilização do código.

# 13. Auditoria de segurança para publicação

## Escopo

Auditoria realizada sobre os arquivos atualmente versionados na branch main do repositório público. O objetivo foi procurar padrões comuns de credenciais e conferir se os arquivos locais de segredo conhecidos do laboratório foram incluídos no Git.

## Verificações realizadas

- Conferência de que .env e secrets/ não aparecem entre os arquivos versionados na auditoria feita na VM.
- Conferência das regras de .gitignore para arquivos de ambiente, segredos, chaves, certificados, dumps e dados locais.
- Busca por padrões de chaves privadas PEM/OpenSSH.
- Busca por formatos conhecidos de tokens GitHub e chaves de acesso AWS.
- Busca por tokens JWT e formatos comuns de tokens Slack.
- Busca por URLs com usuário e senha embutidos.
- Busca por atribuições literais suspeitas de password, token, secret e api key.
- Revisão dos arquivos centrais da API, autenticação, servidor MCP, Docker Compose, Caddy e migrações.

## Resultado da inspeção do conteúdo atual

Na inspeção automatizada dos 20 arquivos centrais da branch principal, não foram encontrados padrões correspondentes a chaves privadas, PATs GitHub, chaves AWS, JWTs, tokens Slack, URLs com credenciais ou atribuições literais evidentes de senhas e tokens.

Uma regra genérica de busca por atribuições com nomes contendo TOKEN gerou dois falsos positivos: constantes que guardam caminhos de arquivos de segredo, e não o conteúdo dos tokens. Os caminhos são referências de filesystem usadas pelo código.

A auditoria anterior executada na VM também informou zero ocorrências para os padrões de credenciais implementados naquele script no conjunto de arquivos versionados e no histórico local consultado.

## Proteções observadas

- .env e arquivos .env.* são ignorados, com exceção explícita de .env.example.
- secrets/ é ignorado.
- Chaves privadas e certificados comuns são ignorados.
- Dumps e backups locais são ignorados.
- O código lê credenciais de arquivos externos ao repositório.
- O endpoint MCP interno compara o token com hmac.compare_digest.

## Limitações

Esta é uma auditoria manual e baseada em padrões. Ela não prova matematicamente a ausência de todos os segredos e não substitui um scanner dedicado, revisão humana de todo o histórico ou os recursos de secret scanning do GitHub.

O estado de habilitação do GitHub Secret Scanning e Push Protection não foi confirmado nesta auditoria. Verifique a área Security do repositório e as opções disponíveis para o plano e a configuração da conta.

A auditoria também não é uma análise completa de vulnerabilidades de dependências, configuração de servidor, segurança do Supabase ou exposição de rede.

## Recomendações antes de encerrar a VM

1. Se qualquer credencial real tiver sido utilizada fora do ambiente e houver dúvida sobre exposição, rotacione-a.
2. Revise no GitHub a aba Security e alertas disponíveis.
3. Não publique .env, secrets/, dumps, logs privados ou arquivos de certificado.
4. Mantenha os arquivos de segredo fora do repositório.
5. Faça uma nova revisão sempre que novos arquivos forem adicionados.

## Conclusão

Nas verificações executadas, não foram identificados segredos evidentes nos arquivos centrais publicados. O resultado é favorável para prosseguir com a preparação do encerramento, mas deve ser entendido dentro dos limites descritos acima.

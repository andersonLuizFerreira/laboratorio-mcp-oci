# AGENTS.md — Laboratório MCP OCI

## Objetivo e escopo

Este repositório público é um laboratório educacional de Anderson Luiz Ferreira. O objetivo atual é concluir a integração de um cliente MCP externo autenticado via OAuth com o servidor MCP da VM Oracle Cloud, realizar testes reais e registrar o aprendizado. A VM será reaproveitada para um CRM somente após a conclusão do laboratório e autorização do responsável. Preservar o plano gratuito e evitar serviços desnecessariamente pesados.

## Coordenação entre agentes

- Anderson é o responsável pelo projeto e decide arquitetura, mudanças de escopo, publicação e operações destrutivas.
- ChatGPT auxilia na arquitetura, planejamento, revisão de código, segurança e documentação; pode editar o GitHub quando autorizado.
- Codex auxilia na implementação, comandos, implantação e testes no ambiente a que tiver acesso.
- GitHub é a fonte compartilhada de código e histórico. Não presumir comunicação direta entre sessões nem acesso ao terminal de outro agente.
- Antes de iniciar, ler este arquivo, README.md, a documentação relevante e o código atual. Consultar STATUS.md se existir.
- Ao concluir uma tarefa, registrar branch, commit, arquivos alterados, testes efetivamente executados, resultados, pendências e próximo passo. Usar STATUS.md quando disponível ou o resumo da tarefa/commit, sem segredos.
- Não editar simultaneamente os mesmos arquivos. Se houver trabalho alheio em andamento, preservar as mudanças e coordenar a próxima alteração.

## Arquitetura de referência

- Ubuntu na Oracle Cloud, Docker Compose, Caddy, FastAPI (Python), frontend HTML/JavaScript e PostgreSQL no Supabase.
- Servidor MCP em mcp_server/server.py, com Streamable HTTP e ferramentas verificar_api e listar_pessoas.
- Integração interna MCP → FastAPI via X-MCP-Token; a rota GET /mcp/pessoas devolve apenas id e nome.
- Interface humana → FastAPI via sessão/cookie e proteção CSRF.
- O acesso externo MCP via HTTPS e OAuth é o objetivo pendente, não um recurso comprovadamente concluído. Conferir configuração e testes atuais antes de atualizar esse diagnóstico.
- Manter separados o token interno da API, a autenticação web e o OAuth do cliente externo. Não expor a API ou o banco diretamente para viabilizar MCP.
- Verificar versões instaladas e documentação oficial do SDK MCP e da OpenAI antes de escolher bibliotecas, interfaces ou requisitos de OAuth. Priorizar implementação consolidada, Authorization Code com PKCE S256, descoberta de metadados, validação de emissor, audiência/recurso, expiração e escopos conforme requisitos aplicáveis. Não implementar criptografia própria nem publicar uma rota MCP desprotegida.

## Fluxo Git

- main: versão de referência preservada.
- feature/oauth-mcp: desenvolvimento da integração OAuth até validação e revisão.
- Antes de escrever: verificar git status, branch atual e commits remotos; usar git fetch e sincronizar sem descartar alterações locais. Quando a árvore estiver limpa e o avanço for compatível, preferir git pull --ff-only.
- Fazer commits pequenos, descritivos e coerentes. Não usar force push, reset destrutivo ou reescrever histórico sem autorização explícita.
- Não mesclar a feature em main sem revisão dos testes e aprovação de Anderson.
- Mudanças compartilhadas de documentação podem ser incorporadas à main de forma coordenada; sincronizar a feature sem sobrescrever o trabalho existente.

## Segurança obrigatória

- Nunca versionar ou revelar .env reais, secrets/, tokens, client secrets, senhas, hashes de credenciais reais, cookies, chaves privadas, dumps ou dados pessoais.
- Usar exemplos fictícios e arquivos locais de segredo com permissões adequadas. Não imprimir valores de credenciais em respostas, logs ou comandos compartilhados.
- Revisar diff e arquivos staged antes de commit/push. .gitignore não protege conteúdo já versionado.
- Preservar o princípio do menor privilégio. MCP permanece somente leitura enquanto o responsável não aprovar alteração de escopo.
- Não abrir portas internas publicamente, desativar TLS ou contornar validações de OAuth para obter um teste aparentemente bem-sucedido.
- Não excluir VM, banco Supabase, volumes, dados ou recursos compartilhados; não executar prune indiscriminado ou migrações destrutivas sem autorização específica.
- Se for detectada exposição de credencial, comunicar o problema sem reproduzir o valor e recomendar revogação/rotação.

## Implementação e validação

- Inspecionar os arquivos reais antes de alterar; preferir mudanças mínimas e preservar funcionalidades existentes.
- Distinguir configuração versionada da configuração efetiva da VM. Não presumir que o Compose publicado contém todas as configurações locais.
- Validar código e dependências; quando possível executar testes automatizados e docker compose config --quiet antes de rebuild.
- Verificar saúde da API, autenticação web, CRUD com dados fictícios, proteção CSRF e funcionamento das ferramentas MCP existentes.
- Para OAuth, testar descoberta, autorização/PKCE, tokens válidos e inválidos, acesso sem token, expiração e escopos; verificar que nenhuma credencial ou dado real aparece nos resultados publicados.
- Testar o transporte MCP com cliente compatível (por exemplo MCP Inspector) e, depois, o conector ChatGPT, registrando evidências sanitizadas.
- Não afirmar que algo foi executado, implantado ou validado sem evidência. Se não houver acesso à VM ou aos testes, indicar exatamente a limitação e os comandos necessários.
- Antes de reiniciar serviços ou modificar configuração ativa, avaliar impacto e preservar uma forma de retorno à versão anterior.

## Documentação e comunicação

- Escrever em português do Brasil, com explicações técnicas e didáticas.
- Atualizar README.md e docs/ quando houver mudanças relevantes. Diferenciar implementação, teste local, implantação e teste externo.
- Preservar histórico e registrar decisões, riscos, limitações e alternativas.
- Não inventar resultados, versões, recursos da VM ou estado de implantação.
- Em cada entrega, informar o que mudou, o que foi verificado, o que falta e se Anderson precisa executar alguma ação.

## Critério de conclusão do laboratório

Servidor MCP acessível via HTTPS com autenticação OAuth adequada; cliente externo autenticado; execução comprovada das ferramentas de consulta com dados de teste; documentação e histórico atualizados; revisão de segurança registrada. O encerramento dos serviços e a reutilização da VM constituem uma etapa posterior, condicionada à autorização de Anderson.

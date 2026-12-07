# AGENTS.md — Laboratório MCP OCI

## Objetivo e escopo

Este repositório apresenta o cadastro web e o Laboratório MCP WEB de Anderson Luiz Ferreira. A integração entre ChatGPT, Auth0, FastAPI e PostgreSQL compõe a arquitetura de referência. Preserve o plano gratuito e evite serviços desnecessariamente pesados.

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
- Servidor MCP em mcp_server/server.py com Streamable HTTP, saúde, listagem, busca, cadastro e edição. Não há exclusão via MCP.
- Integração interna MCP → FastAPI via X-MCP-Token; a rota GET /mcp/pessoas devolve apenas id e nome.
- Interface humana → FastAPI via sessão/cookie e proteção CSRF.
- O ChatGPT acessa o MCP por HTTPS e OAuth. Confirme o comportamento de todas as ferramentas após alterações no transporte ou na autorização.
- Manter separados o token interno da API, a autenticação web e o OAuth do cliente externo. Não expor a API ou o banco diretamente para viabilizar MCP.
- Verificar versões instaladas e documentação oficial do SDK MCP e da OpenAI antes de escolher bibliotecas, interfaces ou requisitos de OAuth. Priorizar implementação consolidada, Authorization Code com PKCE S256, descoberta de metadados, validação de emissor, audiência/recurso, expiração e escopos conforme requisitos aplicáveis. Não implementar criptografia própria nem publicar uma rota MCP desprotegida.

## Fluxo Git

- A branch `main` reúne a aplicação e seu manual. Use branches de trabalho para mudanças que precisem de revisão.
- Antes de escrever: verificar git status, branch atual e commits remotos; usar git fetch e sincronizar sem descartar alterações locais. Quando a árvore estiver limpa e o avanço for compatível, preferir git pull --ff-only.
- Fazer commits pequenos, descritivos e coerentes. Não usar force push, reset destrutivo ou reescrever histórico sem autorização explícita.
- Antes de incorporar mudanças funcionais à `main`, revisar os testes e obter aprovação de Anderson.
- Coordenar mudanças de documentação com o código a que se referem.

## Segurança obrigatória

- Nunca versionar ou revelar .env reais, secrets/, tokens, client secrets, senhas, hashes de credenciais reais, cookies, chaves privadas, dumps ou dados pessoais.
- Usar exemplos fictícios e arquivos locais de segredo com permissões adequadas. Não imprimir valores de credenciais em respostas, logs ou comandos compartilhados.
- Revisar diff e arquivos staged antes de commit/push. .gitignore não protege conteúdo já versionado.
- Preservar o princípio do menor privilégio. A leitura exige mcp:read. Somente cadastro e edição podem usar mcp:write, delegado separadamente e verificado a cada chamada.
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

## Entrega em andamento: agenda telefônica pelo MCP

**Escopo.** Visão de portfólio: acessar e manter uma agenda telefônica pelo ChatGPT. A implementação fica nesta branch, sujeita a revisão antes da integração e da implantação. As instruções de operação geral continuam válidas; a autorização do responsável amplia somente o escopo de escrita descrito abaixo.

1. Implementar busca por nome e busca por telefone, retornando ID, nome e telefone dos contatos encontrados. Não escolher silenciosamente entre vários resultados. Usar comparação de nome sem distinção entre maiúsculas e minúsculas e telefone por dígitos, sem adivinhar DDI. Preservar a listagem paginada atual como resumo e a verificação da API.
2. Implementar cadastro e edição explícita por ID (nome, telefone ou ambos). Se nome ou telefone normalizado já pertencer a um registro, devolver conflito e orientar consulta e confirmação de edição, sem sobrescrever ou juntar registros. Garantir a unicidade no PostgreSQL também com cadastros simultâneos. A migração deve parar se encontrar duplicatas existentes e não deve apagar, mesclar nem reescrever registros.
3. Não disponibilizar exclusão pelo MCP. Manter a autenticação web, OAuth externo e API interna separados. Exigir um escopo adicional de escrita nas duas ferramentas de mutação, verificá-lo no contexto autenticado de cada chamada e manter o token apenas de leitura sem permissão de escrita. Proteger rotas internas, não registrar telefone, payload de contato nem tokens nos logs. Usar dados fictícios nos testes e exemplos.
4. Implementar e testar nesta branch, sem modificar `main`, a VM, o Supabase real ou a configuração do Auth0. Testar busca por nome e por telefone, registro inexistente, lista de nomes correspondentes, cadastro, edição parcial, conflito de nome e telefone, isolamento de escopos e ausência de exclusão no catálogo de ferramentas. Validar o fluxo pelo transporte MCP local e preservar os testes anteriores. Se houver PostgreSQL de teste, validar a migração e a unicidade nele.
5. Atualizar a documentação para o estado entregue, incluindo instalação, escopos, aceitação pelo ChatGPT e reversão. Em `STATUS.md`, registrar SHA da revisão de código testada, ambiente, comandos, resultados esperados e observados, falhas, limitações e próximos passos. Distinguir testes locais com dublês, PostgreSQL de teste, homologação no ChatGPT e produção. Não incluir segredos, contatos, dados da VM ou saídas brutas com dados identificáveis.
6. Entregar a branch para revisão. O teste pela experiência real do ChatGPT em homologação, verificação da compatibilidade do cliente com ferramentas de escrita e plano de reversão são condições para avançar à produção.

## Homologação de leitura da agenda após a PR #2

Execute estes dois testes de aceitação na revisão implantada, com um cliente MCP
compatível em Streamable HTTP pelo endpoint HTTPS público `/mcp` (porta 443)
e uma sessão OAuth autorizada para `mcp:read`:

1. Execute `tools/list` e registre os nomes das ferramentas anunciadas. Confirme
   se `buscar_contatos` aparece no servidor.
2. Se disponível, chame `buscar_contatos` com o nome do contato fictício já
   cadastrado e confirme o retorno de ID, nome e telefone. Compare com o catálogo
   do Laboratório MCP WEB e repita a consulta pelo ChatGPT, se a ferramenta estiver
   disponível lá. Distinga os resultados do servidor e do ChatGPT.

Registre a revisão, os resultados e qualquer bloqueio no `STATUS.md`. Não registre
os valores dos contatos, tokens ou segredos. Não altere banco, Docker, Auth0,
escopos ou plugin para executar estes testes; se o login depender de uma ação do
responsável, indique somente qual etapa precisa ser concluída.

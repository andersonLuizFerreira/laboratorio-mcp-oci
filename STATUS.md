# STATUS.md — Laboratório MCP OCI

Última atualização: 06/12/2026.
Responsável: Anderson Luiz Ferreira.
Branch de desenvolvimento: feature/oauth-mcp.
Regras de colaboração: [AGENTS.md](AGENTS.md).

## Objetivo atual

Concluir a integração externa do servidor MCP com o ChatGPT, usando HTTPS e OAuth, mantendo a comunicação interna com a FastAPI protegida pelo token existente. Validar as ferramentas com dados de teste antes de encerrar o laboratório. Preservar a VM para o futuro CRM e priorizar o plano gratuito.

## Diagnóstico registrado

Fonte: diagnóstico do Codex comunicado por Anderson em 06/12/2026. Os resultados abaixo foram relatados pelo Codex; não constituem uma nova execução de testes pelo ChatGPT.

### Git

- Branch ativa na VM no momento do diagnóstico: feature/oauth-mcp, commit 03db1f2.
- main sincronizada no commit 273d751.
- Árvore de trabalho limpa e branches rastreando as respectivas remotas.
- AGENTS.md lido e adotado.
- Os commits de AGENTS.md foram criados em paralelo nas duas branches, com conteúdo equivalente.
- A publicação deste STATUS.md acrescenta um commit de documentação à feature; a VM precisa sincronizá-lo antes de novos trabalhos.

### Infraestrutura e serviços

| Componente | Resultado informado |
|---|---|
| FastAPI | Ativa e saudável; publicada em 127.0.0.1:8000 |
| Healthcheck | API local respondeu com status ok |
| Caddy | Ativo nas portas 80/443; configuração válida, com aviso de formatação |
| HTTPS | Domínio responde |
| MCP | Ativo, porta interna 8001, sem publicação direta no host |
| SDK MCP | Versão 2.3.0 instalada |
| Transporte | Streamable HTTP |
| Caddy → MCP | Acesso interno a mcp:8001/mcp confirmado |
| Ferramentas | verificar_api e listar_pessoas disponíveis |
| MCP → FastAPI | Token interno X-MCP-Token |
| HTTPS /internal/mcp | Retorna 404, conforme regra atual do Caddyfile |
| Compose | Combinação dos dois arquivos versionados e de configuração local não versionada para Supabase |
| Validação Compose | docker compose config --quiet aprovado |

Nenhum código, segredo, configuração ativa ou container foi alterado ou reiniciado durante o diagnóstico. Nenhum valor de segredo foi lido ou exibido, segundo o relatório.

## Decisões e propostas

### Confirmado

- Continuar o laboratório; suspender a liberação da VM até a integração externa estar validada.
- Desenvolver na branch feature/oauth-mcp, preservando main.
- Usar GitHub e os arquivos AGENTS.md e STATUS.md para coordenar ChatGPT e Codex.
- Manter independentes a sessão web, o token interno MCP → FastAPI e o OAuth externo.
- Manter as ferramentas MCP somente para leitura.

### Proposta ainda em avaliação

Avaliar Supabase Auth como servidor de autorização OAuth 2.1, evitando adicionar um serviço pesado à VM. A escolha não está aprovada como implementação definitiva. Confirmar a disponibilidade no plano gratuito e a compatibilidade com os requisitos atuais do ChatGPT, do protocolo MCP e do SDK instalado, especialmente identificação do recurso, audiência e escopos. Se houver incompatibilidade, documentar alternativas antes de escolher.

## Riscos e pendências técnicas

- O token interno MCP está em arquivo com modo 0644, segundo o diagnóstico. Avaliar proprietário, grupo, UID/GID dos containers e montagem de secrets antes de restringir permissões; não aplicar chmod 0600 ou 0640 cegamente.
- O acesso externo ao servidor MCP e a autenticação OAuth ainda não foram implementados nem testados.
- A regra Caddy que bloqueia /internal/mcp não deve ser removida indiscriminadamente. Projetar uma rota externa específica para o servidor MCP e revisar a exposição da rota interna FastAPI /mcp/pessoas, que tem proteção própria por token.
- O Compose local não versionado contém parte da configuração efetiva; preservar suas funções e nunca publicar valores de credenciais.
- Não afirmar ausência absoluta de segredos ou segurança integral com base na auditoria anterior, que foi limitada.

## Plano de trabalho

- [x] Preservar código e histórico no GitHub.
- [x] Publicar documentação inicial, diagramas e relatório de auditoria.
- [x] Criar branch feature/oauth-mcp e AGENTS.md.
- [x] Registrar diagnóstico operacional informado pelo Codex.
- [ ] Estudar viabilidade do Supabase Auth com referências oficiais e interfaces reais do SDK MCP 2.3.0.
- [ ] Comparar alternativas e obter aprovação de Anderson para a arquitetura.
- [ ] Projetar e implementar Authorization Code com PKCE S256, descoberta OAuth, identificação/registro de cliente conforme requisitos aplicáveis e validação dos tokens.
- [ ] Verificar emissor, audiência/recurso, expiração e escopos.
- [ ] Corrigir permissões do segredo interno de forma compatível com os processos.
- [ ] Configurar rota HTTPS externa específica no Caddy, sem publicar diretamente a porta 8001.
- [ ] Validar sintaxe, dependências, testes locais, autenticação web e comunicação MCP → API.
- [ ] Testar rejeição de acesso sem token, token inválido, expirado e escopo insuficiente.
- [ ] Testar cliente MCP compatível, por exemplo MCP Inspector.
- [ ] Configurar e testar conector ChatGPT autenticado, com dados fictícios.
- [ ] Atualizar documentação e registrar evidências sanitizadas.
- [ ] Revisar alterações e solicitar aprovação para integrar feature em main.
- [ ] Somente após conclusão e autorização, desativar recursos exclusivos do laboratório preservando VM e Supabase.

## Próxima tarefa — Codex

Realizar estudo de viabilidade, sem alterações funcionais ou operacionais:

1. Consultar documentação oficial da OpenAI, MCP e Supabase; conferir as interfaces da versão instalada do SDK.
2. Avaliar Authorization Code, PKCE S256, descoberta, registro/identificação de clientes, audiência/recurso, emissor, expiração e escopos.
3. Confirmar plano gratuito e eventuais limitações.
4. Identificar arquivos a alterar, estratégia de testes e compatibilidade de permissões do token interno.
5. Registrar resultados, referências, riscos e recomendação neste STATUS.md, distinguindo evidências de propostas.
6. Commitar na feature/oauth-mcp e apresentar os resultados a Anderson e ao ChatGPT.

Não habilitar serviços, modificar código funcional ou credenciais, publicar novas rotas, alterar permissões nem reiniciar containers nesta tarefa de investigação.

## Registro de entregas

| Data | Agente | Entrega |
|---|---|---|
| 06/12/2026 | ChatGPT | AGENTS.md publicado em main e feature/oauth-mcp |
| 06/12/2026 | Codex (relato recebido) | Diagnóstico Git, Docker, API, MCP e Caddy; risco de permissão 0644 |
| 06/12/2026 | ChatGPT | Criação de STATUS.md na feature, consolidação do diagnóstico e próximo estudo |

## Como atualizar este arquivo

Ao concluir cada tarefa, registrar data, agente, branch, commit pertinente, arquivos alterados, decisões, testes realmente executados, resultados, bloqueios e próxima ação. Preservar o histórico das decisões e distinguir proposta de implementação aprovada. Não inserir credenciais, dados pessoais de teste, cookies ou logs privados. Conferir o estado remoto antes de editar para evitar conflitos.

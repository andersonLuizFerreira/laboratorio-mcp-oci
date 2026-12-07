# Integração, testes e operação

## Verificar a implantação

Substitua o domínio pelo mesmo usado como recurso OAuth.

```bash
LAB_URL=https://lab.exemplo.org
curl -fsS "$LAB_URL/health"
curl -fsS "$LAB_URL/.well-known/oauth-protected-resource/mcp"
curl -sS -D - -o /dev/null "$LAB_URL/mcp"
curl -sS -o /dev/null -w '%{http_code}\n' "$LAB_URL/mcp/pessoas"
```

Espere, na ordem, `{"status":"ok"}`, um documento com o recurso e o emissor configurados, HTTP 401 com desafio Bearer e HTTP 404 na rota interna. Saúde confirma que o processo HTTP responde. Uma leitura autenticada do cadastro exercita também o banco. No documento de descoberta, confira a URL de `resource`, o emissor em `authorization_servers` e o escopo anunciado.

## Conectar o Laboratório MCP WEB

No ChatGPT Web, abra **Plugins → Adicionar → Adicionar servidor MCP personalizado**. Informe um nome identificável, a URL HTTPS terminada em `/mcp` e o modo OAuth. Selecione o cliente pré-registrado, informe seu Client ID público e mantenha o segredo em branco. Confira a URI de retorno na aplicação Auth0. Crie o plugin, instale-o na conta e conclua o login e o consentimento quando solicitados. Selecione o conector em uma conversa e envie:

1. “Use o Laboratório MCP WEB para executar verificar_api.” Confira o objeto de status.
2. “Use listar_pessoas com limite 1 e offset 0.” Com uma pessoa cadastrada, confira o ID e o nome.
3. “Liste as pessoas com limite 1 e offset 1.” Com dois registros, o ID deve corresponder ao segundo em ordem crescente. Uma página vazia também é uma resposta válida.

Para aceitar a agenda em homologação, repita a conexão solicitando
`mcp:read mcp:write` e use somente contatos fictícios:

4. Busque um nome com letras em caixa diferente e busque o mesmo contato pelo telefone formatado.
5. Busque um nome inexistente e confirme uma lista vazia.
6. Cadastre um contato, edite somente seu telefone pelo ID retornado e consulte novamente.
7. Tente repetir o nome e depois o telefone em outro cadastro; confirme conflito sem alteração automática.
8. Conecte novamente apenas com `mcp:read`; confirme que consultas funcionam e mutações são recusadas.
9. Confira o catálogo e confirme que nenhuma ferramenta de exclusão foi publicada.

O cadastro como **servidor MCP personalizado** cria a conexão web. Pacotes importados classificados como *Somente para desktop* têm outra disponibilidade. [Guia oficial do ChatGPT](https://developers.openai.com/api/docs/guides/custom-mcp-server)

## Aceitação da interface e dos contratos

| Cenário | Procedimento em ambiente de estudo | Resultado esperado |
|---|---|---|
| Sessão | Abra o domínio em HTTPS, entre e recarregue a página | O navegador recupera a sessão e o CSRF |
| Criação | Cadastre uma pessoa fictícia com telefone | A API responde 201 e gera um ID |
| Leitura cruzada | Consulte o ID na web e percorra a lista pelo ChatGPT | Mesmo ID e nome. A web também apresenta telefone |
| Edição | Edite o nome na web e consulte novamente pelo MCP | A consulta reflete a alteração confirmada |
| Validação | Envie nome vazio pela API com sessão e CSRF válidos | HTTP 422 |
| Exclusão | Exclua o registro descartável criado neste teste | A API devolve a pessoa excluída e a consulta por ID retorna 404 |
| Logout | Saia e tente listar pelo navegador | A rota protegida exige novo login |

## Suíte automatizada

Na raiz do clone, crie um ambiente Python isolado com as dependências do MCP. Em Linux:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r mcp_server/requirements.txt
cd mcp_server
python -m unittest discover -s tests -v
```

A [suíte](../mcp_server/tests/test_oauth_resource.py) usa chaves RSA efêmeras, JWKS controlado e API simulada. Ela exercita a configuração, a aceitação e rejeição de JWTs, o cache e a rotação de chaves, os desafios HTTP, a descoberta de ferramentas e as chamadas autenticadas via transporte MCP. A reprodução em nuvem verifica itens externos à suíte, como DNS, certificado, callback e permissões do PostgreSQL.

Para validar o PostgreSQL de teste, aplique as migrações em ordem e confirme:

- interrupção da migração 003 diante de duplicatas preexistentes;
- criação dos dois índices únicos em uma base limpa;
- rejeição concorrente de nomes normalizados iguais;
- rejeição concorrente de telefones com formatações diferentes e os mesmos dígitos;
- preservação dos valores originais de nome e telefone.

Esses testes devem usar um banco descartável. Não execute a migração como
ensaio no Supabase real. Registre separadamente testes com dublês, PostgreSQL
de teste, homologação no ChatGPT e produção.

## Diagnóstico por sintoma

| Observação | Onde investigar |
|---|---|
| Site inacessível ou certificado pendente | DNS, entrada 80/443, IP da VM, domínio do Caddy e volumes de certificados |
| HTTP 401 em /mcp sem login | Resposta esperada. Verifique o desafio e a acessibilidade dos metadados |
| Auth0 recusa a URL de retorno | Compare a URI exata exibida no ChatGPT com Allowed Callback URLs |
| MCP retorna 401 após o login | Confira emissor com barra final, audiência com /mcp, cliente autorizado, relógio e disponibilidade do JWKS |
| MCP retorna 403 com token válido | Confira o escopo delegado mcp:read |
| Consulta funciona e mutação é recusada | Resultado esperado sem mcp:write; confira consentimento e a credencial interna exclusiva de escrita |
| Saúde OK e listagem falha | Confira resolução do pooler, certificado, grants, segredo interno e leitura pelo UID do container |
| Web retorna 403 em mutação | Confira cookie e X-CSRF-Token da mesma sessão |
| Login retorna 429 | Respeite Retry-After. O contador é compartilhado pelo processo |
| Web retorna 503 em consulta | Verifique a conectividade SQL e o papel configurado na API |

Para inspecionar uma implantação, use `docker compose ps` e `docker compose logs --tail=80 api mcp caddy`. O Compose limita os logs JSON da API e do Caddy a dois arquivos de 5 MB por serviço. Para uma atualização, registre a revisão e as imagens em uso, valide o Compose, reconstrua o serviço alterado e repita os testes de aceitação. Preserve os volumes do Caddy e mantenha cópia recuperável do PostgreSQL. Segredos, cookies, senhas e tokens ficam fora dos relatórios e do Git.

### Repetir os testes de API e migração em ambiente descartável

A partir do clone, com Python 3.12 e Node.js 24, instale as dependências da
API e do MCP num ambiente virtual, e rode os contratos HTTP com banco simulado:

```bash
python -m pip install -r backend/requirements.lock -r mcp_server/requirements.txt
(cd backend && python -m unittest discover -s tests -v)
```

Para um ensaio isolado do SQL sem Supabase:

```bash
npm install --prefix database/tests --no-save --package-lock=false @electric-sql/pglite@0.6.2
node database/tests/test_agenda_pglite.mjs
```

O ensaio PGlite não valida o acesso ao pooler, o Auth0, as permissões do
workspace do ChatGPT ou a concorrência entre conexões independentes.

# Esquema PostgreSQL

Aplique os scripts em ordem em um banco dedicado, com um papel administrativo. O roteiro de [implantação](../../docs/implantacao.md) explica como ajustar o nome do banco e definir a senha de aplicação.

| Script | Resultado |
|---|---|
| [000](000_criar_usuario.sql) | Papel de aplicação, conexão ao banco e uso do schema |
| [001](001_criar_sessoes.sql) | Tabela de sessões e privilégios |
| [002](002_criar_pessoas.sql) | Cadastro, restrições de integridade, identidade e privilégios |
| [003](003_agenda_unicidade.sql) | Normalização e unicidade de nome e telefone para a agenda MCP |

Cada script usa transação explícita. As instruções CREATE pressupõem objetos ausentes. Verifique o catálogo antes de reaplicar um script em um ambiente existente.

A migração 003 interrompe a transação se encontrar nomes iguais sem distinção
entre maiúsculas e minúsculas ou telefones iguais após manter somente os
dígitos. Ela não apaga, mescla nem reescreve os campos apresentados ao usuário.

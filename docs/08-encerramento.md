# 8. Encerramento do laboratório

## Objetivo

Encerrar a infraestrutura de execução do laboratório para liberar a VM para outro projeto, preservando o conteúdo técnico como portfólio público.

## Pré-requisitos para desligamento

- [ ] Código-fonte recuperado e versionado.
- [ ] Arquivos de configuração relevantes revisados e sanitizados.
- [ ] Documentação revisada.
- [ ] Repositório público validado.
- [ ] Histórico Git auditado quanto a credenciais.
- [ ] Dados necessários preservados ou descartados de forma consciente.
- [ ] Confirmado que nenhum outro projeto depende dos serviços do laboratório.

## Sequência recomendada

1. Registrar o estado final dos containers e serviços.
2. Fazer backup dos arquivos de configuração e códigos que ainda não estejam no Git.
3. Verificar o estado do banco remoto e confirmar que não há dependência do banco local.
4. Parar os serviços do laboratório.
5. Validar que o novo projeto não utiliza os containers, volumes, redes ou diretórios antigos.
6. Remover somente os recursos exclusivos do laboratório.
7. Confirmar os recursos disponíveis para o próximo projeto.

## Atenção com dados persistentes

Comandos como `docker compose down -v`, remoção de volumes e exclusão de diretórios podem destruir dados. Não executar antes de identificar cada volume e confirmar que o conteúdo não é mais necessário.

## Estado

Este documento é um checklist de encerramento. As operações de remoção da VM e dos recursos ainda precisam ser executadas e verificadas; a publicação desta documentação não significa que a infraestrutura já foi apagada.

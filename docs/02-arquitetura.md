# 2. Arquitetura

## Visão lógica

A arquitetura evoluiu durante o laboratório. Inicialmente, a aplicação e o banco PostgreSQL eram executados em containers na VM. Posteriormente, o banco foi migrado para o Supabase para reduzir o consumo de recursos locais.

```mermaid
flowchart TD
    U[Cliente / navegador] -->|HTTPS| C[Caddy - proxy reverso]
    C -->|rede interna Docker| A[API FastAPI]
    A -->|conexão PostgreSQL com TLS| S[(PostgreSQL no Supabase)]
    D[Administrador] -->|SSH| VM[VM Oracle Cloud - Ubuntu]
    VM --- C
    VM --- A
```

## Componentes

### Oracle Cloud / Ubuntu

Máquina virtual utilizada para hospedar os containers e permitir o aprendizado de administração Linux, SSH, firewall e operação de serviços.

### Docker Compose

Orquestra os containers da aplicação e do proxy reverso. A configuração real deve ser consultada no arquivo Compose recuperado do ambiente e publicado somente após sanitização.

### Caddy

Recebe as conexões externas e encaminha as requisições para a API. O domínio, os certificados e os detalhes de rede devem ser documentados a partir dos arquivos reais, sem expor chaves ou dados de acesso.

### FastAPI

API Python que fornece endpoints HTTP. O histórico do laboratório registra:

- `GET /health`
- `GET /pessoas` com paginação por limite e deslocamento
- `POST /pessoas`
- `GET /pessoas/{id}`

A implementação exata e o mecanismo de autenticação devem ser confirmados no código-fonte antes de serem descritos como versão final.

### Supabase / PostgreSQL

O banco inicialmente executado em container foi migrado para o PostgreSQL gerenciado pelo Supabase. A aplicação passou a utilizar o serviço remoto, com conexão protegida por TLS.

## Evolução da arquitetura

1. Criação da VM e preparação do Ubuntu.
2. Instalação do Docker e execução dos serviços em containers.
3. Publicação da API por meio do Caddy.
4. Testes de acesso e saúde da API.
5. Migração do PostgreSQL local para o Supabase.
6. Validação das tabelas e dos dados após a migração.
7. Desativação do container local do banco.

## Observação

O diagrama representa a arquitetura lógica registrada. Endereços, portas, nomes de serviços e regras de rede precisam ser conferidos nos arquivos efetivos antes de se tornarem instruções operacionais.

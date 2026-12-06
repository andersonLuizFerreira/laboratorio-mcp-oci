# 3. Infraestrutura OCI e Ubuntu

## Ambiente registrado

O laboratório utilizou uma máquina virtual na Oracle Cloud Infrastructure com as seguintes características registradas durante o estudo:

- Sistema operacional: Ubuntu Server 24.04.
- Arquitetura: ARM.
- Shape: 1 OCPU e 6 GB de memória.
- Disco: 50 GB.
- Acesso administrativo remoto por SSH.

Essas informações descrevem a configuração utilizada no laboratório; disponibilidade e limites de instâncias gratuitas dependem das condições vigentes da Oracle Cloud.

## Acesso SSH

O acesso administrativo foi realizado a partir de um computador cliente usando OpenSSH.

Exemplo genérico:

```bash
ssh ubuntu@ENDERECO_IP_DA_VM
```

Não publique endereços IP operacionais, chaves privadas ou arquivos de configuração SSH pessoais.

## Administração básica

Comandos úteis praticados no ambiente:

```bash
# Identificar a versão do sistema
lsb_release -a

# Atualizar o índice de pacotes
sudo apt update

# Aplicar atualizações
sudo apt upgrade

# Verificar memória e swap
free -h

# Verificar armazenamento
df -h

# Verificar processos por consumo de memória
ps aux --sort=-%mem | head

# Verificar estado dos serviços
systemctl --type=service --state=running
```

## Rede e firewall

A exposição de portas deve seguir o princípio do menor privilégio. SSH deve ser restrito conforme a necessidade administrativa; HTTP/HTTPS só devem ser publicados quando necessários ao serviço. Portas internas da API e do banco não devem ser expostas diretamente à Internet sem justificativa e proteção.

As regras efetivamente utilizadas na VCN, nas listas de segurança e no firewall do Ubuntu devem ser documentadas a partir da configuração real, não presumidas.

## Encerramento da VM

Antes de excluir a instância, preservar:
- código-fonte e histórico Git;
- arquivos Compose e Caddy sanitizados;
- documentação;
- scripts úteis;
- evidências não sensíveis de testes.

A exclusão da VM é uma operação destrutiva e deve ocorrer somente após validação do backup e da publicação.

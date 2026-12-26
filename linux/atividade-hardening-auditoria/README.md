# Hardening e Auditoria de Servidores Linux

> **Atividade prática individual** — Módulo *DevSecOps e Segurança da Infraestrutura*
> **Aluno:** Sérgio Ricardo Feitosa · **Turma:** DevOps 05 — Aponti Academy
> **Entregáveis:** este README + `evidencias/` + `entrega/Hardening_Sergio_Ricardo_Feitosa.pdf`

## Sumário

1. [Objetivo](#1-objetivo)
2. [Ambiente e máquina virtual](#2-ambiente-e-máquina-virtual)
3. [Etapa 1 — Inventário e redução de superfície](#3-etapa-1--inventário-e-redução-de-superfície)
4. [Etapa 2 — Acesso administrativo e SSH](#4-etapa-2--acesso-administrativo-e-ssh)
5. [Etapa 3 — Firewall (UFW)](#5-etapa-3--firewall-ufw)
6. [Etapa 4 — Fail2ban](#6-etapa-4--fail2ban)
7. [Etapa 5 — Atualizações automáticas](#7-etapa-5--atualizações-automáticas)
8. [Etapa 6 — Princípio do menor privilégio](#8-etapa-6--princípio-do-menor-privilégio)
9. [Etapa 7 — Auditoria com Lynis](#9-etapa-7--auditoria-com-lynis)
10. [Evidências](#10-evidências)
11. [Pesquisa complementar](#11-pesquisa-complementar)
12. [Conclusão](#12-conclusão)
13. [Referências](#13-referências)

---

## 1. Objetivo

Provisionar um servidor Linux em máquina virtual, reduzir sua superfície de ataque,
endurecer acesso e serviços e **comprovar com evidências** que cada medida funciona —
antes e depois de uma auditoria formal com Lynis.

## 2. Ambiente e máquina virtual

| Item | Valor |
|---|---|
| Hipervisor | VirtualBox (host Windows 10/11) |
| Provisionamento | Vagrant |
| Box | `ubuntu/jammy64` — Ubuntu Server 22.04.3 LTS |
| Hostname | `hardening-lab` |
| Recursos | 2 vCPU · 2048 MB |
| Rede privada (host-only) | `192.168.33.20` |
| Encaminhamento de porta | `127.0.0.1:2222` → guest `22` |
| Pasta compartilhada | `/vagrant` → raiz desta atividade |
| Snapshot inicial | `limpo-antes-hardening` |

**Por que a rede privada:** os testes de firewall e de bloqueio partem do host por
`192.168.33.1`. Pelo caminho NAT a origem seria `10.0.2.2`, e um banimento acidental
derrubaria o próprio acesso administrativo.

**Por que um snapshot antes de tudo:** é o equivalente local a um plano de rollback —
todo experimento de hardening pôde ser desfeito sem reinstalar o sistema.

## 3. Etapa 1 — Inventário e redução de superfície

A superfície de ataque é a soma de tudo que responde a estímulos externos: portas,
serviços, pacotes e contas. O inventário começa pelas portas **e pelo processo dono** —
sem o processo, a lista de portas não diz nada sobre risco.

```bash
sudo ss -tulpn
```

```
Netid State  Local Address:Port   Process
udp   UNCONN 127.0.0.53%lo:53      systemd-resolve (pid 579)
udp   UNCONN 10.0.2.15%enp0s3:68  systemd-network (pid 1779)
tcp   LISTEN 0.0.0.0:22           sshd (pid 806)
tcp   LISTEN 127.0.0.53:53        systemd-resolve (pid 579)
tcp   LISTEN [::]:22              sshd (pid 806)
```

Apenas **três serviços** escutam: `sshd` (22/tcp, IPv4 e IPv6), `systemd-resolved`
(apenas em loopback, inalcançável de fora) e `systemd-networkd` (68/udp, cliente DHCP).
A confirmação com `ps -fp 579,806,1779` mostra que todos são binários legítimos do
sistema — porta aberta sem dono identificado é o primeiro sinal de comprometimento.

**Pacotes instalados manualmente** (`apt-mark showmanual`): base `ubuntu-minimal`,
`ubuntu-server` e `ubuntu-standard`; acesso remoto com `openssh-server` e
`openssh-sftp-server`; `python3-*` e `tcl` sustentam o provisionamento. Nenhum servidor
web, banco de dados ou ambiente gráfico.

**Remoção com justificativa:**

```bash
sudo apt-get -s remove --purge usb-modeswitch usb-modeswitch-data   # simulação
sudo apt-get remove --purge -y usb-modeswitch usb-modeswitch-data    # efetiva
```

`usb-modeswitch` e `usb-modeswitch-data` alternam modems USB 3G/4G entre modo de
armazenamento e modo modem. Em uma VM não existe esse hardware, e os pacotes instalam
regras udev que executam como root em resposta a um evento físico externo. Remover
reduz superfície sem retirar funcionalidade. Resultado: 239 kB liberados, 2 pacotes
purgados.

## 4. Etapa 2 — Acesso administrativo e SSH

A conta `vagrant` (padrão da box, senha pública) não serve para administrar. Foi criada
uma identidade nominal:

```bash
sudo adduser sergio
sudo usermod -aG sudo sergio
groups sergio        # sergio : sergio sudo
```

Autenticação por chave **Ed25519** — cerca de 128 bits de segurança com chave de 256
bits, assinaturas curtas e sem a fragilidade de geração de primos do RSA. A privada fica
no host com passphrase; a pública vai para o servidor com permissões restritivas
(`StrictModes` recusa chave em arquivo permissivo):

```bash
sudo install -d -o sergio -g sergio -m 700 /home/sergio/.ssh
sudo -u sergio tee /home/sergio/.ssh/authorized_keys   # colar a chave pública
# ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINail0jgL/m/3zVNEUZCZYkGyl4yHtPJnvZvnZ6CRUjC sergio@hardening-lab
```

O login por chave foi validado **antes** de desabilitar a senha — a ordem inversa seria
lockout do administrador.

```bash
sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak
sudo sed -i -E 's/^#?PermitRootLogin .*/PermitRootLogin no/; \
                s/^#?MaxAuthTries .*/MaxAuthTries 3/; \
                s/^#?PasswordAuthentication .*/PasswordAuthentication no/' /etc/ssh/sshd_config
echo "AllowUsers sergio" | sudo tee -a /etc/ssh/sshd_config
sudo sshd -t && sudo systemctl reload ssh
```

| Diretiva | Valor | Por que reduz risco |
|---|---|---|
| `PermitRootLogin` | `no` | O root deixa de ser identidade autenticável; elimina o alvo mais previsível de força bruta e obriga ação nominal via `sudo`. |
| `PasswordAuthentication` | `no` | Remove a senha como vetor: não há o que adivinhar, vazar ou reutilizar. A chave privada não trafega nem existe no servidor. |
| `MaxAuthTries` | `3` | Limita tentativas por conexão, reduz a janela de força bruta e gera log cedo — insumo para o Fail2ban. |
| `AllowUsers` | `sergio` | Allowlist de identidade: qualquer outra conta é recusada mesmo com credencial válida. Negação por padrão na autenticação. |

Validação no **estado carregado pelo daemon**, não no arquivo:

```bash
sudo sshd -T | grep -E "^(permitrootlogin|passwordauthentication|maxauthtries|allowusers)"
# maxauthtries 3 / permitrootlogin no / passwordauthentication no / allowusers sergio
```

> **Achado:** `/etc/ssh/sshd_config.d/60-cloudimg-settings.conf` já trazia
> `PasswordAuthentication no`. O `Include` fica no topo do arquivo principal e diretivas
> incluídas têm precedência (*first obtained value*). Editar só o arquivo principal não
> garante nada — daí a obrigatoriedade do `sshd -T`.

**Contraprovas:**

```powershell
ssh -p 2222 -o PreferredAuthentications=password -o PubkeyAuthentication=no sergio@127.0.0.1
# sergio@127.0.0.1: Permission denied (publickey).

ssh -p 2222 -i $env:USERPROFILE\.ssh\hardening-labv root@127.0.0.1
# root@127.0.0.1: Permission denied (publickey).
```

## 5. Etapa 3 — Firewall (UFW)

Política montada na ordem correta — negar por padrão, liberar exceções — e a porta 22
liberada **antes** de habilitar, para não cortar o acesso:

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw enable
sudo ufw status verbose
```

| Item | Configuração | Justificativa |
|---|---|---|
| Entrada | `deny` | tudo que não foi autorizado é descartado |
| Saída | `allow` | necessária para DNS, NTP e repositórios APT |
| `22/tcp` | `ALLOW IN` (IPv4 e IPv6) | única porta de administração |
| Roteado | `disabled` | a VM não é roteador; forward seria um pivô de rede |
| Log | `on (low)` | registra bloqueios sem volume excessivo |

**Prova (do host, pela rede privada):**

```powershell
Test-NetConnection 192.168.33.20 -Port 22   # TcpTestSucceeded : True
Test-NetConnection 192.168.33.20 -Port 80   # TcpTestSucceeded : False (~20s)
```

```bash
sudo tail -n 10 /var/log/ufw.log
# [UFW BLOCK] ... SRC=192.168.33.1 DST=192.168.33.20 DPT=80 PROTO=TCP
```

O timeout na porta 80 é a assinatura de um firewall que **descarta** em vez de
**rejeitar**. E atenção: `2222` é a porta do host (VirtualBox); a regra do UFW vale para
a `22` dentro da VM.

## 6. Etapa 4 — Fail2ban

O firewall é estático — decide por porta e origem. O Fail2ban adiciona a camada
comportamental: lê o log, reconhece o padrão de falha e bloqueia temporariamente.

```bash
sudo apt-get update && sudo apt-get install -y fail2ban
sudo tee /etc/fail2ban/jail.local <<'EOF'
[sshd]
enabled  = true
port     = ssh
logpath  = /var/log/auth.log
maxretry = 3
findtime = 10m
bantime  = 1h
EOF
sudo systemctl restart fail2ban
```

| Parâmetro | Valor | Significado |
|---|---|---|
| `maxretry` | 3 | falhas toleradas antes do ban |
| `findtime` | 10m | janela em que as falhas são contadas |
| `bantime` | 1h | duração do bloqueio (temporário: não pune usuário legítimo para sempre) |
| `logpath` | `/var/log/auth.log` | fonte dos eventos |

**Teste real** (4 tentativas com usuário inexistente, do host pela rede privada):

```powershell
1..4 | ForEach-Object { ssh -p 22 -o ConnectTimeout=3 intruso@192.168.33.20 }
```

```bash
sudo fail2ban-client status sshd
# |- Currently failed: 4
# |- Currently banned: 1
# `- Banned IP list:   192.168.33.1

sudo fail2ban-client set sshd unbanip 192.168.33.1   # limpeza após o teste
```

O login legítimo a partir do IP banido resultou em `Connection timed out` — o pacote é
descartado antes de chegar ao `sshd`.

> **Dificuldade:** o backend `systemd` exige `python3-systemd`, ausente na instalação
> padrão. Solução: `logpath = /var/log/auth.log` com o rsyslog.

## 7. Etapa 5 — Atualizações automáticas

`unattended-upgrades` já presente (`2.8ubuntu1`). O que importa é confirmar que está
**ativo e restrito a segurança** — instalar tudo automaticamente traria mudança
funcional sem controle.

```bash
cat /etc/apt/apt.conf.d/20auto-upgrades
# APT::Periodic::Update-Package-Lists "1";
# APT::Periodic::Unattended-Upgrade "1";

apt-config dump APT::Periodic
sudo grep -n "Allowed-Origins" -A 7 /etc/apt/apt.conf.d/50unattended-upgrades
```

Origens permitidas: `${distro_id}:${distro_codename}`, `-security` e o canal ESM de
aplicações. Logs em `/var/log/unattended-upgrades/` — no laboratório só havia o de
*shutdown*, porque o timer ainda não havia disparado:

```bash
sudo ls -l /var/log/unattended-upgrades/
sudo unattended-upgrade --dry-run --debug
sudo tail -n 12 /var/log/unattended-upgrades/unattended-upgrades.log
systemctl status apt-daily-upgrade.timer --no-pager   # active (waiting)
```

A execução em `--dry-run` foi escolha consciente: havia ~120 pacotes pendentes e aplicar
de verdade mudaria o estado do laboratório no meio da atividade. A simulação prova que o
serviço executa, lê a política e grava log.

## 8. Etapa 6 — Princípio do menor privilégio

```bash
sudo -l
# User sergio may run the following commands on hardening-lab:
#     (ALL : ALL) ALL

sudo install -d -o sergio -g sergio -m 700 /srv/restrito
echo "conteudo confidencial do projeto" > /srv/restrito/arquivo.txt   # sem sudo
sudo ls -la /srv/restrito          # drwx------ sergio sergio
sudo -u vagrant ls /srv/restrito   # Permission denied
```

**Redução de risco em três camadas:**

1. **Root sem login direto** — toda ação privilegiada é nominal, via `sudo`, e fica
   registrada no `auth.log`. A diferença entre "alguém fez" e "o root fez".
2. **Escopo no sistema de arquivos** — `700` significa `rwx` para o dono e nada para
   grupo e demais. Um processo comprometido com outro UID não lê o conteúdo: defesa
   contra movimento lateral.
3. **Conta padrão fora do caminho** — `vagrant` deixa de ser via de administração.

## 9. Etapa 7 — Auditoria com Lynis

Executado **antes** de qualquer alteração (linha de base) e novamente ao final. Sem o
"antes", um índice de 63 não significa nada.

| Métrica | Antes | Depois | Variação |
|---|---|---|---|
| **Hardening index** | **59** | **63** | **+4** |
| Testes executados | 254 | 255 | +1 |
| Warnings | 2 | 1 | −1 |
| Suggestions | 49 | 48 | −1 |
| Componente Firewall | `[X]` ausente | `[V]` ativo | resolvido |
| Componente Malware scanner | `[X]` | `[X]` | fora do escopo |
| Fail2ban | não instalado | `jail.local` ativa | resolvido |

**O que as medidas resolveram**

| Achado (baseline) | Situação final | Etapa |
|---|---|---|
| `FIRE-4512` — firewall sem regras | `[ACTIVE]`, ruleset não vazio | 3 |
| Fail2ban ausente / IDS-IPS não encontrado | instalado, jail `ENABLED`, `[FOUND]` | 4 |
| `SSH-7408` — `MaxAuthTries` 6 | `MaxAuthTries 3 [OK]` | 2 |
| SSH — `AllowUsers` não definido | `AllowUsers [FOUND]` | 2 |
| `PKGS-7392` — pacotes vulneráveis | permanece (warning) | depende do upgrade real |

**Por que subiu "só" 4 pontos:** o Lynis pondera ~250 testes e a maior parte do que resta
está fora do escopo — sysctl de kernel, partições separadas, senha no GRUB, `auditd`,
`sysstat`, integridade de arquivos, scanner de malware. As quatro medidas do enunciado
resolveram itens de peso alto (firewall e proteção contra força bruta).

**Recomendações do Lynis (importância e status)**

1. **`PKGS-7392` — pacotes vulneráveis.** *Importância: alta.* Uma CVE conhecida em
   biblioteca instalada é o caminho mais curto entre atacante e host. *Status:* **não
   implementada** — o `unattended-upgrades` está habilitado, mas a correção depende da
   execução real, simulada por decisão de escopo.
2. **`SSH-7408` — endurecimento adicional do SSH.** *Importância: média.* Restam
   `X11Forwarding`, `AllowTcpForwarding`, `MaxSessions` e `LogLevel`. Encaminhamento
   transforma o canal SSH em túnel para a rede interna — a diferença entre um shell e um
   pivô. *Status:* **parcialmente implementada**.
3. **`ACCT-9628` / `KRNL-6000` — `auditd` e parâmetros de kernel.** *Importância: alta em
   resposta a incidente.* O `auditd` registra chamadas de sistema e alteração de
   arquivos; sem ele, uma invasão deixa rastro apenas parcial. Os sysctl do perfil
   (`kernel.kptr_restrict=2`, `net.ipv4.conf.all.rp_filter=1`) reduzem vazamento de
   informação e ataques de roteamento. *Status:* **não implementada** — exige teste de
   regressão (`kernel.modules_disabled=1`, por exemplo, impede carregar módulo depois da
   inicialização).
4. **`FINT-4350` — integridade de arquivos (AIDE).** *Importância: média-alta.* Detecta
   alteração não autorizada em binários — sinal clássico de persistência. *Status:*
   **não implementada**, fora do escopo.

## 10. Evidências

Todos os prints mostram **comando e resultado na mesma tela** — print só de comando não
comprova nada. Arquivos em `evidencias/`.

| Etapa | Arquivos |
|---|---|
| 1 | `etapa1-ss-tulpn` · `etapa1-processos` · `etapa1-pacotes` · `etapa1-remocao-pacote` |
| 2 | `etapa2-adduser` · `etapa2-grupos` · `etapa2-sshd-config` · `etapa2-sshd-efetivo` · `etapa2-senha-negada` · `etapa2-root-negado` |
| 3 | `etapa3-ufw-status` · `etapa3-porta22` · `etapa3-porta80` · `etapa3-ufw-block` |
| 4 | `etapa4-fail2ban-status` · `etapa4-fail2ban-bloqueio` · `etapa4-ip-bloqueado` |
| 5 | `etapa5-auto-upgrades` · `etapa5-origens` · `etapa5-log-arquivos` · `etapa5-log-conteudo` · `etapa5-timer` |
| 6 | `etapa6-sudo-l` · `etapa6-permissoes` · `etapa6-acesso-negado` |
| 7 | `etapa7-lynis-antes` · `etapa7-lynis-depois` · `lynis-antes-report.dat` · `lynis-depois-report.dat` |

## 11. Pesquisa complementar

### 11.1 Diferença entre UFW, iptables e nftables

Os três operam sobre o mesmo mecanismo do kernel, o **netfilter**, em camadas diferentes.
O **iptables** é a interface legada de espaço de usuário, organizada em tabelas e
cadeias; é verboso e aplicado regra a regra, sem transação. O **nftables** é o framework
que o substituiu (kernel ≥ 3.13, padrão nas distribuições atuais): sintaxe declarativa,
conjuntos (*sets*) para agrupar endereços e portas, IPv4/IPv6/ARP/bridge no mesmo
conjunto de regras e aplicação **atômica** — ou entra tudo, ou não entra nada, sem o
estado intermediário inseguro de uma sequência de comandos. O **UFW** não é um firewall
novo: é um *front-end* que traduz comandos simples em regras no backend. Em resumo: UFW
é a camada de uso, iptables é a interface legada e nftables é o framework moderno.
Nesta atividade o UFW foi usado como camada de gestão.

### 11.2 Por que autenticação por chave em vez de senha

A senha é um segredo **compartilhável e reutilizável**: pode ser adivinhada, vazada em
outro site e reaproveitada (*credential stuffing*) ou capturada por engenharia social. A
chave privada não sai do cliente; o servidor guarda apenas a pública. A autenticação
prova a posse da privada por **desafio e assinatura**, sem transmitir segredo algum — não
há senha trafegada nem hash armazenado. O Ed25519 oferece ~128 bits de segurança
efetiva, tornando força bruta inviável. A chave ainda pode ser protegida por passphrase,
revogada individualmente (uma linha do `authorized_keys`), rotacionada sem afetar os
demais e restrita por opções como `from=`, `command=` e `no-port-forwarding`.

### 11.3 Função do Fail2ban e complemento ao firewall

O firewall decide por **porta e origem**, de forma estática: não sabe se um IP falhou 300
vezes em um minuto. O Fail2ban é **reativo e comportamental**: lê os logs, aplica filtros
(regex) para reconhecer falhas e, ao ultrapassar o limiar, insere regra temporária de
bloqueio no backend do firewall. Complementa porque acrescenta inteligência baseada em
evento onde o firewall só tem regra fixa; porque o bloqueio é temporário (`bantime`), sem
punir permanentemente um usuário legítimo; e porque reduz a janela de força bruta e o
volume de log de varredura automatizada.

### 11.4 Importância das atualizações automáticas de segurança

A maior parte dos comprometimentos explora vulnerabilidade **já corrigida** pelo
fabricante. A janela de exposição é o tempo entre a publicação da correção e a aplicação
— e é essa janela que a automação fecha. Também remove a dependência de disciplina humana
(o patch não deixa de ser aplicado por esquecimento), mantém cadência previsível com
**registro auditável** e, quando restrita ao repositório de segurança, evita mudança
funcional inesperada.

### 11.5 O que significa o princípio do menor privilégio

Cada identidade, serviço ou processo deve receber **apenas as permissões necessárias**
para sua função, pelo **tempo necessário** e no **menor escopo possível**. Reduz a
superfície de ataque e o impacto (*blast radius*): um processo invadido não consegue mais
do que sua permissão permitia. Aplicado aqui com root sem login, `AllowUsers`, `sudo`
auditável e `/srv/restrito` em 700. Complementos usuais: contas de serviço sem shell,
negação por padrão, separação de funções e revisão periódica de acessos.

### 11.6 Importância de ferramentas de auditoria como o Lynis

Executam centenas de testes padronizados (referência CIS) e transformam configuração em
**evidência objetiva e mensurável**, como o Hardening Index. Permitem **comparação
antes/depois**, tornando o hardening verificável em vez de declarado; encontram desvios
que a revisão manual não vê (permissões, parâmetros de kernel, banners, políticas de
senha, serviços desnecessários). Não corrigem nada: **priorizam**. Devem ser combinadas
com SCA, varredura de vulnerabilidade e monitoramento contínuo.

### 11.7 Medidas de senha via módulos PAM

O PAM é a camada de autenticação do Linux e permite empilhar políticas sem alterar as
aplicações:

- **`pam_pwquality`** (sucessor do `pam_cracklib`) — comprimento mínimo, classes de
  caracteres, verificação de dicionário e de senha trivial.
- **`pam_pwhistory`** — impede reutilização das últimas senhas.
- **`pam_faillock`** (ou `pam_tally2`) — bloqueia a conta após N falhas; proteção local,
  independente de rede, que complementa o Fail2ban.
- **`pam_unix` + `login.defs`** — hash forte (yescrypt/SHA-512) e número de rodadas
  (`SHA_CRYPT_MIN_ROUNDS`), encarecendo a quebra offline.
- **Validação contra listas de senhas vazadas** — impede o uso de credencial já
  comprometida na troca.
- **MFA** com `pam_google_authenticator` ou `pam_u2f` — segundo fator, cobrindo o caso em
  que a senha já vazou.

## 12. Conclusão

As sete etapas foram executadas e comprovadas no ambiente isolado, na ordem que reduz
risco de lockout: inventário → auditoria de linha de base → acesso por chave validado
antes de desabilitar senha → firewall liberando a porta de administração antes de ser
habilitado → auditoria comparativa. O índice do Lynis subiu de **59 para 63**, o
firewall passou de ausente para ativo e o Fail2ban deixou de ser item faltante. Mais
relevante que o número: cada diretiva obrigatória foi confirmada no **estado carregado do
daemon**, e as contraprovas (senha recusada, root recusado, porta não autorizada
descartada, IP banido sem acesso) provam que as medidas funcionam — não apenas que foram
escritas em um arquivo.

### Melhorias que eu aplicaria a seguir

- Executar a atualização real dos pacotes pendentes (maior ganho imediato; resolve `PKGS-7392`).
- Instalar `auditd` e AIDE para detectar alteração em binários críticos.
- Aplicar o perfil de sysctl recomendado, com teste de regressão.
- Senha no GRUB e partições separadas para `/home`, `/tmp` e `/var` com `nodev,nosuid,noexec`.
- Endurecer o SSH além do exigido: `X11Forwarding no`, `AllowTcpForwarding no`,
  `MaxSessions 2`, `LogLevel VERBOSE`.
- Política de senha via PAM (`pam_pwquality` + `pam_pwhistory`) e MFA para administração.
- Remover/desabilitar `vagrant` e trocar a porta padrão do SSH (reduz ruído, não risco
  real — a autenticação por senha já foi eliminada).
- Automatizar a auditoria (Lynis periódico) e versionar os relatórios para acompanhar
  tendência do índice.

### Dificuldades encontradas

- **Fail2ban não estava instalado** e o primeiro `jail.local` foi escrito em diretório
  inexistente. Lição: verificar o pacote antes de editar sua configuração.
- **Backend `systemd`** do Fail2ban exige `python3-systemd`, ausente na instalação padrão;
  solução com `logpath = /var/log/auth.log` e rsyslog.
- **Log do `unattended-upgrades` inexistente** porque o timer nunca havia disparado;
  gerado com `--dry-run --debug`, sem aplicar 120 pacotes pendentes.
- **Precedência de configuração no SSH**: `60-cloudimg-settings.conf` já trazia
  `PasswordAuthentication no` e o `Include` no topo vence o resto do arquivo — daí validar
  com `sshd -T` e não apenas com `grep`.
- **Risco de banir o próprio acesso**: um ban no caminho NAT (`10.0.2.2`) derrubaria a
  administração; por isso os testes de bloqueio foram feitos pela interface host-only.
- **Diferença entre 22 e 2222**: a porta do encaminhamento do VirtualBox não é a porta do
  UFW dentro da VM.

## 13. Referências

- Ubuntu Server — Security: <https://ubuntu.com/server/docs/security-introduction>
- `man 5 sshd_config` — <https://man.openbsd.org/sshd_config>
- Ubuntu Community — UFW: <https://help.ubuntu.com/community/UFW>
- Fail2ban Wiki: <https://github.com/fail2ban/fail2ban/wiki>
- Ubuntu — AutomaticSecurityUpdates: <https://help.ubuntu.com/community/AutomaticSecurityUpdates>
- Lynis Documentation: <https://cisofy.com/documentation/lynis/>
- CIS Ubuntu Linux Benchmark · NIST SP 800-123
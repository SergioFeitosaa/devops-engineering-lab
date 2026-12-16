# 🧪 Test-Infra Lab — Docker + Vagrant + Ansible + Testinfra

Atividade prática de DevOps: provisionamento de uma VM Linux com Ansible
executado a partir de um container, validada com Testinfra.

## 📌 Objetivo

Demonstrar a separação entre **Control Node** e **Managed Node**:

- **Control Node:** container Docker com SO Linux, Ansible Core, cliente SSH,
  Python, Pytest e Testinfra.
- **Managed Node:** VM Ubuntu provisionada pelo Vagrant, que recebe as
  configurações via SSH.
- **Validação:** Testinfra consulta a infraestrutura remotamente por SSH.

## 🏗️ Arquitetura

```text
Windows (host)
│
├── Docker Desktop
│   └── container ansible-lab  ──── SSH (2222) ────┐
│       (Control Node)                             │
│       Ansible / SSH / Python / Pytest            │
│                                                  ▼
└── VirtualBox + Vagrant ─────────────────► VM Ubuntu 22.04 (web-node)
                                              (Managed Node)
                                              Apache :80 → host :8080
```

Fluxo de execução:

1. Windows executa o Docker (container com Ansible).
2. Windows executa o Vagrant (VM Ubuntu no VirtualBox).
3. O container acessa a VM por SSH, através do `host.docker.internal`.
4. O playbook instala e configura o Apache na VM.
5. O Testinfra valida a infraestrutura por SSH.

## 📋 Pré-requisitos

| Ferramenta | Versão validada |
|---|---|
| Windows | 10/11 com PowerShell |
| Docker Desktop | engine 29.4.3 (Linux containers) |
| VirtualBox | 7.2 |
| Vagrant | 2.4.x |
| Box | ubuntu/jammy64 (Ubuntu 22.04.5 LTS) |

## 📁 Estrutura

```text
test-infra_lab/
├── Dockerfile          # Control Node (Ansible, SSH, Python, Pytest, Testinfra)
├── .dockerignore
├── Vagrantfile         # Managed Node (VM Ubuntu + port forwards)
├── inventory.ini       # Conexão SSH usada pelo Ansible
├── playbook.yaml       # Configuração do Apache na VM
├── tests/
│   └── test_web.py     # Testes de infraestrutura (Testinfra)
└── README.md
```

## ▶️ Execução passo a passo

Todos os comandos são executados no Windows (PowerShell), na pasta `test-infra_lab`.

### Fase 1 — Control Node (container com Ansible)

```powershell
docker build -t ansible-lab:1.0 .
docker run -d --name ansible-lab -v "${PWD}:/lab" -w /lab ansible-lab:1.0
```

Validação das ferramentas exigidas:

```powershell
docker exec ansible-lab bash -c "python3 --version; pytest --version; ansible --version"
```

### Fase 2 — Managed Node (VM via Vagrant)

```powershell
vagrant up
vagrant status
```

Portas encaminhadas: `22 (guest) -> 2222 (host)` e `80 (guest) -> 8080 (host)`.

### Fase 3 — Comunicação SSH entre container e VM

```powershell
docker exec ansible-lab bash -c "cp /lab/.vagrant/machines/default/virtualbox/private_key /tmp/vagrant_key && chmod 600 /tmp/vagrant_key"
```

```powershell
docker exec ansible-lab bash -c "mkdir -p /root/.ssh && chmod 700 /root/.ssh && ssh-keyscan -p 2222 192.168.65.254 > /root/.ssh/known_hosts 2>/dev/null"
```

```powershell
docker exec ansible-lab ssh -i /tmp/vagrant_key -p 2222 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null vagrant@host.docker.internal hostname
```

Resultados validados: `web-node`, usuário `vagrant`, `Ubuntu 22.04.5 LTS`.

### Fase 4 — Inventário Ansible

```powershell
docker exec ansible-lab ansible web -i /lab/inventory.ini -m ping
```

Retorno esperado: `web-node | SUCCESS => { "ping": "pong" }`.

### Fase 5 — Playbook (Apache na VM)

```powershell
docker exec ansible-lab ansible-playbook -i /lab/inventory.ini /lab/playbook.yaml
```

O playbook executa, nesta ordem: atualização do cache de pacotes, atualização dos
pacotes instalados, instalação do `apache2`, início e habilitação do serviço no
boot, e publicação da página `index.html`.

Validação pelo navegador do Windows: <http://localhost:8080>

### Fase 6 — Testes com Testinfra

```powershell
docker exec ansible-lab pytest /lab/tests/test_web.py --hosts="ssh://vagrant@192.168.65.254:2222" --ssh-identity-file=/tmp/vagrant_key -v
```

Saída obtida:

```text
tests/test_web.py::test_apache_instalado PASSED
tests/test_web.py::test_apache_ativo PASSED
tests/test_web.py::test_apache_habilitado PASSED
tests/test_web.py::test_porta_http PASSED
tests/test_web.py::test_pagina_inicial PASSED
tests/test_web.py::test_conteudo_html PASSED
============================== 6 passed ==============================
```

## 🔎 Explicação dos arquivos

| Arquivo | Papel |
|---|---|
| `Dockerfile` | Cria o Control Node: Ubuntu 22.04 + Ansible Core + OpenSSH + Python + Pytest + Testinfra. O `CMD ["sleep","infinity"]` mantém o container vivo para uso com `docker exec` e para o volume refletir o projeto. |
| `Vagrantfile` | Cria a VM `web-node` (ubuntu/jammy64) e publica as portas 22→2222 e 80→8080 com `host_ip: "0.0.0.0"`, permitindo que o container alcance a VM pela rede do host. |
| `inventory.ini` | Define o host `web` com as variáveis oficiais de conexão SSH do Ansible: `ansible_host`, `ansible_port`, `ansible_user`, `ansible_ssh_private_key_file` e `ansible_python_interpreter`. |
| `playbook.yaml` | Declara o estado desejado da VM: pacotes atualizados, Apache instalado, serviço ativo e habilitado, página HTML publicada. |
| `tests/test_web.py` | Verifica o estado real da infraestrutura por SSH (pacote, serviço, porta, arquivo e resposta HTTP). |

## ⚠️ Decisões técnicas e problemas resolvidos

- **IP estável para o Testinfra:** `getent hosts host.docker.internal` resolve
  primeiro para IPv6 (`fdc4:...`), e o Testinfra usa o binário `ssh`. Por isso a
  conexão dos testes usa o IPv4 do host gateway (`192.168.65.254`), obtido com:
  `docker exec ansible-lab getent ahostsv4 host.docker.internal`.
- **Host key do laboratório:** o `known_hosts` do container é registrado via
  `ssh-keyscan`, em vez de desabilitar verificação de chave no Dockerfile. Não é
  boa prática embutir `StrictHostKeyChecking=no` permanente na imagem.
- **`--ssh-extra-args` não utilizado:** no pytest-testinfra 10.2.2 a opção é
  registrada, mas não é repassada ao backend (`plugin.py` não a envia em
  `get_hosts`). Por isso a solução adotada é o `ssh-keyscan`.
- **Porta 8080:** se outro serviço local ocupar a porta, o `vagrant up` falha ao
  encaminhar. Foi liberada parando temporariamente o container que a utilizava.
- **Versão do Ansible fixada** em `ansible-core>=2.16,<2.18` porque versões 2.18+
  exigem Python 3.11+, e o Ubuntu 22.04 disponibiliza Python 3.10.
- **Aviso de Guest Additions** (6.0.0 × VirtualBox 7.2) é irrelevante aqui: a
  pasta compartilhada `/vagrant` não é usada pelo laboratório.

## 🧾 Evidências

As capturas de tela da execução estão em [`docs/evidencias/`](./docs/evidencias/).

## 👤 Autor

Sergio Feitosa — atividade prática de DevOps.
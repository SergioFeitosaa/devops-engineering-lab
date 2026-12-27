<div align="center">

# ⚙️ DevOps Engineering Lab

**Infraestrutura, containers, automação e segurança — do provisionamento da VM ao handshake TLS.**

10 laboratórios documentados, cada um com comandos reproduzíveis, evidências de execução e registro das decisões técnicas.

![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?style=for-the-badge&logo=terraform&logoColor=white)
![Ansible](https://img.shields.io/badge/Ansible-EE0000?style=for-the-badge&logo=ansible&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)
![Nginx](https://img.shields.io/badge/Nginx-009639?style=for-the-badge&logo=nginx&logoColor=white)
![OpenSSL](https://img.shields.io/badge/OpenSSL-721412?style=for-the-badge&logo=openssl&logoColor=white)
![Vagrant](https://img.shields.io/badge/Vagrant-1868F2?style=for-the-badge&logo=vagrant&logoColor=white)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Sergio_Feitosa-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/sergiofeitosa2/)

</div>

---

## 📌 O que é este repositório

Este é meu **laboratório prático de Engenharia DevOps**: um ambiente onde teoria vira implementação executável,
versionada e documentada. Cada pasta é um laboratório independente que responde a uma pergunta concreta de
infraestrutura — *como endurecer um servidor Linux? como publicar HTTPS de verdade? como automatizar a
configuração de uma VM? como declarar infraestrutura como código?*

O padrão de entrega é sempre o mesmo:

- **comandos reproduzíveis** — qualquer pessoa consegue refazer o laboratório do zero;
- **evidência de execução** — captura com o comando *e* o resultado, não apenas a conclusão;
- **decisão técnica registrada** — o *porquê* de cada escolha, não só o *como*;
- **segredos fora do Git** — chaves privadas, `.env` e credenciais nunca são versionados.

Todos os ambientes rodam localmente em Windows com Docker Desktop e VirtualBox/Vagrant — o que mantém o
laboratório reproduzível e sem custo de cloud.

---

## 🚀 Comece por aqui

Se você tem pouco tempo, estes três laboratórios mostram melhor o conjunto:

| # | Laboratório | Por que olhar |
|---|---|---|
| 1 | [Hardening e auditoria de servidor Linux](./linux/atividade-hardening-auditoria/) | Auditoria antes/depois com Lynis (59 → 63), SSH por chave, UFW, Fail2ban e menor privilégio |
| 2 | [HTTPS com OpenSSL e Nginx](./docker/https-lab/) | Certificado X.509 próprio, redirect 301, somente TLS 1.2/1.3 e handshake verificado |
| 3 | [Ansible + Testinfra](./test-infra_lab/) | Control node em container provisionando uma VM e validando o resultado com testes |

---

## 🧭 Laboratórios

### Segurança e hardening

| Laboratório | O que demonstra | Stack |
|---|---|---|
| [Hardening e auditoria de servidores Linux](./linux/atividade-hardening-auditoria/) | Inventário de serviços, remoção de pacote vulnerável, SSH com chave Ed25519 e `PermitRootLogin no`, UFW, Fail2ban, `unattended-upgrades`, menor privilégio e auditoria Lynis antes/depois | Vagrant, Ubuntu 22.04, OpenSSH, UFW, Fail2ban, Lynis |
| [Hardening de container](./docker/atividade-hardening-container/) | Redução de superfície de ataque em aplicação Node.js: usuário não-root, `.dockerignore`, limites de CPU e memória, portas expostas ao mínimo e configuração sensível via variáveis de ambiente | Docker, Docker Compose, Node.js |
| [HTTPS com OpenSSL e Nginx](./docker/https-lab/) | Certificado autoassinado com SAN, Nginx servindo TLS 1.2/1.3, redirecionamento permanente de HTTP para HTTPS e validação de handshake | OpenSSL, Nginx, Docker Compose |

### Containers e orquestração

| Laboratório | O que demonstra | Stack |
|---|---|---|
| [Site web com Debian e Apache](./docker/atividade-site-apache/) | Construção de imagem própria, instalação do Apache e publicação de aplicação HTML com mapeamento de portas | Docker, Debian, Apache |
| [Kubernetes com Minikube](./kubernetes/) | Deploy de aplicação em Pod, exposição por Service NodePort, arquitetura documentada em diagrama e gerenciamento via `kubectl` | Kubernetes, Minikube, kubectl |

### Infraestrutura como código

| Laboratório | O que demonstra | Stack |
|---|---|---|
| [Terraform — AWS](./terraform/aws/) | Provider, recurso de bucket S3, variáveis e outputs, validação local do plano | Terraform, AWS |
| [Terraform — Google Cloud](./terraform/google-cloud/) | Rede VPC declarativa com `terraform.tfvars`, data sources e outputs | Terraform, GCP |

> Ambos foram validados localmente (`fmt`, `validate`, `plan`), **sem provisionamento real** na cloud.

### Automação e provisionamento

| Laboratório | O que demonstra | Stack |
|---|---|---|
| [Cloud-Init](./cloud-init/) | Provisionamento declarativo de VM Ubuntu: usuário com sudo, chave SSH, Docker e Nginx publicando página, tudo na primeira inicialização | Cloud-Init, Vagrant, VirtualBox, Nginx |
| [Test-Infra Lab](./test-infra_lab/) | Separação entre Control Node (container) e Managed Node (VM), playbook Ansible via SSH e validação de infraestrutura com Testinfra | Ansible, Testinfra, Pytest, Vagrant, Docker |

### CI/CD e gestão de segredos

| Laboratório | O que demonstra | Stack |
|---|---|---|
| [GitHub Secrets](./github/atividade-github-secrets/) | Remoção de valor sensível do YAML, uso de Repository Secret como variável de ambiente e execução de pipeline sem expor o conteúdo nos logs | GitHub Actions, Node.js |

---

## ⭐ Resultados que valem registro

**Hardening de servidor Linux — auditoria com Lynis**

| Indicador | Antes | Depois |
|---|---|---|
| Hardening index | 59 | **63** |
| Warnings | 2 | 1 |
| Suggestions | 49 | 48 |
| Firewall | não detectado | ativo (UFW) |
| Fail2ban | ausente | ativo e com bloqueio comprovado |

SSH endurecido (`PermitRootLogin no`, `PasswordAuthentication no`, `MaxAuthTries 3`, `AllowUsers sergio`),
diretório restrito com permissão `700` e evidência de banimento do IP atacante pelo Fail2ban.

**HTTPS — validação do handshake**

```text
Protocol: TLSv1.3
Cipher is TLS_AES_256_GCM_SHA384
Verify return code: 18 (self-signed certificate)   # esperado: certificado próprio, sem CA externa
```

**Pipeline GitHub Actions** — workflow executado com sucesso consumindo o segredo como variável de
ambiente, sem imprimir o valor nos logs.

---

## 🛠️ Competências aplicadas

| Área | Práticas |
|---|---|
| **Sistemas Linux** | Hardening de SSH, firewall com UFW, Fail2ban, atualizações automáticas, gestão de usuários e permissões, auditoria com Lynis |
| **Containers** | Dockerfile, imagens enxutas, multi-stage quando aplicável, Docker Compose, volumes somente leitura, usuário não-root, limites de recursos |
| **Orquestração** | Pod, labels, Service NodePort, Minikube, `kubectl` |
| **Infraestrutura como código** | Terraform: providers, resources, variables, data sources, outputs, `plan`/`validate` |
| **Automação de configuração** | Ansible (inventário, playbook, idempotência), Cloud-Init, Vagrant |
| **Testes de infraestrutura** | Testinfra e Pytest validando estado real de serviços, pacotes e portas |
| **CI/CD e segredos** | GitHub Actions, Repository Secrets, variáveis de ambiente, proteção de credenciais |
| **Segurança de aplicação** | TLS 1.2/1.3, X.509, SAN, redirecionamento HTTPS, `try_files` com fallback 404 |
| **Versionamento** | Conventional Commits, branches por atividade, Pull Requests com revisão do próprio histórico, `.gitignore` para chaves e artefatos |

---

## 📁 Organização do repositório

```text
devops-engineering-lab/
├── .github/workflows/          # Pipeline de CI/CD (GitHub Actions)
├── cloud-init/                 # Provisionamento de VM com Cloud-Init
├── docker/
│   ├── atividade-hardening-container/
│   ├── atividade-site-apache/
│   └── https-lab/              # TLS + Nginx + evidências
├── github/
│   └── atividade-github-secrets/
├── kubernetes/                 # Manifestos, diagrama e evidência
├── linux/
│   └── atividade-hardening-auditoria/
├── terraform/
│   ├── aws/
│   └── google-cloud/
├── test-infra_lab/             # Ansible + Testinfra
└── README.md
```

Cada pasta tem seu próprio `README.md` com objetivo, pré-requisitos, comandos executados, resultados e
decisões técnicas. As evidências ficam em `evidencias/` ou `docs/evidencias/`.

---

## 🔍 Transparência sobre o escopo

Prefiro deixar explícito o que cada laboratório **é** e o que ele **não é**:

- Os laboratórios de **Terraform** foram validados localmente com `fmt`, `validate` e `plan`, **sem
  provisionar recursos reais** na AWS ou no Google Cloud — não há credenciais de cloud no repositório.
- O **Kubernetes** roda em Minikube, um cluster local de estudo, e não em cluster gerenciado.
- O certificado do laboratório de **HTTPS** é autoassinado: o alerta do navegador é o comportamento
  esperado e está explicado na documentação, junto com o papel da CA na cadeia de confiança.
- Toda a infraestrutura é reproduzida localmente (Docker Desktop, VirtualBox/Vagrant), priorizando
  baixo custo e repetibilidade.

---

## 🔐 Segurança como prática, não como seção

- **Nenhuma chave privada é versionada.** `.gitignore` cobre `certs/*`, pastas `.vagrant/` e arquivos `.env`.
- **Segredos ficam no GitHub Secrets**, referenciados por `${{ secrets.* }}` — nunca no YAML.
- **Menor privilégio** aplicado de ponta a ponta: `PermitRootLogin no` no SSH, usuário não-root no
  container, permissões `700` em diretório restrito.
- **TLS moderno**: apenas TLS 1.2 e 1.3, com ciphers AEAD.
- **Credenciais de exemplo** aparecem apenas como `.env.example`.

---

## 📈 Próximos passos

- Pipeline de CI com validação automática (`terraform fmt/validate`, `shellcheck`, build de imagem).
- Módulos Terraform reutilizáveis e remote state.
- Kubernetes com `Deployment`, `Ingress` e probes de saúde.
- Scan de vulnerabilidades de imagem (Trivy) integrado ao build.
- Observabilidade com Prometheus e Grafana em ambiente local.

---

## 👨‍💻 Sobre

Sou estudante de **Análise e Desenvolvimento de Sistemas**, construindo competências práticas em DevOps,
automação, cloud e engenharia de software. Este repositório é o registro dessa jornada: cada laboratório é
uma implementação real, com suas decisões, erros encontrados e correções documentadas.

**Objetivo profissional:** atuar em engenharia de software e DevOps, contribuindo para entregas mais
seguras, automatizadas e confiáveis.

---

## 🔗 Contato

- **GitHub:** [@SergioFeitosaa](https://github.com/SergioFeitosaa)
- **LinkedIn:** [sergiofeitosa2](https://www.linkedin.com/in/sergiofeitosa2/)
- **Repositório:** [devops-engineering-lab](https://github.com/SergioFeitosaa/devops-engineering-lab)

---

<div align="center">

*Laboratório em evolução contínua. Cada atividade é um exercício prático documentado conforme seu
estágio de implementação e validação.*

</div>
## Etapa 5 — Atualizações automáticas de segurança

| Item | Valor |
|---|---|
| Pacote | unattended-upgrades 2.8ubuntu1 (já presente na box) |
| Habilitação | /etc/apt/apt.conf.d/20auto-upgrades |
| Origens e opções | /etc/apt/apt.conf.d/50unattended-upgrades |
| Agendamento | apt-daily-upgrade.timer (systemd timer, ativo) |
| Registro | /var/log/unattended-upgrades/unattended-upgrades.log |

Comprovação:
- apt-config dump APT::Periodic → Update-Package-Lists "1" e Unattended-Upgrade "1"
- 50unattended-upgrades contém a origem ${distro_id}:${distro_codename}-security
- systemctl status apt-daily-upgrade.timer → active (waiting), com Trigger agendado
- Execução de verificação: unattended-upgrade --dry-run --debug (modo simulação, sem aplicar)

### Observação
O sistema possui 120 pacotes pendentes de atualização, incluindo 107 de segurança.
A execução real ocorrerá automática e diariamente pelo timer; a simulação foi usada para
preservar o estado do laboratório e comprovar o funcionamento.

Evidências: etapa5-auto-upgrades.png, etapa5-origens.png, etapa5-log-arquivos.png,
etapa5-log-conteudo.png, etapa5-timer.png
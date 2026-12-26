## Etapa 4 — Fail2ban

| Item | Valor |
|---|---|
| Pacote | fail2ban 0.11.2-6 |
| Arquivo de configuração | /etc/fail2ban/jail.local (não se edita jail.conf) |
| Jail | sshd |
| maxretry | 3 |
| findtime | 10m |
| bantime | 1h |
| Fonte de eventos | /var/log/auth.log |

### Teste de bloqueio
4 tentativas de autenticação com usuário inexistente, originadas da máquina hospedeira
(192.168.33.1), a partir da interface host-only (192.168.33.20).

Resultado:
- fail2ban-client status sshd → Total failed: 4 / Currently banned: 1 / Banned IP: 192.168.33.1
- Tentativa de login legítimo por chave a partir do IP banido → "Connection timed out",
  comprovando bloqueio por origem antes de qualquer autenticação.
- Desbanimento manual: fail2ban-client set sshd unbanip 192.168.33.1

### Dificuldade encontrada
A configuração inicial usava backend = systemd, que requer o pacote python3-systemd,
ausente na instalação padrão. A jail não iniciava corretamente. Solução: usar
logpath = /var/log/auth.log, com o rsyslog já ativo no sistema.

Evidências: etapa4-fail2ban-status.png, etapa4-fail2ban-bloqueio.png, etapa4-ip-bloqueado.png
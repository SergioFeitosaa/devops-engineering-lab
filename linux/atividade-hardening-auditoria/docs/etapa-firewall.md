## Etapa 3 — Firewall UFW

| Item | Valor |
|---|---|
| Estado inicial | inactive |
| Política de entrada | deny |
| Política de saída | allow |
| Portas liberadas | 22/tcp |
| Estado final | active, logging low |

Comandos: ufw default deny incoming / ufw default allow outgoing / ufw allow 22/tcp / ufw enable
Comprovação: sudo ufw status verbose

### Testes de funcionamento (a partir do Windows, rede host-only 192.168.33.1)
- Porta 22: TcpTestSucceeded True (liberada)
- Porta 80: TcpTestSucceeded False, com timeout de ~20 s — comportamento "filtered",
  indicando descarte pelo firewall e não ausência de serviço.
- Log do servidor: [UFW BLOCK] ... SRC=192.168.33.1 DST=192.168.33.20 PROTO=TCP DPT=80

Evidências: etapa3-ufw-status.png, etapa3-porta22.png, etapa3-porta80.png, etapa3-ufw-block.png
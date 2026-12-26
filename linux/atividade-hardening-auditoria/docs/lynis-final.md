## Recomendações do Lynis (análise)

1. PKGS-7392 — pacotes vulneráveis. **Não implementada.**
   Importância: CVE conhecida em pacote instalado é o caminho mais curto para
   comprometer o host. O sistemas tem 120 pacotes pendentes (107 de segurança).
   Motivo: a correção real depende da execução do unattended-upgrades, habilitado
   mas executado apenas em modo de simulação neste laboratório.

2. SSH-7408 — endurecer SSH (MaxSessions, X11Forwarding, AllowTcpForwarding, LogLevel).
   **Parcialmente implementada.** MaxAuthTries e AllowUsers foram aplicados; as demais
   diretivas ficaram fora do escopo definido pelo edital, mas são pertinentes: X11Forwarding
   e AllowTcpForwarding ampliam o uso do canal SSH como pivô de rede.

3. ACCT-9628 / KRNL-6000 — auditd e parâmetros de kernel (sysctl).
   **Não implementada.** Importância: auditd registra eventos de sistema para investigação
   forense; os sysctl do perfil (ex.: kernel.kptr_restrict=2, net.ipv4.conf.all.rp_filter=1)
   reduzem exposição de informação do kernel e ataques de roteamento. Exigem mudanças fora
   do escopo desta atividade e testes de regressão.
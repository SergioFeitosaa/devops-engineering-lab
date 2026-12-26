## Etapa 6 — Princípio do menor privilégio

| Item | Valor |
|---|---|
| Usuário administrativo | sergio (grupo sudo) |
| Acesso direto ao root | bloqueado (PermitRootLogin no e AllowUsers sergio) |
| Diretório restrito | /srv/restrito |
| Dono/grupo | sergio:sergio |
| Permissão | 700 (drwx------) |
| Outro usuário | vagrant → Permission denied |

Comprovação:
- sudo -l → privilégios administrativos do usuário sergio
- ls -la /srv/restrito → drwx------ sergio sergio
- ls -la /srv/restrito como vagrant (ou sudo -u vagrant) → Permission denied

### Por que isso reduz risco
Ações administrativas deixam de ser anônimas: com root direto desabilitado, cada ação
privilegiada é executada como sergio via sudo, o que gera registro nominal no auth.log.
O diretório 700 impede leitura por qualquer outro usuário ou processo comprometido,
mesmo que ele consiga execução de código com outro UID (defesa contra movimento lateral).

Evidências: etapa6-permissoes.png, etapa6-acesso-negado.png, etapa6-sudo-l.png
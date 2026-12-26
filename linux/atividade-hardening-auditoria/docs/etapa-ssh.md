## Teste de autenticação por chave (antes do hardening)

Comando executado no Windows:
ssh -p 2222 -i $env:USERPROFILE\.ssh\hardening-labv -o PreferredAuthentications=publickey sergio@127.0.0.1

Resultado: login em sergio@hardening-lab sem uso de senha (apenas chave + passphrase).
Observação: a opção PreferredAuthentications=publickey desabilita a autenticação por
senha durante o teste, garantindo que o acesso ocorreu exclusivamente por chave.

Evidência: evidencias/etapa2-login-chave.png

## Configurações aplicadas em /etc/ssh/sshd_config

| Diretiva | Valor aplicado | Motivo |
|---|---|---|
| PermitRootLogin | no | root nunca acessa diretamente por SSH; ações administrativas passam por usuário nominal (rastreável) |
| PasswordAuthentication | no | elimina ataque de força bruta por senha; autenticação apenas por chave |
| MaxAuthTries | 3 | limita tentativas por conexão, reduzindo janela de brute force |
| AllowUsers | sergio | apenas o usuário administrativo nominal pode autenticar |

Comprovação: `sudo sshd -T | grep -E "^(permitrootlogin|passwordauthentication|maxauthtries|allowusers)"`

### Achado relevante
O arquivo /etc/ssh/sshd_config.d/60-cloudimg-settings.conf (gerado pelo cloud-init)
já continha `PasswordAuthentication no`. Como o `Include` desse diretório fica no topo
do sshd_config, o valor que valia era o do arquivo auxiliar. As diretivas foram
declaradas explicitamente no arquivo principal para tornar a configuração auditável
e independente do cloud-init.

### Contraprovas (evidências)
- Login por chave: evidencias/etapa2-login-chave.png
- Senha recusada: evidencias/etapa2-senha-negada.png
- Root recusado: evidencias/etapa2-root-negado.png
- Config efetiva: evidencias/etapa2-sshd-efetivo.png
Backup do original: /etc/ssh/sshd_config.bak
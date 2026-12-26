# Pesquisa complementar

## 1. Diferença entre UFW, IPTables e Nftables

Os três operam sobre o mesmo mecanismo do kernel, o **netfilter**, mas em camadas diferentes.

- **iptables**: interface legada de espaço de usuário para o netfilter, organizada em tabelas
  e cadeias. Sintaxe verbosa, regras avaliadas em sequência; cada comando é aplicado
  separadamente, sem transação.
- **nftables**: framework que substitui o conjunto legado (desde o kernel 3.13, padrão em
  distribuições atuais). Usa tabelas e cadeias declarativas, conjuntos (sets) para agrupar
  endereços e portas, trata IPv4, IPv6, ARP e bridge no mesmo conjunto de regras e aplica
  alterações de forma **atômica** (tudo ou nada).
- **UFW**: não é um firewall novo, é um **front-end** amigável que gera regras no backend
  (iptables ou nftables). Simplifica o uso no host com perfis de aplicação e comandos
  como allow/deny, sendo indicado para servidores simples.

Resumo: **UFW** é interface de uso, **iptables** é a interface legada do netfilter e
**nftables** é o framework moderno que substituiu o iptables. Nesta atividade o UFW foi
usado como camada de gestão; as regras efetivas aparecem no backend do sistema.

## 2. Por que autenticação por chave em vez de senha

- A senha é um segredo **compartilhável e reutilizável**, sujeito a força bruta,
  credential stuffing e phishing. A chave privada **não sai do cliente**; o servidor
  guarda apenas a chave pública.
- A autenticação por chave prova a posse da privada por **desafio e assinatura**, sem
  transmitir segredo algum. Não há senha trafegada nem hash de senha armazenado no servidor.
- Ed25519 tem 256 bits de entropia efetiva: força bruta é inviável, diferente de uma senha
  humana. A chave privada ainda pode ser protegida por passphrase local.
- Permite **revogação individual** (remover uma linha do authorized_keys) e rotação sem
  afetar os demais usuários, além de permitir restrições por chave (from=, command=,
  no-port-forwarding).

## 3. Função do Fail2ban e como complementa o firewall

O firewall decide por **porta e origem** de forma estática: não sabe se um IP falhou 300
vezes em um minuto. O Fail2ban é **reativo e comportamental**: lê os logs, aplica filtros
(regex) para reconhecer falhas de autenticação e, ao ultrapassar o limiar configurado,
insere uma regra temporária de bloqueio para aquele IP no backend do firewall.

Complementa porque:
- adiciona **inteligência baseada em evento** onde o firewall só tem regra fixa;
- o bloqueio é **temporário** (bantime), reduzindo risco de bloqueio permanente de um
  usuário legítimo que errou a senha;
- reduz a janela de brute force e o volume de log gerado por varredura automatizada.

## 4. Importância das atualizações automáticas de segurança

A maior parte dos comprometimentos explora vulnerabilidade **já corrigida** pelo fabricante.
A janela de exposição é o tempo entre a publicação da correção e a aplicação no servidor —
e é exatamente essa janela que a automação elimina. Além disso:

- remove a dependência de disciplina humana (o patch não deixa de ser aplicado por esquecimento);
- mantém cadência previsível e **registro auditável** (log do unattended-upgrades);
- restringe-se ao repositório de **segurança**, evitando mudanças funcionais inesperadas
  em produção.

## 5. O que significa o princípio do menor privilégio

Cada identidade, serviço ou processo deve receber **apenas as permissões necessárias** para
sua função, pelo **tempo necessário** e sobre o **menor escopo possível**. Isso reduz a
superfície de ataque e o impacto (blast radius) de um comprometimento: um processo invadido
não consegue mais do que sua própria permissão permitia.

Aplicações nesta atividade: root sem login direto (PermitRootLogin no), acesso restrito ao
usuário nominal (AllowUsers), administração via sudo com registro, diretório com permissão
700. Complementos usuais: contas de serviço sem shell, negação por padrão, separação de
funções e revisão periódica de acessos.

## 6. Importância de ferramentas de auditoria como o Lynis

- Executam **centenas de testes padronizados** (referências CIS) e transformam configuração
  em **evidência objetiva e mensurável**, como o Hardening Index.
- Permitem **comparação antes/depois**, o que torna o hardening verificável em vez de
  declarado.
- Detectam desvios que a revisão manual não vê: permissões de arquivos, parâmetros de
  kernel, banners, serviços desnecessários, políticas de senha.
- Não corrigem nada: **priorizam**. Devem ser combinadas com SCA, varredura de
  vulnerabilidades e monitoramento contínuo.

## 7. Medidas adicionais de senha com módulos PAM

- **pam_pwquality** (sucessor do pam_cracklib): comprimento mínimo, classes de caracteres,
  verificação de dicionário e de senha trivial.
- **pam_pwhistory**: impede reutilização das últimas senhas.
- **pam_faillock** (ou pam_tally2): bloqueia a conta após N falhas — proteção local,
  independente de rede, complementando o Fail2ban.
- **pam_unix + login.defs**: algoritmo de hash forte (yescrypt/SHA-512) e número de rodadas
  (SHA_CRYPT_MIN_ROUNDS), encarecendo a quebra offline.
- **pam_exec / pam_pwquality com base externa**: validar a senha contra listas de senhas
  vazadas, impedindo o uso de credenciais já comprometidas.
- **MFA**: pam_google_authenticator ou pam_u2f, exigindo segundo fator no login.
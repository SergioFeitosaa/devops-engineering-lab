# Laboratório HTTPS com OpenSSL e Nginx

Atividade prática do módulo **DevSecOps e Segurança da Infra** — Aponti Academy, DevOps Turma 05.

Publicação de uma aplicação estática em **HTTPS** com **Nginx** em container Docker, usando
**certificado X.509 autoassinado gerado com OpenSSL**, redirecionamento permanente de HTTP para
HTTPS e validação do handshake TLS com `openssl s_client`.

---

## 1. Objetivo

Demonstrar, de ponta a ponta, como habilitar HTTPS em um servidor web:

- gerar um par de chaves (privada + certificado público) com OpenSSL;
- configurar o Nginx para servir em TLS 1.2/1.3 e redirecionar HTTP → HTTPS com `301`;
- publicar o serviço via Docker Compose, sem alterar o sistema operacional host;
- verificar o resultado no navegador, no `curl` e no `openssl s_client`;
- entender por que um certificado autoassinado gera alerta e por que a chave privada nunca vai para o Git.

## 2. Ambiente utilizado

| Item | Versão / detalhe |
|---|---|
| Sistema operacional | Windows 10/11 |
| Terminal | PowerShell |
| Docker Engine | 29.4.3 (Docker Desktop) |
| Docker Compose | v5.1.3 |
| Imagem da aplicação | `nginx:alpine` (Nginx 1.29.x) |
| Imagem de apoio (OpenSSL) | `alpine:3.22` com OpenSSL 3.5.10 |
| Portas publicadas | `8080` (HTTP) e `4433` (HTTPS) |

As portas **8080** e **4433** foram escolhidas para não conflitar com os serviços que já podem
estar usando 80 e 443 no Windows.

## 3. Estrutura do projeto

```text
docker/https-lab/
├── docker-compose.yml
├── Dockerfile
├── .gitignore
├── README.md
├── nginx/
│   └── default.conf
├── html/
│   └── index.html
├── certs/                  # gerado localmente, NÃO versionado
│   ├── .gitkeep            # mantém a pasta no Git
│   ├── server.key          # chave privada (ignorada pelo Git)
│   └── server.crt          # certificado autoassinado (ignorado pelo Git)
└── evidencias/
    ├── navegador-https.png
    ├── redirecionamento-http-https.png
    └── openssl-inspect.png
```

O `.gitignore` garante que a chave privada nunca entre no repositório:

```gitignore
certs/*
!certs/.gitkeep
*.log
Thumbs.db
.DS_Store
```

O `.gitkeep` existe porque o **Git não versiona pastas vazias**. Ele é um arquivo vazio cuja única
função é fazer a pasta `certs/` existir no clone — assim o volume `./certs:/etc/nginx/certs:ro`
encontra o diretório mesmo antes de o certificado ser gerado.

## 4. Etapa 1 — Geração do certificado autoassinado

Executada de dentro da pasta `docker/https-lab` no PowerShell, com o OpenSSL rodando em um
container Alpine temporário (nada é instalado no Windows):

```powershell
docker run --rm --mount "type=bind,source=$((Get-Location).Path)\certs,target=/certs" alpine:3.22 sh -c 'apk add --no-cache openssl && openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout /certs/server.key -out /certs/server.crt -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"'
```

### O que cada parte faz

| Trecho | Função |
|---|---|
| `docker run --rm` | Cria um container descartável, apagado ao final — o host fica limpo |
| `--mount ...target=/certs` | Monta a pasta `certs\` local dentro do container, para os arquivos ficarem no projeto |
| `apk add --no-cache openssl` | Instala o pacote OpenSSL no Alpine |
| `openssl req -x509` | Gera um certificado **autoassinado** (em vez de um CSR para uma CA assinar) |
| `-nodes` | "No DES": **não** criptografa a chave privada com senha — permite o Nginx subir sozinho |
| `-days 365` | Validade de 1 ano |
| `-newkey rsa:2048` | Cria a chave privada RSA de 2048 bits junto com o certificado |
| `-keyout /certs/server.key` | Caminho da chave privada gerada |
| `-out /certs/server.crt` | Caminho do certificado gerado |
| `-subj "/CN=localhost"` | Define o *Common Name* sem abrir o questionário interativo |
| `-addext "subjectAltName=..."` | Adiciona o SAN com `localhost` e `127.0.0.1` |

> **Por que SAN e não só CN?** Desde 2017 os navegadores ignoram o `CN` para validação de nome e
> exigem o `subjectAltName` (SAN). Sem o SAN, o navegador recusaria o certificado mesmo sendo
> autoassinado de forma correta.

### Inspeção do certificado gerado

```powershell
docker run --rm --mount "type=bind,source=$((Get-Location).Path)\certs,target=/certs,readonly" alpine:3.22 sh -c 'apk add --no-cache openssl >/dev/null && openssl x509 -in /certs/server.crt -noout -subject -issuer -dates -ext subjectAltName'
```

Resultado obtido:

```text
subject=CN=localhost
issuer=CN=localhost
notBefore=Dec 27 00:44:11 2026 GMT
notAfter=Dec 27 00:44:11 2027 GMT
X509v3 Subject Alternative Name:
    DNS:localhost, IP Address:127.0.0.1
```

`subject` e `issuer` idênticos = certificado **autoassinado** (quem assina é ele mesmo).

## 5. Etapa 2 — Configuração do Nginx

Arquivo `nginx/default.conf`:

```nginx
# Servidor HTTP — apenas redireciona para HTTPS
server {
    listen 80;
    server_name localhost;

    return 301 https://localhost:4433$request_uri;
}

# Servidor HTTPS
server {
    listen 443 ssl;
    server_name localhost;

    ssl_certificate     /etc/nginx/certs/server.crt;
    ssl_certificate_key /etc/nginx/certs/server.key;

    ssl_protocols TLSv1.2 TLSv1.3;

    root  /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }
}
```

Pontos que importam:

- **`return 301`** = redirecionamento **permanente**; o navegador memoriza e passa a usar HTTPS direto.
- **`$request_uri`** preserva o caminho original: `/pagina.html` chega como `/pagina.html`, não como `/`.
- O destino é **`localhost:4433`**, e não `:443`: quem recebe esse endereço é o navegador, que só
  enxerga a **porta publicada** do Docker. Apontar para `:443` daria `ERR_CONNECTION_REFUSED`.
- **`/etc/nginx/certs/...`** é o mesmo caminho do `target` do volume no Compose — é o ponto de
  encontro entre os dois arquivos.
- **`ssl_protocols TLSv1.2 TLSv1.3`** desativa TLS 1.0 e 1.1, que são obsoletos e vulneráveis.
- **`try_files $uri $uri/ =404`** tenta o arquivo, depois o diretório, e devolve **404 real** se
  não encontrar (em vez de uma resposta confusa).

## 6. Etapa 3 — Build e execução

`Dockerfile`:

```dockerfile
FROM nginx:alpine
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
COPY html/ /usr/share/nginx/html/
```

`docker-compose.yml`:

```yaml
services:
  nginx:
    build: .
    container_name: https-server
    ports:
      - "8080:80"
      - "4433:443"
    volumes:
      - ./certs:/etc/nginx/certs:ro
    restart: unless-stopped
```

Subida:

```powershell
docker compose up -d --build
docker compose ps
```

Resultado do `docker compose ps`:

```text
NAME           IMAGE             SERVICE   STATUS         PORTS
https-server   https-lab-nginx   nginx     Up 6 seconds   0.0.0.0:8080->80/tcp, 0.0.0.0:4433->443/tcp
```

Decisões de projeto:

- **`nginx:alpine`** (~20 MB) em vez de `nginx:latest` (~190 MB): menor superfície de ataque e
  imagem mais rápida de baixar.
- **`COPY html/` na build**: o site vai dentro da imagem. Alterar o HTML exige
  `docker compose up -d --build` de novo.
- **`./certs:...:ro`**: somente leitura. O container lê o certificado mas **não pode alterá-lo**
  nem sobrescrever a chave.
- **`restart: unless-stopped`**: o serviço volta sozinho depois de reiniciar o Docker, exceto se
  você o parar de propósito.
- **`version:` omitido**: o campo é obsoleto no Compose v2+ e gera *warning*.

## 7. Testes e resultados

### 7.1 Redirecionamento HTTP → HTTPS (navegador)

Digitando `http://localhost:8080` no navegador, a barra de endereço passa a mostrar
`https://localhost:4433` e a página é servida sobre TLS. O DevTools (aba *Network*) mostra a
cadeia `8080 → 301` seguida de `4433 → 200`.

### 7.2 Redirecionamento comprovado por cabeçalhos

```powershell
curl.exe -i http://localhost:8080
```

```text
HTTP/1.1 301 Moved Permanently
Server: nginx/1.29.3
Location: https://localhost:4433/
```

### 7.3 HTTPS com `curl`, ignorando a validação

```powershell
curl.exe -k https://localhost:4433
```

```html
<!DOCTYPE html>
<html lang="pt-BR">
...
  <h1>Servidor HTTPS funcionando!</h1>
  <p>Certificado configurado com OpenSSL.</p>
  <p>Servidor web: Nginx</p>
...
</html>
```

O `-k` (`--insecure`) é necessário porque o certificado é autoassinado e o `curl` usa o *trust
store* do Windows. Em produção **não** se usa `-k`: usa-se um certificado emitido por uma CA
confiável.

### 7.4 Handshake TLS com `openssl s_client`

Executado de dentro de um container Alpine, para provar que o serviço responde TLS na porta
publicada:

```powershell
docker run --rm alpine:3.22 sh -c 'apk add --no-cache openssl >/dev/null && echo | openssl s_client -connect host.docker.internal:4433 -servername localhost'
```

Trechos relevantes da saída:

```text
CONNECTED(00000003)
Connecting to 192.168.65.254
depth=0 CN=localhost
verify error:num=18:self-signed certificate
---
Certificate chain
 0 s:CN=localhost
   i:CN=localhost
   a:PKEY: RSA, 2048 (bit); sigalg: sha256WithRSAEncryption
   v:NotBefore: Dec 27 00:44:11 2026 GMT; NotAfter: Dec 27 00:44:11 2027 GMT
---
subject=CN=localhost
issuer=CN=localhost
---
New, TLSv1.3, Cipher is TLS_AES_256_GCM_SHA384
Protocol: TLSv1.3
Server public key is 2048 bit
Negotiated TLS1.3 group: X25519MLKEM768
---
Verify return code: 18 (self-signed certificate)
```

Leitura do resultado:

| Evidência | Conclusão |
|---|---|
| `CONNECTED` / `Connecting to 192.168.65.254` | o container alcançou o host pela porta publicada 4433 |
| `Protocol: TLSv1.3` | o `ssl_protocols` está valendo; TLS 1.0/1.1 desativados |
| `TLS_AES_256_GCM_SHA384` | cifra AEAD, padrão do TLS 1.3 |
| `X25519MLKEM768` | grupo híbrido pós-quântico negociado |
| `a:PKEY: RSA, 2048` | confere com `-newkey rsa:2048` |
| `verify error:num=18` | autoassinado — não é falha de configuração |

> Por que `host.docker.internal`? Dentro do container, `localhost` é o próprio container. O nome
> `host.docker.internal` aponta para o Windows, que é quem publica a porta 4433.
> O `-servername localhost` envia o SNI, informando qual site o cliente quer — é o que permite ao
> Nginx escolher o bloco `server` correto. O `echo |` apenas evita que o `s_client` fique
> esperando entrada do teclado.

## 8. Evidências

| Arquivo | Conteúdo |
|---|---|
| `evidencias/navegador-https.png` | aplicação em `https://localhost:4433`, com o aviso "Inseguro" do certificado autoassinado |
| `evidencias/redirecionamento-http-https.png` | `curl.exe -i http://localhost:8080` retornando `301` e `Location: https://localhost:4433/` |
| `evidencias/openssl-inspect.png` | inspeção do certificado com OpenSSL (`subject`, `issuer`, `dates`, `subjectAltName`) |

![Aplicação servida em HTTPS](evidencias/navegador-https.png)

![Redirecionamento HTTP para HTTPS](evidencias/redirecionamento-http-https.png)

![Inspeção do certificado](evidencias/openssl-inspect.png)

## 9. Questões

### 9.1 Qual é a diferença entre HTTP e HTTPS?

HTTP transporta dados em **texto claro**: qualquer equipamento no caminho (roteador, Wi-Fi
público, provedor, proxy corporativo) consegue ler e alterar o conteúdo. HTTPS é HTTP dentro de um
túnel **TLS**, que entrega três garantias: **confidencialidade** (criptografia simétrica com chave
de sessão negociada no handshake), **integridade** (cifras AEAD impedem alteração silenciosa) e
**autenticidade** (o servidor prova quem é por meio do certificado). Semanticamente o HTTPS
também viabiliza HTTP/2 e HTTP/3, que na prática só existem sobre TLS. Neste laboratório, o
servidor HTTP na porta 8080 existe apenas para redirecionar com `301` para o HTTPS na 4433.

### 9.2 Qual é a função da chave privada e do certificado?

O **certificado** (`server.crt`) é público e funciona como um documento de identidade: contém o
nome/SAN do servidor, a chave **pública**, a validade e a assinatura de quem o emitiu. A **chave
privada** (`server.key`) é o segredo correspondente e nunca é distribuída. No handshake TLS, o
servidor assina dados da negociação com a chave privada; o cliente confere essa assinatura com a
chave pública que está no certificado. Se a assinatura fecha, fica provado que quem responde
possui a chave privada — ou seja, é o servidor legítimo. Analogia: o certificado é o RG; a chave
privada é a assinatura de próprio punho, que ninguém consegue imitar.

### 9.3 O que é um certificado autoassinado?

É um certificado cuja assinatura foi produzida pela **própria chave privada que ele contém** — por
isso `subject` e `issuer` são idênticos (`CN=localhost` nos dois campos, como mostra a inspeção).
Ele não passou por nenhuma Autoridade Certificadora. Custa zero e é perfeito para laboratório,
rede interna e desenvolvimento, porque o objetivo ali é apenas cifrar o tráfego; a criptografia é
exatamente a mesma de um certificado pago. O que falta é a **atestação de terceiro**: ninguém
garante que aquele servidor é quem diz ser.

### 9.4 Por que o navegador exibe um alerta de segurança?

Porque o navegador não consegue encadear o certificado até uma raiz presente no seu *trust store*
de CAs confiáveis. No caso do autoassinado, a cadeia tem profundidade 1 e termina nela mesma, o
que gera o erro `NET::ERR_CERT_AUTHORITY_INVALID` (equivalente ao `verify error:num=18` que o
OpenSSL reportou). O alerta existe para **proteger contra ataque man-in-the-middle**: se o
navegador aceitasse qualquer certificado sem validar a origem, um atacante poderia se passar pelo
site com um certificado falso. Em produção o alerta desaparece com um certificado de CA pública
(por exemplo Let's Encrypt); em laboratório, é normal prosseguir pela opção "Avançado →
Continuar".

### 9.5 Criptografar e validar identidade são a mesma coisa?

Não — e confundir as duas é uma falha clássica de segurança. **Criptografar** só garante que o
conteúdo não pode ser lido por terceiros; **validar a identidade** garante *com quem* você está
falando. Se um servidor cifrasse sem autenticar, o cliente poderia estabelecer uma sessão
perfeitamente criptografada… com o atacante no meio, que trocaria as chaves e leria tudo — o
clássico MITM. TLS faz as duas coisas juntas: a criptografia protege o conteúdo e o certificado
garante o interlocutor. Por isso o cadeado do navegador significa "certificado válido", e não
apenas "conexão criptografada".

### 9.6 Qual é o papel da CA na cadeia de confiança?

A Autoridade Certificadora é a entidade em que o sistema operacional e o navegador já confiam de
fábrica. O modelo é hierárquico: a **CA raiz** (com a chave mantida offline) assina certificados
de **CAs intermediárias**, e estas assinam o certificado **final** (leaf) do servidor. Quando o
navegador recebe o certificado, ele verifica a assinatura de cada elo até chegar a uma raiz
presente no seu *trust store*; se a cadeia fecha, a conexão é considerada legítima. O navegador
não precisa conhecer o seu servidor — basta conhecer a CA que o assinou. Neste laboratório a
cadeia não existe: o certificado é assinado por ele mesmo, então a confiança só pode ser
"emprestada" manualmente, importando o certificado no *trust store* ou clicando em "Continuar"
no aviso do navegador.

### 9.7 Por que a chave privada não pode ser enviada ao Git?

Porque o Git é **distribuído e imutável**: o que entra em um commit viaja para todos os clones,
*fork* e *caches*, e permanece no histórico mesmo que o arquivo seja apagado depois. Uma chave
privada publicada significa que qualquer pessoa pode **se passar pelo servidor** (assinar o
handshake com o certificado legítimo) ou **decifrar sessões gravadas** que não usem *forward
secrecy*. A remoção não basta: o correto é considerar a chave comprometida, **revogar o
certificado e emitir outro**. Prevenção: manter `certs/` no `.gitignore`, como neste projeto
(`certs/*` + `!certs/.gitkeep`), guardar segredos em cofre (Vault, AWS Secrets Manager, GitHub
Secrets) e deixar cada ambiente gerar seu próprio par de chaves — foi exatamente o que fizemos,
já que o `server.key` existe apenas na máquina local e nunca foi versionado.

## 10. Encerrar e limpar

```powershell
docker compose down
```

Remove o container e a rede criados. As imagens permanecem em cache e os arquivos em `certs/`
**não** são apagados — para gerar um certificado novo, basta repetir o comando da Etapa 1.

Para recriar tudo do zero:

```powershell
docker compose up -d --build
```
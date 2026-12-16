"""Testes de infraestrutura do servidor web (Testinfra + Pytest).

Executados do container (Control Node) via SSH contra a VM do Vagrant.
"""


def test_apache_instalado(host):
    apache = host.package("apache2")
    assert apache.is_installed


def test_apache_ativo(host):
    apache = host.service("apache2")
    assert apache.is_running


def test_apache_habilitado(host):
    apache = host.service("apache2")
    assert apache.is_enabled


def test_porta_http(host):
    http = host.socket("tcp://0.0.0.0:80")
    assert http.is_listening


def test_pagina_inicial(host):
    index = host.file("/var/www/html/index.html")
    assert index.exists
    assert index.user == "www-data"
    assert index.group == "www-data"
    assert index.mode == 0o644


def test_conteudo_html(host):
    html = host.file("/var/www/html/index.html").content_string
    assert "Servidor web provisionado com Ansible" in html

    resposta = host.run(
        "python3 -c \"import urllib.request;"
        " print(urllib.request.urlopen('http://127.0.0.1/').status)\""
    )
    assert resposta.rc == 0, resposta.stderr
    assert resposta.stdout.strip() == "200"
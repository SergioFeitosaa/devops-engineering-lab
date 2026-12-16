FROM ubuntu:22.04

LABEL description="Control Node do laboratorio: Ansible, SSH, Python, Pytest e Testinfra"

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 \
        python3-pip \
        openssh-client \
        sshpass \
        git \
        curl \
        ca-certificates \
        iproute2 \
        iputils-ping \
        vim \
        less \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir \
        "ansible-core>=2.16,<2.18" \
        pytest \
        pytest-testinfra

WORKDIR /lab

CMD ["sleep", "infinity"]
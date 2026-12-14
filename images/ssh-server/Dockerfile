FROM debian:13-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0

RUN apt-get update && apt-get install -y --no-install-recommends \
    openssh-server openssh-client iproute2 iputils-ping \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -s /bin/bash adminuser \
    && mkdir -p /run/sshd /home/adminuser/.ssh /etc/ssh/hostkeys \
    && chmod 700 /home/adminuser/.ssh \
    && chown adminuser:adminuser /home/adminuser/.ssh \
    && rm -f /etc/ssh/ssh_host_*key*
COPY sshd_config /etc/ssh/sshd_config
COPY entrypoint.sh /usr/local/bin/sae-sshd
RUN chmod 755 /usr/local/bin/sae-sshd
EXPOSE 22
ENTRYPOINT ["/usr/local/bin/sae-sshd"]

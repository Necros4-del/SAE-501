FROM debian:13-slim

RUN apt-get update && apt-get install -y \
    openssh-server \
    iproute2 \
    iputils-ping \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /run/sshd \
    && useradd -m -s /bin/bash adminuser \
    && mkdir -p /home/adminuser/.ssh \
    && chown -R adminuser:adminuser /home/adminuser/.ssh \
    && chmod 700 /home/adminuser/.ssh \
    && sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config \
    && sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin no/' /etc/ssh/sshd_config

EXPOSE 22

CMD ["sh", "-c", "cp /tmp/admin_key.pub /home/adminuser/.ssh/authorized_keys && chown adminuser:adminuser /home/adminuser/.ssh/authorized_keys && chmod 600 /home/adminuser/.ssh/authorized_keys && exec /usr/sbin/sshd -D"]

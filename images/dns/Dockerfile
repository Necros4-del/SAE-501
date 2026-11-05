FROM debian:13-slim

RUN apt-get update && apt-get install -y \
    dnsmasq \
    iproute2 \
    dnsutils \
    && rm -rf /var/lib/apt/lists/*

CMD ["dnsmasq", "--no-daemon", "--conf-file=/etc/dnsmasq.conf"]

FROM debian:13-slim

RUN apt-get update && apt-get install -y \
    iproute2 \
    iputils-ping \
    curl \
    dnsutils \
    traceroute \
    netcat-openbsd \
    openssh-client \
    tcpdump \
    && rm -rf /var/lib/apt/lists/*

CMD ["sleep", "infinity"]

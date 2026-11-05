#!/bin/bash

set -e

echo "[SAE501] Configuration de l'accès hôte au réseau ADMIN..."

if ip link show admin-host >/dev/null 2>&1; then
    sudo ip link delete admin-host
fi

sudo ip link add admin-host link br-admin type macvlan mode bridge
sudo ip addr add 10.10.30.253/32 dev admin-host
sudo ip link set admin-host up

sudo ip route replace 10.10.30.20/32 dev admin-host
sudo ip route replace 10.10.30.21/32 dev admin-host
sudo ip route replace 10.10.30.22/32 dev admin-host

echo "[SAE501] Interface admin-host configurée."

ip -br addr show admin-host

#!/bin/bash

set -e

echo "[SAE501] Installation de la configuration réseau..."

sudo cp configs/netplan/60-sae501-bridges.yaml /etc/netplan/60-sae501-bridges.yaml
sudo chmod 600 /etc/netplan/60-sae501-bridges.yaml

sudo netplan generate
sudo netplan apply

echo "[SAE501] Bridges configurés."

ip -br addr | grep -E 'br-users|br-servers|br-admin'

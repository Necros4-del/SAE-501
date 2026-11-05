#!/bin/bash

set -e

KEY_DIR="configs/ssh"
PRIVATE_KEY="$KEY_DIR/admin_key"
PUBLIC_KEY="$KEY_DIR/admin_key.pub"

mkdir -p "$KEY_DIR"

if [ ! -f "$PRIVATE_KEY" ]; then
    echo "[SAE501] Génération de la clé SSH d'administration..."
    ssh-keygen -t ed25519 -f "$PRIVATE_KEY" -N "" -C "sae501-admin"
else
    echo "[SAE501] Clé SSH déjà présente."
fi

if [ ! -f "$PUBLIC_KEY" ]; then
    ssh-keygen -y -f "$PRIVATE_KEY" > "$PUBLIC_KEY"
fi

chmod 600 "$PRIVATE_KEY"
chmod 644 "$PUBLIC_KEY"

echo "[SAE501] Clés SSH prêtes."

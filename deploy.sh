#!/bin/bash

set -e

cd "$(dirname "$0")"

echo "======================================"
echo " Déploiement SAE501"
echo "======================================"

echo
echo "[1/4] Vérification des droits..."

if [ "$EUID" -ne 0 ]; then
    echo "ERREUR : lance ce script avec sudo."
    echo "Exemple : sudo ./deploy.sh"
    exit 1
fi

echo
echo "[2/4] Configuration des bridges réseau..."

./scripts/setup-network.sh

echo
echo "[3/4] Génération des clés SSH..."

sudo -u "${SUDO_USER:-root}" ./scripts/generate-ssh-keys.sh

echo
echo "[4/4] Déploiement des conteneurs Docker..."

docker compose build
docker compose up -d

echo
echo "======================================"
echo " Déploiement Docker terminé"
echo "======================================"

docker compose ps

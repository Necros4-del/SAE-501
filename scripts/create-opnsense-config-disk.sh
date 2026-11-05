#!/bin/bash

set -e

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

CONFIG_FILE="$PROJECT_DIR/configs/opnsense/config.xml"
OUTPUT_DIR="$PROJECT_DIR/runtime"
OUTPUT_IMAGE="$OUTPUT_DIR/opnsense-config.img"

echo "======================================"
echo " Support de configuration OPNsense"
echo "======================================"

if [ "$EUID" -ne 0 ]; then
    echo "ERREUR : lance ce script avec sudo."
    exit 1
fi

if [ ! -f "$CONFIG_FILE" ]; then
    echo "ERREUR : configuration OPNsense absente :"
    echo "$CONFIG_FILE"
    exit 1
fi

for cmd in mkfs.vfat mount umount; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "ERREUR : commande $cmd absente."
        echo "Installe le paquet dosfstools."
        exit 1
    fi
done

mkdir -p "$OUTPUT_DIR"

echo "[1/4] Création du disque virtuel..."

rm -f "$OUTPUT_IMAGE"
truncate -s 64M "$OUTPUT_IMAGE"

echo "[2/4] Formatage FAT..."

mkfs.vfat "$OUTPUT_IMAGE" >/dev/null

MOUNT_DIR=$(mktemp -d)

cleanup() {
    if mountpoint -q "$MOUNT_DIR"; then
        umount "$MOUNT_DIR"
    fi

    rmdir "$MOUNT_DIR" 2>/dev/null || true
}

trap cleanup EXIT

echo "[3/4] Copie du config.xml..."

mount -o loop "$OUTPUT_IMAGE" "$MOUNT_DIR"

mkdir -p "$MOUNT_DIR/conf"
cp "$CONFIG_FILE" "$MOUNT_DIR/conf/config.xml"

sync

umount "$MOUNT_DIR"

echo "[4/4] Vérification..."

echo "[OK] Image créée :"
ls -lh "$OUTPUT_IMAGE"

echo
echo "======================================"
echo " Support OPNsense prêt"
echo "======================================"

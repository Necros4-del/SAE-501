#!/bin/bash

set -e

VM_NAME="opnsense"

VM_DIR="/var/lib/libvirt/images/opnsense"
DISK_PATH="$VM_DIR/opnsense.qcow2"
ISO_PATH="$VM_DIR/OPNsense-26.7-dvd-amd64.iso"

RAM_MB="3072"
VCPUS="2"
DISK_SIZE="20G"

echo "======================================"
echo " Déploiement OPNsense - SAE501"
echo "======================================"

if [ "$EUID" -ne 0 ]; then
    echo "ERREUR : lance ce script avec sudo."
    exit 1
fi

echo
echo "[1/5] Vérification des prérequis..."

for cmd in virsh qemu-img virt-install; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "ERREUR : commande $cmd absente."
        exit 1
    fi
done

if [ ! -e /dev/kvm ]; then
    echo "ERREUR : /dev/kvm absent."
    exit 1
fi

echo "[OK] KVM/libvirt disponibles."

echo
echo "[2/5] Vérification des bridges..."

for bridge in br-users br-servers br-admin; do
    if ! ip link show "$bridge" >/dev/null 2>&1; then
        echo "ERREUR : bridge $bridge absent."
        exit 1
    fi

    echo "[OK] $bridge présent."
done

echo
echo "[3/5] Vérification de la VM..."

if virsh dominfo "$VM_NAME" >/dev/null 2>&1; then
    echo "[OK] La VM $VM_NAME existe déjà."
    echo "État : $(virsh domstate "$VM_NAME" | xargs)"

else
    echo "[INFO] La VM $VM_NAME n'existe pas."
    echo "[INFO] Création de la VM..."

    mkdir -p "$VM_DIR"

    if [ ! -f "$ISO_PATH" ]; then
        echo "ERREUR : ISO OPNsense absent :"
        echo "$ISO_PATH"
        exit 1
    fi

    if [ ! -f "$DISK_PATH" ]; then
        echo "[INFO] Création du disque $DISK_SIZE..."
        qemu-img create -f qcow2 "$DISK_PATH" "$DISK_SIZE"
        chown libvirt-qemu:kvm "$DISK_PATH"
        chmod 660 "$DISK_PATH"
    else
        echo "[INFO] Disque existant détecté."
    fi

    virt-install \
        --name "$VM_NAME" \
        --memory "$RAM_MB" \
        --vcpus "$VCPUS" \
        --cpu host \
        --disk path="$DISK_PATH",format=qcow2,bus=virtio \
        --cdrom "$ISO_PATH" \
        --network network=default,model=virtio,mac=52:54:00:ff:18:6d \
        --network bridge=br-users,model=virtio,mac=52:54:00:58:aa:2d \
        --network bridge=br-servers,model=virtio,mac=52:54:00:00:53:04 \
        --network bridge=br-admin,model=virtio,mac=52:54:00:d4:b9:fc \
        --graphics vnc,listen=127.0.0.1 \
        --video virtio \
        --noautoconsole

    echo "[OK] VM OPNsense créée."
fi

echo
echo "[4/5] Configuration de l'autostart..."

virsh autostart "$VM_NAME"

echo "[OK] Autostart activé."

echo
echo "[5/5] Vérification finale..."

echo
virsh dominfo "$VM_NAME" | grep -E 'Name:|State:|CPU\(s\):|Max memory:|Autostart:'

echo
echo "Interfaces :"
virsh domiflist "$VM_NAME"

echo
echo "Disques :"
virsh domblklist "$VM_NAME"

echo
echo "======================================"
echo " OPNsense prêt"
echo "======================================"

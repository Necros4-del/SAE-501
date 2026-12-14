#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
require_commands virsh python3
mode=${1:---check}
[[ $mode == --check || $mode == --apply ]] || die 'usage : setup-opnsense.sh [--check|--apply]'
vm_name=opnsense
virsh_cmd=(virsh -c qemu:///system)
if "${virsh_cmd[@]}" dominfo "$vm_name" >/dev/null 2>&1; then
    printf 'VM existante conservée (aucune réinstallation ni changement de disques).\n'
    [[ $(LC_ALL=C "${virsh_cmd[@]}" domstate "$vm_name") == running ]] || die "VM existante arrêtée ; aucun démarrage automatique"
    "${virsh_cmd[@]}" domstate "$vm_name"
    "${virsh_cmd[@]}" domiflist "$vm_name"
    exit 0
fi
[[ $mode == --apply ]] || die 'VM absente ; préparer les médias et utiliser --apply sur une machine de reconstruction'
require_root
require_commands qemu-img virt-install install
"$PROJECT_DIR/scripts/setup-network.sh" --check
[[ -e /dev/kvm ]] || die '/dev/kvm absent'
"${virsh_cmd[@]}" net-info default >/dev/null || die 'réseau libvirt default absent ; aucun réseau général ne sera créé'
LC_ALL=C "${virsh_cmd[@]}" net-info default | awk '$1=="Active:" && $2=="yes" {active=1} END {exit !active}' || die 'réseau libvirt default inactif ; activation à valider sur le nouvel hôte'
iso=${OPNSENSE_ISO:-}
config_disk=${OPNSENSE_CONFIG_DISK:-$PROJECT_DIR/local/opnsense-config.img}
[[ -f "$iso" ]] || die 'définir OPNSENSE_ISO avec un ISO local dont la somme a été vérifiée'
[[ -f "$config_disk" ]] || die 'créer le support avec create-opnsense-config-disk.sh'
expected_hash=${OPNSENSE_ISO_SHA256:-}
[[ $expected_hash =~ ^[0-9a-fA-F]{64}$ ]] || die 'OPNSENSE_ISO_SHA256 doit contenir la somme publiée et vérifiée de l’ISO'
actual_hash=$(sha256sum "$iso")
[[ ${actual_hash%% *} == "${expected_hash,,}" ]] || die 'somme ISO incorrecte'
vm_dir=${OPNSENSE_VM_DIR:-/var/lib/libvirt/images/opnsense}
disk="$vm_dir/opnsense.qcow2"
[[ ! -e "$disk" && ! -e "$vm_dir/sae-config.img" ]] || die 'disque orphelin existant : vérification manuelle ; aucun écrasement'
# Copier le support privé dans un répertoire lisible par le seul processus QEMU.
getent passwd libvirt-qemu >/dev/null || die 'compte libvirt-qemu absent ; adapter la procédure à la distribution'
install -d -o libvirt-qemu -g kvm -m 750 "$vm_dir"
install -o libvirt-qemu -g kvm -m 640 "$config_disk" "$vm_dir/sae-config.img"
if [[ -e "$vm_dir/installer.iso" ]]; then
    existing_iso_hash=$(sha256sum "$vm_dir/installer.iso")
    [[ ${existing_iso_hash%% *} == "${expected_hash,,}" ]] || die "ISO destination différent ; aucun écrasement"
else
    install -o libvirt-qemu -g kvm -m 640 "$iso" "$vm_dir/installer.iso"
fi
qemu-img create -f qcow2 "$disk" 20G
chown libvirt-qemu:kvm "$disk"
chmod 660 "$disk"
virt-install --connect qemu:///system --name "$vm_name" --memory 3072 --vcpus 2 \
    --cpu host --osinfo freebsd14.0 --disk "path=$disk,format=qcow2,bus=virtio" \
    --cdrom "$vm_dir/installer.iso" --controller usb,model=qemu-xhci \
    --disk "path=$vm_dir/sae-config.img,format=raw,bus=usb,readonly=on" \
    --network network=default,model=virtio,mac=52:54:00:ff:18:6d \
    --network bridge=br-users,model=virtio,mac=52:54:00:58:aa:2d \
    --network bridge=br-servers,model=virtio,mac=52:54:00:00:53:04 \
    --network bridge=br-admin,model=virtio,mac=52:54:00:d4:b9:fc \
    --graphics vnc,listen=127.0.0.1 --video virtio --noautoconsole
"${virsh_cmd[@]}" autostart "$vm_name"
printf 'VM créée. Importer le support da0 dans le live puis terminer opnsense-installer. Voir docs/reconstruction.md.\n'

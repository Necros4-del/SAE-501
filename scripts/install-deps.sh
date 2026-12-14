#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
mode=${1:---check}
[[ $mode == --check || $mode == --apply ]] || die 'usage : install-deps.sh [--check|--apply]'
packages=(qemu-kvm libvirt-daemon-system libvirt-clients virtinst dosfstools mtools socat iproute2 openssh-client openssl git curl jq tcpdump python3 python3-yaml libxml2-utils)
missing=()
for package in "${packages[@]}"; do
    if ! dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null | grep -qx installed; then missing+=("$package"); fi
done
if [[ $mode == --apply ]]; then
    require_root
    require_commands apt-get
    if [[ ${#missing[@]} -gt 0 ]]; then apt-get update; apt-get install --no-install-recommends -y "${missing[@]}"; fi
    # Un Docker déjà installé est conservé : aucune mise à niveau ni relance globale.
    if ! command -v docker >/dev/null; then
        source /etc/os-release
        case "$ID" in
            ubuntu) apt-get install -y docker.io docker-compose-v2 ;;
            debian) apt-get install -y docker.io docker-compose ;;
            *) die 'distribution non prise en charge ; installer Docker et Compose v2 manuellement' ;;
        esac
    fi
fi
printf 'Paquets manquants : %s\n' "${missing[*]:-aucun}"
for local_tool in mtools socat; do
    if [[ -d "$PROJECT_DIR/local/tools/$local_tool/usr/bin" ]]; then export PATH="$PROJECT_DIR/local/tools/$local_tool/usr/bin:$PATH"; fi
done
require_commands docker virsh virt-install qemu-img mkfs.vfat mcopy mmd mtype socat python3 xmllint
docker compose version

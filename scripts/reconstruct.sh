#!/usr/bin/env bash
# Machine neuve seulement ; l'installation DVD conserve une étape console explicite.
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
case "${1:---help}" in
  --prepare)
    "$PROJECT_DIR/deploy.sh" --prepare-fresh
    python3 "$PROJECT_DIR/scripts/build-opnsense-config.py"
    "$PROJECT_DIR/scripts/create-opnsense-config-disk.sh" --config "$PROJECT_DIR/local/opnsense/config.xml"
    python3 "$PROJECT_DIR/tests/check-sources.py" --offline
    ;;
  --create-new-host)
    [[ $EUID != 0 ]] || die 'lancer avec le compte du projet ; seuls les scripts hôte utiliseront sudo'
    [[ -f ${OPNSENSE_ISO:-} ]] || die 'définir OPNSENSE_ISO avant toute installation'
    [[ ${OPNSENSE_ISO_SHA256:-} =~ ^[0-9a-fA-F]{64}$ ]] || die 'définir la somme officielle OPNSENSE_ISO_SHA256 avant toute installation'
    # Refus précoce sur le serveur actuel, avant installation ou modification système.
    if command -v docker >/dev/null; then
      containers=$(docker ps -aq) || die 'état Docker illisible : contrôle préalable nécessaire'
      [[ -z "$containers" ]] || die 'hôte avec des conteneurs : reconstruction refusée'
    fi
    if command -v virsh >/dev/null; then
      domains=$(virsh -c qemu:///system list --all --name) || die 'état libvirt illisible : contrôle préalable nécessaire'
      [[ -z "$domains" ]] || die 'hôte avec des VM : reconstruction refusée'
    fi
    actual_hash=$(sha256sum "$OPNSENSE_ISO")
    [[ ${actual_hash%% *} == "${OPNSENSE_ISO_SHA256,,}" ]] || die 'somme ISO incorrecte ; aucune modification système'
    sudo "$PROJECT_DIR/scripts/install-deps.sh" --apply
    "$0" --prepare
    sudo "$PROJECT_DIR/scripts/install-host-services.sh" --apply
    sudo env OPNSENSE_ISO="${OPNSENSE_ISO:?ISO local nécessaire}" \
      OPNSENSE_ISO_SHA256="${OPNSENSE_ISO_SHA256:?somme officielle nécessaire}" \
      OPNSENSE_CONFIG_DISK="$PROJECT_DIR/local/opnsense-config.img" \
      "$PROJECT_DIR/scripts/setup-opnsense.sh" --apply
    printf 'Étape console : importer le support puis installer OPNsense. Voir docs/reconstruction.md. Ensuite : scripts/reconstruct.sh --finish\n'
    ;;
  --finish)
    "$PROJECT_DIR/deploy.sh" --apply
    ;;
  *) printf 'Usage : %s [--prepare | --create-new-host | --finish]\n' "$0" ;;
esac

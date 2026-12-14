#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
require_commands apt dpkg-deb
# Téléchargement de paquets signés par les dépôts APT configurés, sans installation système.
mkdir -p "$PROJECT_DIR/local/tools"
cd "$PROJECT_DIR/local/tools"
for package in mtools socat; do
    binary=$package
    [[ $package != mtools ]] || binary=mcopy
    if [[ ! -x "$package/usr/bin/$binary" ]]; then
        apt download "$package"
        for archive in "${package}"_*.deb; do dpkg-deb -x "$archive" "$package"; done
    fi
done
printf 'Outils locaux prêts dans local/tools (aucun service système modifié).\n'

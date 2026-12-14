#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
require_commands ssh-keygen stat awk
key_dir="$PROJECT_DIR/configs/ssh"
private_key="$key_dir/admin_key"
public_key="$private_key.pub"
umask 077
mkdir -p "$key_dir"
if [[ ! -e "$private_key" ]]; then
    [[ ! -e "$public_key" ]] || die "clé publique seule présente : aucune clé ne sera remplacée"
    ssh-keygen -q -t ed25519 -f "$private_key" -N '' -C sae501-admin
    chmod 600 "$private_key"
    chmod 644 "$public_key"
    printf 'Clé locale créée, sans affichage de son contenu.\n'
else
    [[ $(stat -c %a "$private_key") == 600 ]] || die "la clé existante doit être en mode 600 ; correction par son propriétaire"
    if [[ ! -e "$public_key" ]]; then
        [[ -r "$private_key" ]] || die "clé publique absente ; génération à faire par le propriétaire de la clé privée"
        ssh-keygen -y -f "$private_key" > "$public_key"
        chmod 644 "$public_key"
    fi
    if [[ -r "$private_key" ]]; then
        [[ $(ssh-keygen -y -f "$private_key" | awk '{print $1 " " $2}') == "$(awk '{print $1 " " $2}' "$public_key")" ]] || die "paire de clés incohérente"
        printf 'Paire existante vérifiée et conservée.\n'
    else
        printf 'Clés existantes conservées ; clé privée protégée, cohérence à vérifier par son propriétaire.\n'
    fi
fi

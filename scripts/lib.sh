#!/usr/bin/env bash
# Chargement sans modification du système.
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE=(docker compose --project-directory "$PROJECT_DIR" -f "$PROJECT_DIR/compose.yaml" -p sae501)
die() { printf 'ERREUR : %s\n' "$*" >&2; exit 1; }
require_commands() {
    local command_name
    for command_name in "$@"; do command -v "$command_name" >/dev/null || die "commande absente : $command_name"; done
}
require_root() { [[ $EUID -eq 0 ]] || die "droits root nécessaires ; utiliser un terminal administrateur"; }

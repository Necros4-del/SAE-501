#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/scripts/lib.sh"
case "${1:---check}" in
    --check) "$PROJECT_DIR/scripts/check-host.sh" ;;
    --prepare|--prepare-fresh)
        fresh=()
        if [[ $1 == --prepare-fresh ]]; then fresh=(--fresh); fi
        python3 "$PROJECT_DIR/scripts/prepare-public-configs.py"
        python3 "$PROJECT_DIR/scripts/prepare-local.py" "${fresh[@]}"
        python3 "$PROJECT_DIR/scripts/prepare-ssh-hostkeys.py" "${fresh[@]}"
        "$PROJECT_DIR/scripts/generate-ssh-keys.sh"
        ;;
    --apply)
        require_commands docker virsh
        existing=$(docker ps -aq --filter label=com.docker.compose.project=sae501)
        if [[ -n "$existing" && ${2:-} != --allow-recreate ]]; then
            die "laboratoire existant : --apply --allow-recreate peut recréer les seuls services SAE ; validation nécessaire"
        fi
        [[ -f "$PROJECT_DIR/.env" ]] || die "exécuter d'abord ./deploy.sh --prepare"
        "$PROJECT_DIR/scripts/setup-network.sh" --check
        "$PROJECT_DIR/scripts/setup-opnsense.sh" --check
        "$PROJECT_DIR/scripts/generate-ssh-keys.sh"
        python3 "$PROJECT_DIR/tests/check-sources.py"
        "$PROJECT_DIR/scripts/prepare-volumes.py"
        "${COMPOSE[@]}" config --quiet
        if [[ -n "$existing" ]]; then python3 "$PROJECT_DIR/scripts/snapshot-runtime.py"; fi
        # Construire un rôle à la fois sur le serveur partagé.
        for service in client1 client2 dns web ssh-server admin; do
            "${COMPOSE[@]}" build "$service"
        done
        "${COMPOSE[@]}" up -d --timeout 30 --wait --wait-timeout 180
        "$PROJECT_DIR/tests/run-tests.py"
        ;;
    *) printf 'Usage : %s [--check | --prepare | --prepare-fresh | --apply [--allow-recreate]]\n' "$0" >&2; exit 2 ;;
esac

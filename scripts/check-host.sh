#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
require_commands docker virsh python3
"$PROJECT_DIR/scripts/setup-network.sh" --check
"$PROJECT_DIR/scripts/setup-opnsense.sh" --check
"${COMPOSE[@]}" config --quiet
python3 "$PROJECT_DIR/tests/check-sources.py"
"${COMPOSE[@]}" ps --all
printf 'Contrôle des sources terminé ; lancer tests/run-tests.py pour les services actifs.\n'

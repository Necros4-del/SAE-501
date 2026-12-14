#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
# HUP recharge la configuration ; le processus et le conteneur restent démarrés.
docker exec sae-prometheus promtool check config /etc/prometheus/prometheus.yml
docker kill --signal=HUP sae-prometheus >/dev/null
printf 'Signal de rechargement envoyé ; vérifier les cibles et config_last_reload_successful.\n'

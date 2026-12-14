#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in
    client1|client2|dns|web|ssh|admin|prometheus|grafana|cadvisor) container="sae-$1" ;;
    *) printf 'Usage : logs.sh {client1|client2|dns|web|ssh|admin|prometheus|grafana|cadvisor}\n' >&2; exit 2 ;;
esac
exec docker logs --since 15m --tail 100 --follow "$container"

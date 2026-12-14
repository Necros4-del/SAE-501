#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
require_commands ip python3
mode=${1:---check}
[[ $mode == --check || $mode == --apply ]] || die 'usage : setup-network.sh [--check|--apply]'
for bridge in br-users br-servers br-admin; do
    if ip link show dev "$bridge" >/dev/null 2>&1; then
        ip -j -d link show dev "$bridge" | python3 -c 'import json,sys; assert json.load(sys.stdin)[0].get("linkinfo",{}).get("info_kind")=="bridge", "interface existante non bridge"'
    elif [[ $mode == --check ]]; then
        die "bridge absent : $bridge (création avec --apply par un administrateur)"
    fi
done
if [[ $mode == --apply ]]; then
    require_root
    for bridge in br-users br-servers br-admin; do
        if ! ip link show dev "$bridge" >/dev/null 2>&1; then ip link add name "$bridge" type bridge; fi
        ip link set dev "$bridge" up
    done
    if ! ip -j addr show dev br-admin | python3 -c 'import json,sys; sys.exit(not any(a.get("local")=="10.10.30.254" and a.get("prefixlen")==24 for i in json.load(sys.stdin) for a in i["addr_info"]))'; then
        ip address add 10.10.30.254/24 dev br-admin
    fi
fi
for bridge in br-users br-servers br-admin; do ip -brief address show dev "$bridge"; done
# Aucun netplan apply global. Persistance par le service systemd fourni.

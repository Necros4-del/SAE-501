#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
mode=${1:---check}
require_commands ip python3
[[ $mode == --check || $mode == --apply ]] || die 'usage : setup-admin-macvlan.sh [--check|--apply]'
ip link show dev br-admin >/dev/null || die 'br-admin absent'
if ip link show dev admin-host >/dev/null 2>&1; then
    parent_index=$(cat /sys/class/net/br-admin/ifindex)
    ip -j -d link show dev admin-host | python3 -c 'import json,sys; i=json.load(sys.stdin)[0]; assert i.get("link_index")==int(sys.argv[1]) and i.get("linkinfo",{}).get("info_kind")=="macvlan" and i["linkinfo"]["info_data"].get("mode")=="bridge", "admin-host existant incompatible"' "$parent_index"
elif [[ $mode == --check ]]; then
    die 'admin-host absent ; création ciblée avec --apply par un administrateur'
fi
if [[ $mode == --apply ]]; then
    require_root
    if ! ip link show dev admin-host >/dev/null 2>&1; then
        ip link add admin-host link br-admin type macvlan mode bridge
    fi
    if ! ip -j addr show dev admin-host | python3 -c 'import json,sys; sys.exit(not any(a.get("local")=="10.10.30.253" and a.get("prefixlen")==32 for i in json.load(sys.stdin) for a in i["addr_info"]))'; then
        ip address add 10.10.30.253/32 dev admin-host
    fi
    ip link set admin-host up
    route=$(ip -j route show exact 10.10.30.21/32)
    printf '%s' "$route" | python3 -c 'import json,sys; r=json.load(sys.stdin); assert not r or all(x.get("dev")=="admin-host" for x in r), "route existante différente : intervention manuelle requise"'
    if [[ $route == '[]' ]]; then ip route add 10.10.30.21/32 dev admin-host src 10.10.30.253; fi
fi
ip -brief address show dev admin-host
ip route get 10.10.30.21

#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
require_root
require_commands systemctl python3 ip
[[ ${1:-} == --apply ]] || die 'usage : install-host-services.sh --apply [--with-grafana]'
with_grafana=false
[[ ${2:-} != --with-grafana ]] || with_grafana=true
if $with_grafana; then
    require_commands tailscale curl
    [[ -x /usr/lib/systemd/systemd-socket-proxyd ]] || die 'systemd-socket-proxyd absent'
    tailscale_ip=$(tailscale ip -4)
    [[ $tailscale_ip =~ ^100\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || die 'adresse Tailscale invalide'
    # Aucun port existant ne doit être remplacé.
    if ss -H -ltn 'sport = :3300' | grep -q . && ! systemctl is-active --quiet sae501-grafana.socket; then
        die 'port 3300 déjà occupé ; aucun service modifié'
    fi
else tailscale_ip=''; fi
python3 - "$PROJECT_DIR" "$tailscale_ip" "$with_grafana" <<'PYTHON'
from pathlib import Path
import datetime,sys
root=Path(sys.argv[1]); ts=sys.argv[2]; names=['sae501-network.service']
if sys.argv[3]=='true': names+=['sae501-admin-host.service','sae501-grafana.socket','sae501-grafana.service']
for name in names:
 text=(root/'configs/systemd'/(name+'.in')).read_text().replace('@PROJECT_DIR@',str(root)).replace('@TAILSCALE_IP@',ts)
 target=Path('/etc/systemd/system')/name
 if target.exists() and target.read_text()!=text:
  backup=target.with_name(name+'.before-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
  backup.write_bytes(target.read_bytes())
 target.write_text(text); target.chmod(0o644)
PYTHON
systemctl daemon-reload
systemctl enable --now sae501-network.service
if $with_grafana; then
    systemctl enable --now sae501-admin-host.service sae501-grafana.socket
    curl --silent --show-error --fail --connect-timeout 3 --max-time 10 "http://$tailscale_ip:3300/api/health"
    printf '\nGrafana : http://%s:3300/ (réservé à tailscale0, contrôle Grafana conservé)\n' "$tailscale_ip"
fi

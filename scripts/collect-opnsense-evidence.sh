#!/bin/sh
# À exécuter dans une console OPNsense authentifiée. Aucune modification PF.
set -eu
[ "$(uname -s)" = FreeBSD ] || { echo 'Exécuter dans OPNsense, pas sur drashserver.' >&2; exit 1; }
[ "$(id -u)" = 0 ] || { echo 'Lecture PF/pflog : console administrateur nécessaire.' >&2; exit 1; }
umask 077
target=${1:-/tmp/sae501-evidence-$(date -u +%Y%m%dT%H%M%SZ)}
[ ! -e "$target" ] || { echo 'Destination existante : aucun écrasement.' >&2; exit 1; }
mkdir "$target"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$target/time-utc.txt"
opnsense-version -a > "$target/version.txt"
pfctl -s info > "$target/pf-info.txt"
pfctl -vvsr > "$target/pf-rules.txt"
pfctl -a '*' -sr > "$target/pf-anchors.txt"
ifconfig -a > "$target/interfaces.txt"
# IPv4 : exactement les deux flux de démonstration depuis client1.
filter='src host 10.10.10.10 and tcp and ((dst host 10.10.20.30 and dst port 22) or (dst host 10.10.30.21 and dst port 3000))'
echo 'Capture pflog pendant 30 s. Lancer maintenant tests/probe-opnsense.py côté Docker.'
tcpdump -n -e -l -tttt -i pflog0 "$filter" > "$target/pflog.txt" 2> "$target/capture-status.txt" &
capture_pid=$!
trap 'kill -INT "$capture_pid" 2>/dev/null || true' EXIT HUP INT TERM
sleep 30
kill -INT "$capture_pid" 2>/dev/null || true
wait "$capture_pid" || true
trap - EXIT HUP INT TERM
# Journaux persistants récents, filtrés aux seuls flux de démonstration.
find /var/log/filter -type f -name '*.log' -mtime -1 -exec grep -h 'filterlog' {} \; 2>/dev/null |
    grep '10\.10\.10\.10' | grep -E '10\.10\.(20\.30|30\.21)' | tail -n 100 > "$target/filterlog.txt" || true
sha256 "$target/pf-rules.txt" "$target/pf-anchors.txt" "$target/pflog.txt" "$target/filterlog.txt" > "$target/SHA256"
echo "Preuves privées dans $target ; récupérer ces fichiers sans publier le XML privé."

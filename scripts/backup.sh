#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
mode=${1:---sources}
[[ $mode == --sources || $mode == --data ]] || die 'usage : backup.sh [--sources | --data --allow-stop]'
if [[ $mode == --data ]]; then
    [[ ${2:-} == --allow-stop ]] || die 'sauvegarde cohérente : arrêt bref de Grafana/Prometheus à valider (--allow-stop)'
    if [[ ${3:-} == --include-secrets ]]; then
    for private in .env configs/ssh/admin_key configs/opnsense/config.xml local/ssh-hostkeys/ssh_host_ed25519_key; do
        [[ -r "$PROJECT_DIR/$private" ]] || die "fichier privé illisible : $private ; exécuter avec son propriétaire avant tout arrêt"
    done
    fi
fi
umask 077
destination="$PROJECT_DIR/backups/$(date -u +%Y%m%dT%H%M%S%N)-$mode"
mkdir -p "$destination"
# Copie des sources actuelles, y compris les modifications non encore commitées.
tar -czf "$destination/sources.tar.gz" -C "$PROJECT_DIR" \
    --exclude=configs/opnsense/config.xml --exclude=configs/opnsense/config-backup-private.xml \
    --exclude='configs/opnsense/*.private.xml' --exclude=configs/ssh/admin_key \
    --exclude=configs/ssh/admin_key.pub --exclude=configs/ssh/known_hosts \
    --exclude=tests/results --exclude='__pycache__' \
    compose.yaml deploy.sh scripts images configs docs tests .github .gitignore .gitlab-ci.yml .env.example README.md
if [[ $mode == --data ]]; then
    volumes=$(python3 - "$PROJECT_DIR" <<'PY'
import json,subprocess,sys
root=sys.argv[1]
c=json.loads(subprocess.check_output(['docker','compose','--project-directory',root,'-f',root+'/compose.yaml','-p','sae501','config','--format','json'],text=True))
for logical in ['prometheus-data','grafana-data']: print(c['volumes'][logical]['name'])
PY
)
    mapfile -t volume_names <<< "$volumes"
    for volume_name in "${volume_names[@]}"; do docker volume inspect "$volume_name" >/dev/null; done
    # Sauvegarder les secrets avant l'arrêt. Aucune valeur n'est affichée.
    if [[ ${3:-} == --include-secrets ]]; then
        tar -czf "$destination/private-config.tar.gz" -C "$PROJECT_DIR" .env configs/ssh configs/opnsense/config.xml local/ssh-hostkeys
    else
        printf "Secrets exclus : les sauvegarder séparément avec leur propriétaire.\n"
    fi
    running=()
    for name in sae-grafana sae-prometheus; do
        if [[ $(docker inspect --format '{{.State.Running}}' "$name") == true ]]; then running+=("$name"); fi
    done
    resume() { if [[ ${#running[@]} -gt 0 ]]; then docker start "${running[@]}" >/dev/null; fi; }
    trap resume EXIT
    if [[ ${#running[@]} -gt 0 ]]; then docker stop --time 30 "${running[@]}" >/dev/null; fi
    image=prom/prometheus@sha256:5ce7540c3c00ef4ab0c9d2c995c6a5b9c421f44b4a115d97a2c7af3b1c21cbb0
    for index in 0 1; do
        role=prometheus; [[ $index == 0 ]] || role=grafana
        docker run --rm --network none --memory 128m --cpus 0.5 --user 0:0 \
            --cap-drop ALL --cap-add DAC_OVERRIDE --security-opt no-new-privileges:true --read-only \
            -v "${volume_names[$index]}:/source:ro" --entrypoint tar "$image" -czf - -C /source . \
            > "$destination/$role-data.tar.gz"
    done
    resume
    trap - EXIT
fi
python3 - "$destination" <<'PY'
import hashlib,json,pathlib,sys
p=pathlib.Path(sys.argv[1]); hashes={}
for f in p.glob('*.tar.gz'):
 h=hashlib.sha256()
 with f.open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''): h.update(chunk)
 hashes[f.name]=h.hexdigest()
(p/'manifest.json').write_text(json.dumps({'sha256':hashes},indent=2)+'\n')
PY
printf 'Sauvegarde créée : %s\n' "$destination"

#!/usr/bin/env python3
"""Créer .env sans remplacer les paramètres ni les volumes existants."""
import argparse
import json
import ipaddress
import os
from pathlib import Path
import secrets
import subprocess
ROOT = Path(__file__).resolve().parents[1]

def mounted_volume(container, destination, fallback):
    result = subprocess.run(["docker", "inspect", "--format", "{{json .Mounts}}", container], capture_output=True, text=True)
    if result.returncode:
        return fallback
    for mount in json.loads(result.stdout):
        if mount["Destination"] == destination:
            if mount["Type"] != "volume":
                raise SystemExit(f"Stockage {container} non conforme : migration manuelle nécessaire")
            return mount["Name"]
    raise SystemExit(f"Volume {destination} absent de {container}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fresh', action='store_true', help='installation neuve, sans consulter Docker ni Tailscale')
    args = parser.parse_args()
    os.umask(0o077)
    path = ROOT / ".env"
    if path.exists():
        print(".env existant conservé, contenu non affiché.")
        return
    if not args.fresh:
        subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], check=True, stdout=subprocess.DEVNULL)
    tailscale = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True) if not args.fresh and __import__("shutil").which("tailscale") else None
    grafana_url = "http://localhost:3000/"
    if tailscale and tailscale.returncode == 0:
        ip = tailscale.stdout.strip()
        if ipaddress.ip_address(ip) in ipaddress.ip_network("100.64.0.0/10"):
            grafana_url = f"http://{ip}:3300/"
    settings = {
        "COMPOSE_PROJECT_NAME": "sae501",
        "PROMETHEUS_DATA_VOLUME": "sae501_prometheus-data" if args.fresh else mounted_volume("sae-prometheus", "/prometheus", "sae501_prometheus-data"),
        "GRAFANA_DATA_VOLUME": "sae501_grafana-data" if args.fresh else mounted_volume("sae-grafana", "/var/lib/grafana", "sae501_grafana-data"),
        "GRAFANA_ADMIN_PASSWORD": secrets.token_hex(24),
        "GRAFANA_ROOT_URL": grafana_url,
    }
    for key, value in settings.items():
        if any(c in value for c in "\r\n'\"$ "):
            raise SystemExit(f"Valeur locale non prise en charge : {key}")
    with path.open("x", encoding="utf-8") as file:
        for key, value in settings.items():
            file.write(f"{key}={value}\n")
    print(".env créé en mode 600 ; paramètres neufs." if args.fresh else ".env créé en mode 600 ; volumes existants conservés, mot de passe non affiché.")
if __name__ == "__main__":
    main()

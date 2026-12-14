#!/usr/bin/env python3
"""Préparer uniquement les deux volumes explicitement déclarés par Compose."""
import json
from pathlib import Path
import subprocess
root = Path(__file__).resolve().parents[1]
config = json.loads(subprocess.check_output(["docker", "compose", "--project-directory", str(root), "-f", str(root / "compose.yaml"), "-p", "sae501", "config", "--format", "json"], text=True))
for logical in ["grafana-data", "prometheus-data"]:
    name = config["volumes"][logical]["name"]
    result = subprocess.run(["docker", "volume", "inspect", name], capture_output=True)
    if result.returncode:
        subprocess.run(["docker", "volume", "create", "--label", "sae501.persistent=true", name], check=True, stdout=subprocess.DEVNULL)
        print(logical, ": volume créé")
    else:
        print(logical, ": volume existant conservé")

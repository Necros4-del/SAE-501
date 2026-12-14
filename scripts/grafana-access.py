#!/usr/bin/env python3
"""Relais Tailscale -> sae-admin -> Grafana, sans changement du réseau hôte."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
LOCAL=ROOT/'local'; LOCAL.mkdir(mode=0o700,exist_ok=True)
STATE=LOCAL/'grafana-relay.json'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('action',choices=['start','status','stop'])
args=parser.parse_args()

def owned_process(state):
 try:
  command=(Path('/proc')/str(state['pid'])/'cmdline').read_bytes().split(b'\0')
  return os.stat('/proc/'+str(state['pid'])).st_uid==os.getuid() and state['listen'].encode() in command and b'EXEC:docker exec -i sae-admin nc -N -w 120 10.10.30.21 3000' in command
 except (OSError,KeyError): return False

state=json.loads(STATE.read_text()) if STATE.exists() else None
active=state is not None and owned_process(state)
if args.action=='stop':
 if active:
  os.killpg(state['pid'],signal.SIGTERM)
  print('Seul le relais utilisateur a été arrêté.')
 else: print('Aucun relais utilisateur correspondant actif.')
 raise SystemExit(0)
if args.action=='status':
 print('Relais actif :',active)
 if active: print('URL :',state['url'])
 raise SystemExit(0 if active else 1)
if active:
 print('Relais déjà actif :',state['url']); raise SystemExit(0)
binary=shutil.which('socat') or str(LOCAL/'tools/socat/usr/bin/socat')
if not Path(binary).is_file(): raise SystemExit('socat absent : installer le paquet ou utiliser scripts/fetch-local-tools.sh')
ip=subprocess.check_output(['tailscale','ip','-4'],text=True).strip()
address=ipaddress.ip_address(ip)
if address not in ipaddress.ip_network('100.64.0.0/10'): raise SystemExit('IPv4 Tailscale attendue')
if subprocess.check_output(['docker','inspect','--format','{{.State.Running}}','sae-admin'],text=True).strip()!='true': raise SystemExit('sae-admin arrêté')
subprocess.run(['docker','exec','sae-admin','sh','-c','command -v nc >/dev/null'],check=True)
listen=f'TCP4-LISTEN:3300,bind={ip},reuseaddr,fork,max-children=8,range=100.64.0.0/10'
command=[binary,listen,'EXEC:docker exec -i sae-admin nc -N -w 120 10.10.30.21 3000']
os.umask(0o077)
with (LOCAL/'grafana-relay.log').open('ab') as log:
 process=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
time.sleep(0.5)
if process.poll() is not None: raise SystemExit('Démarrage impossible : voir local/grafana-relay.log ; aucun autre relais arrêté')
state={'pid':process.pid,'listen':listen,'url':f'http://{ip}:3300/'}
STATE.write_text(json.dumps(state,indent=2)+'\n')
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open(state['url']+'api/health',timeout=10) as response:
 health=json.load(response)
if health.get('database')!='ok': raise SystemExit('Grafana ne confirme pas une base saine')
print('Grafana disponible :',state['url'],'; authentification Grafana conservée.')

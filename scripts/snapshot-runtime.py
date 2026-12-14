#!/usr/bin/env python3
"""Conserver couches inscriptibles, journaux et métadonnées SAE avant recréation."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[1]
NAMES=['sae-client1','sae-client2','sae-dns','sae-web','sae-ssh','sae-admin','sae-prometheus','sae-grafana','sae-cadvisor']
# Exporter seulement les conteneurs SAE réellement présents ; ne jamais élargir à docker ps global.
containers=[]
for name in NAMES:
 result=subprocess.run(['docker','inspect',name],capture_output=True,text=True)
 if result.returncode: continue
 container=json.loads(result.stdout)[0]
 if container['Config'].get('Labels',{}).get('com.docker.compose.project')!='sae501': raise SystemExit('Nom SAE occupé par un autre projet ; aucun export')
 containers.append(container)
if shutil.disk_usage(ROOT).free<10*1024**3: raise SystemExit('Moins de 10 Gio libres : snapshot refusé avant toute recréation')
os.umask(0o077)
folder=ROOT/'backups'/('runtime-before-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
folder.mkdir(parents=True)
(folder/'inspect.private.json').write_text(json.dumps(containers,indent=2)+'\n')
hashes={}
for container in containers:
 name=container['Name'].lstrip('/')
 with (folder/(name+'-rootfs.tar')).open('xb') as archive:
  subprocess.run(['docker','export',name],stdout=archive,check=True)
 with (folder/(name+'-logs.txt')).open('xb') as log:
  subprocess.run(['docker','logs','--timestamps',name],stdout=log,stderr=subprocess.STDOUT,check=True)
 print('Snapshot conservé :',name,flush=True)
for path in folder.iterdir():
 h=hashlib.sha256()
 with path.open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''): h.update(chunk)
 hashes[path.name]=h.hexdigest()
(folder/'manifest.json').write_text(json.dumps({'sha256':hashes},indent=2)+'\n')
print('Snapshots privés créés ; les volumes et bind mounts sont sauvegardés séparément.')

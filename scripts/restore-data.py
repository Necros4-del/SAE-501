#!/usr/bin/env python3
"""Restaurer dans deux volumes neufs ; aucun volume actif ni .env n'est remplacé."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
import re
import subprocess
import tarfile
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('backup',type=Path)
parser.add_argument('--prefix',required=True,help='nom unique commençant par sae501-restore-')
args=parser.parse_args()
if not re.fullmatch(r'sae501-restore-[a-zA-Z0-9_-]+',args.prefix): parser.error('préfixe non autorisé')
manifest=json.loads((args.backup/'manifest.json').read_text())['sha256']
for role in ['prometheus','grafana']:
 p=args.backup/(role+'-data.tar.gz')
 h=hashlib.sha256()
 with p.open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''): h.update(chunk)
 if h.hexdigest()!=manifest.get(p.name): raise SystemExit('Somme incorrecte : '+p.name)
 with tarfile.open(p) as archive:
  for member in archive:
   for name in [member.name]+([member.linkname] if member.issym() or member.islnk() else []):
    path=PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts: raise SystemExit('Chemin non sûr dans archive : extraction refusée')
 name=args.prefix+'-'+role
 if subprocess.run(['docker','volume','inspect',name],capture_output=True).returncode==0:
  raise SystemExit('Volume déjà présent : aucun écrasement')
image='prom/prometheus@sha256:5ce7540c3c00ef4ab0c9d2c995c6a5b9c421f44b4a115d97a2c7af3b1c21cbb0'
for role in ['prometheus','grafana']:
 name=args.prefix+'-'+role
 subprocess.run(['docker','volume','create','--label','sae501.restore=true',name],check=True,stdout=subprocess.DEVNULL)
 with (args.backup/(role+'-data.tar.gz')).open('rb') as stream:
  subprocess.run(['docker','run','--rm','-i','--network','none','--memory','128m','--cpus','0.25','--user','0:0','--cap-drop','ALL','--cap-add','DAC_OVERRIDE','--cap-add','CHOWN','--cap-add','FOWNER','--security-opt','no-new-privileges:true','--read-only','-v',name+':/restore','--entrypoint','tar',image,'-xzf','-','-C','/restore'],stdin=stream,check=True)
 print('Volume restauré :',name)
print('Vérifier ces volumes avant de modifier .env ; bascule uniquement après validation d’une interruption.')

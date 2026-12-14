#!/usr/bin/env python3
"""Essai de restauration de fichiers factices ; aucune base active n'est utilisée."""
import datetime
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import uuid
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'local'/('restore-fixture-'+uuid.uuid4().hex[:8]); folder.mkdir()
prefix='sae501-restore-test-'+uuid.uuid4().hex[:10]
names=[prefix+'-'+role for role in ['prometheus','grafana']]
for name in names:
 if subprocess.run(['docker','volume','inspect',name],capture_output=True).returncode==0: raise SystemExit('Nom temporaire déjà présent')
manifest={}
for role,uid in [('prometheus',65534),('grafana',472)]:
 data=('fixture-'+role+'\n').encode(); path=folder/(role+'-data.tar.gz')
 with tarfile.open(path,'w:gz') as archive:
  item=tarfile.TarInfo('marker.txt'); item.size=len(data); item.uid=uid; item.gid=uid; item.mode=0o600; archive.addfile(item,io.BytesIO(data))
 manifest[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
(folder/'manifest.json').write_text(json.dumps({'sha256':manifest}))
command=['python3',str(ROOT/'scripts/restore-data.py'),str(folder),'--prefix',prefix]
passed=False
try:
 subprocess.run(command,check=True)
 image='prom/prometheus@sha256:5ce7540c3c00ef4ab0c9d2c995c6a5b9c421f44b4a115d97a2c7af3b1c21cbb0'
 for role,uid in [('prometheus',65534),('grafana',472)]:
  value=subprocess.check_output(['docker','run','--rm','--network','none','--memory','64m','--cpus','0.25','--user','0:0','--cap-drop','ALL','--cap-add','DAC_OVERRIDE','--security-opt','no-new-privileges:true','--read-only','-v',prefix+'-'+role+':/data:ro','--entrypoint','sh',image,'-c','stat -c %u /data/marker.txt; cat /data/marker.txt'],text=True)
  assert value==str(uid)+'\nfixture-'+role+'\n','contenu ou propriétaire incorrect'
 repeated=subprocess.run(command,capture_output=True,text=True)
 assert repeated.returncode!=0 and 'Volume déjà présent' in repeated.stderr,'un volume déjà présent doit être refusé'
 passed=True
 print('PASS restauration fixture : contenu, propriétaires et refus d’écrasement')
finally:
 # Les seuls volumes nettoyés sont ceux créés par cet essai, après vérification du label.
 for name in names:
  value=subprocess.run(['docker','volume','inspect','--format','{{index .Labels "sae501.restore"}}',name],capture_output=True,text=True)
  if value.returncode==0 and value.stdout.strip()=='true': subprocess.run(['docker','volume','rm',name],check=True,stdout=subprocess.DEVNULL)
 (ROOT/'local/restore-fixture-test.json').write_text(json.dumps({'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'passed':passed,'real_databases_tested':False},indent=2)+'\n')

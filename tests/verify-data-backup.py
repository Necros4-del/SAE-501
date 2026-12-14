#!/usr/bin/env python3
"""Restaurer les vraies archives dans des volumes neufs et ouvrir chaque service séparément."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import time
import urllib.parse
import uuid
from data_checks import grafana_summary
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('backup',type=Path)
parser.add_argument('--prefix',required=True)
parser.add_argument('--history',type=Path,required=True,help='état privé contenant les points Prometheus à comparer')
args=parser.parse_args(); os.umask(0o077)
folder=ROOT/'local'/('backup-validation-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')); folder.mkdir()
manifest=json.loads((args.backup/'manifest.json').read_text())['sha256']
for name,expected in manifest.items():
 h=hashlib.sha256()
 with (args.backup/name).open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''): h.update(chunk)
 if h.hexdigest()!=expected: raise SystemExit('Somme incorrecte : '+name)
print('PASS sommes de toutes les archives',flush=True)
# Restaurer les fichiers de provisioning de la même sauvegarde, pas ceux d'une autre révision Git.
frozen=folder/'sources'
with tarfile.open(args.backup/'sources.tar.gz') as archive:
 for member in archive:
  parts=Path(member.name).parts
  if len(parts)<2 or parts[:2]!=('configs','grafana') or '..' in parts: continue
  target=frozen.joinpath(*parts)
  if member.isdir(): target.mkdir(parents=True,exist_ok=True); target.chmod(0o775)
  elif member.isfile():
   target.parent.mkdir(parents=True,exist_ok=True)
   with target.open('xb') as stream: stream.write(archive.extractfile(member).read())
   target.chmod(0o664)


original_db=folder/'grafana-before.db'
with tarfile.open(args.backup/'grafana-data.tar.gz') as archive:
 member=next(m for m in archive if m.name.lstrip('./')=='grafana.db')
 with original_db.open('xb') as output: output.write(archive.extractfile(member).read())
before=grafana_summary(original_db)
print('PASS SQLite sauvegardée : intégrité, utilisateurs et tableaux présents',flush=True)
subprocess.run(['python3',str(ROOT/'scripts/restore-data.py'),str(args.backup),'--prefix',args.prefix],check=True)
state=json.loads(args.history.read_text()) if args.history else {}
config=folder/'prometheus-validation.yml'; config.write_text('global:\n  scrape_interval: 15s\nscrape_configs: []\n'); config.chmod(0o644)
images={'prometheus':'prom/prometheus@sha256:5ce7540c3c00ef4ab0c9d2c995c6a5b9c421f44b4a115d97a2c7af3b1c21cbb0','grafana':'grafana/grafana@sha256:ac461fb352abc50da10a51c7d02462e9c05488f11f53f14b3ad79a8145f638a0'}
results=[]
for role in ['prometheus','grafana']:
 name='sae501-audit-backup-'+role+'-'+uuid.uuid4().hex[:8]; created=False
 command=['docker','run','-d','--name',name,'--label','sae501.audit=backup-validation','--network','none','--memory','512m' if role=='prometheus' else '768m','--cpus','0.5','--pids-limit','128' if role=='prometheus' else '256','--cap-drop','ALL','--security-opt','no-new-privileges:true','--read-only','--tmpfs','/tmp:size=64m,mode=1777']
 command+=['-v',args.prefix+'-'+role+(':/prometheus' if role=='prometheus' else ':/var/lib/grafana')]
 if role=='prometheus': command+=['-v',str(config)+':/audit.yml:ro',images[role],'--config.file=/audit.yml','--storage.tsdb.path=/prometheus']
 else: command+=['-e','GF_PLUGINS_PREINSTALL_DISABLED=true','-v',str(frozen/'configs/grafana/provisioning')+':/etc/grafana/provisioning:ro','-v',str(frozen/'configs/grafana/dashboards')+':/var/lib/grafana/dashboards:ro',images[role]]
 try:
  subprocess.run(command,check=True,capture_output=True,timeout=30); created=True
  url='http://127.0.0.1:'+('9090/-/ready' if role=='prometheus' else '3000/api/health')
  for attempt in range(90):
   time.sleep(1)
   probe=subprocess.run(['docker','exec',name,'wget','-qO-',url],capture_output=True,text=True,timeout=5)
   if probe.returncode==0: break
   running=subprocess.check_output(['docker','inspect','--format','{{.State.Running}}',name],text=True).strip()
   if running!='true': raise RuntimeError('service de validation arrêté')
  else: raise RuntimeError('service de validation non prêt')
  if role=='prometheus':
   assert state.get('history_before'),'points historiques requis pour valider TSDB et WAL'
   for point in state['history_before']:
    url='http://127.0.0.1:9090/api/v1/query?'+urllib.parse.urlencode({'query':point['query'],'time':point['time']})
    value=json.loads(subprocess.check_output(['docker','exec',name,'wget','-qO-',url],text=True))
    assert value['data']['result']==point['result'],'historique restauré différent'
   results.append({'role':role,'passed':True,'historical_points_preserved':len(state['history_before'])})
  else:
   assert json.loads(probe.stdout).get('database')=='ok'
   subprocess.run(['docker','stop','--time','30',name],check=True,stdout=subprocess.DEVNULL)
   after_path=folder/'grafana-opened.db'
   subprocess.run(['docker','cp',name+':/var/lib/grafana/grafana.db',str(after_path)],check=True,stdout=subprocess.DEVNULL)
   after=grafana_summary(after_path)
   assert after==before,'identités ou données Grafana différentes après ouverture'
   results.append({'role':role,'passed':True,'sqlite_integrity_ok':True,'users_dashboards_datasources_preserved':True})
  print('PASS ouverture réelle du volume restauré :',role,flush=True)
 finally:
  if created:
   log=subprocess.run(['docker','logs',name],capture_output=True,text=True)
   (folder/(role+'.log')).write_text(log.stdout+log.stderr)
   subprocess.run(['docker','rm','-f','-v',name],check=True,stdout=subprocess.DEVNULL)
report={'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'backup':str(args.backup),'restore_prefix':args.prefix,'all_archives_hashes_ok':True,'grafana_before':before,'results':results,'passed':all(r['passed'] for r in results)}
(folder/'report.private.json').write_text(json.dumps(report,indent=2)+'\n')
if args.history:
 state['backup_validated']=report['passed']; state['backup_validation_report']=str(folder/'report.private.json'); state['grafana_before']=before
 args.history.write_text(json.dumps(state,indent=2)+'\n')
print('BACKUP_USABLE',report['passed'],'restored_volumes_retained_for_rollback',flush=True)

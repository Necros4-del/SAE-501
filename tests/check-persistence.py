#!/usr/bin/env python3
"""Comparer les vraies données après recréation, avec une courte pause Grafana pour SQLite."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.parse
from data_checks import grafana_summary
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--state',type=Path,default=ROOT/'local/application-state.json')
args=parser.parse_args(); state=json.loads(args.state.read_text()); os.umask(0o077)
assert state['backup_validated'],'sauvegarde préalable non validée'
folder=Path(state['folder']); before=json.loads((folder/'inspect-before.private.json').read_text())
names=[c['Name'] for c in before]
current=json.loads(subprocess.check_output(['docker','inspect',*names],text=True))
checks={}
checks['nine_containers_recreated']=all(c['Id']!=next(b for b in before if b['Name']==c['Name'])['Id'] for c in current)
checks['nine_containers_running']=all(c['State']['Running'] for c in current)
for role,destination in [('prometheus','/prometheus'),('grafana','/var/lib/grafana')]:
 c=next(c for c in current if c['Name']=='/sae-'+role)
 volume=next(m for m in c['Mounts'] if m['Destination']==destination and m['Type']=='volume')['Name']
 checks[role+'_original_volume_reused']=volume==state['old_volumes'][role+'-data']
for index,point in enumerate(state['history_before']):
 url='http://10.10.30.20:9090/api/v1/query?'+urllib.parse.urlencode({'query':point['query'],'time':point['time']})
 data=json.loads(subprocess.check_output(['docker','exec','sae-admin','curl','-fsS','--max-time','8',url],text=True))
 checks['prometheus_historical_point_'+str(index+1)]=data['data']['result']==point['result']
public=subprocess.check_output(['docker','exec','sae-ssh','sh','-c','cat /etc/ssh/hostkeys/ssh_host_ed25519_key.pub 2>/dev/null || cat /etc/ssh/ssh_host_ed25519_key.pub'],text=True).split()[:2]
checks['ssh_identity_preserved']=public==state['ssh_public_before']
# Copier une base fermée : pas de copie SQLite à chaud incohérente.
path=folder/('grafana-after-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.db')
stopped=False
try:
 subprocess.run(['docker','stop','--time','30','sae-grafana'],check=True,stdout=subprocess.DEVNULL); stopped=True
 subprocess.run(['docker','cp','sae-grafana:/var/lib/grafana/grafana.db',str(path)],check=True,stdout=subprocess.DEVNULL)
 after=grafana_summary(path)
 original=state['grafana_before']
 checks['grafana_sqlite_integrity']=after['sqlite_integrity_ok']
 checks['grafana_users_and_credentials_preserved']=after['user_count']==original['user_count'] and after['credentials_fingerprint']==original['credentials_fingerprint']
 checks['grafana_dashboards_preserved']=bool(original['dashboard_uids']) and set(original['dashboard_uids']).issubset(after['dashboard_uids'])
 managed=json.loads((ROOT/'configs/grafana/dashboards/sae501.json').read_text())
 expected=dict(original['dashboard_content_fingerprints'])
 spec={k:v for k,v in managed.items() if k not in ['uid','id','version']}
 expected[managed['uid']]=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 checks['grafana_dashboard_content_matches_sources']=all(after['dashboard_content_fingerprints'].get(uid)==fingerprint for uid,fingerprint in expected.items())
 checks['grafana_datasources_preserved']=set(original['datasource_uids']).issubset(after['datasource_uids'])
finally:
 if stopped: subprocess.run(['docker','start','sae-grafana'],check=True,stdout=subprocess.DEVNULL)
for _ in range(45):
 probe=subprocess.run(['docker','exec','sae-admin','curl','-fsS','--max-time','3','http://10.10.30.21:3000/api/health'],capture_output=True,text=True)
 if probe.returncode==0 and json.loads(probe.stdout).get('database')=='ok': break
 time.sleep(2)
else: raise SystemExit('Grafana non prêt après contrôle de persistance')
report={'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':checks,'passed':all(checks.values())}
output=ROOT/'tests/results'/('persistence-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
output.write_text(json.dumps(report,indent=2)+'\n')
for key,value in checks.items(): print(('PASS ' if value else 'FAIL ')+key)
state['persistence_report']=str(output); state['deployed']=checks['nine_containers_recreated']; args.state.write_text(json.dumps(state,indent=2)+'\n')
raise SystemExit(not report['passed'])

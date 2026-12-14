#!/usr/bin/env python3
"""Arrêter uniquement sae-client2, observer l'alerte, puis le redémarrer."""
import argparse
import datetime
import json
from pathlib import Path
import signal
import subprocess
import time
import urllib.parse
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--allow-stop',action='store_true')
args=parser.parse_args()
if not args.allow_stop: parser.error('validation préalable requise ; fournir --allow-stop')
NAME='sae-client2'
def query(expression):
 url='http://10.10.30.20:9090/api/v1/query?'+urllib.parse.urlencode({'query':expression})
 data=json.loads(subprocess.check_output(['docker','exec','sae-admin','curl','-fsS','--max-time','5',url],text=True))
 if data['status']!='success': raise RuntimeError('requête en erreur')
 return data['data']['result']
info=json.loads(subprocess.check_output(['docker','inspect',NAME],text=True))[0]
if info['Config']['Labels'].get('com.docker.compose.project')!='sae501' or not info['State']['Running']:
 raise SystemExit('Client SAE attendu non actif ; aucun changement')
if not query('sae:expected{name="sae-client2"}'):
 raise SystemExit('Règles SAE non chargées ; aucun arrêt effectué')
result={'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stopped_container':NAME,'detected_absent':False,'alert_firing':False,'restored':False}
stopped=False
signal.signal(signal.SIGTERM,lambda signum,frame:(_ for _ in ()).throw(KeyboardInterrupt()))
try:
 subprocess.run(['docker','stop','--time','10',NAME],check=True,stdout=subprocess.DEVNULL); stopped=True
 start=time.monotonic()
 while time.monotonic()-start<330:
  status=query('sae:container_running{name="sae-client2"}')
  if status and status[0]['value'][1]=='0' and not result['detected_absent']:
   result['detected_absent']=True; print('Conteneur absent détecté',flush=True)
  alerts=query('ALERTS{alertname="SAEConteneurAbsent",name="sae-client2",alertstate="firing"}')
  if alerts:
   result['alert_firing']=True; print('Alerte déclenchée',flush=True); break
  time.sleep(15)
finally:
 if stopped:
  subprocess.run(['docker','start',NAME],check=True,stdout=subprocess.DEVNULL)
  for _ in range(8):
   status=query('sae:container_running{name="sae-client2"}')
   if status and status[0]['value'][1]=='1': result['restored']=True; break
   time.sleep(10)
 folder=ROOT/'tests/results'; folder.mkdir(exist_ok=True)
 (folder/('stopped-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')).write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result),flush=True)
raise SystemExit(not all(result[k] for k in ['detected_absent','alert_firing','restored']))

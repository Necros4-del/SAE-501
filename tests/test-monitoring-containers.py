#!/usr/bin/env python3
"""Démarrage isolé de Grafana et Prometheus avec données temporaires distinctes."""
import datetime
import json
import secrets
from pathlib import Path
import subprocess
import time
import uuid
ROOT=Path(__file__).resolve().parents[1]
c=json.loads(subprocess.check_output(['docker','compose','--project-directory',str(ROOT),'-f',str(ROOT/'compose.yaml'),'-p','sae501','config','--format','json'],text=True))
results=[]
for role in ['prometheus','grafana']:
 settings=c['services'][role]; name='sae501-audit-'+role+'-'+uuid.uuid4().hex[:8]; created=False
 args=['docker','run','-d','--name',name,'--label','sae501.audit=temporary','--network','none','--memory',str(settings['mem_limit']),'--cpus',str(settings['cpus']),'--pids-limit',str(settings['pids_limit']),'--cap-drop','ALL','--security-opt','no-new-privileges:true','--read-only','--tmpfs','/tmp:size=64m,mode=1777']
 if role=='prometheus': args+=['-v',str(ROOT/'configs/prometheus')+':/etc/prometheus:ro']
 else:
  args+=['--tmpfs','/var/lib/grafana:uid=472,gid=0,mode=0700,size=64m','-e','GF_SECURITY_ADMIN_PASSWORD='+secrets.token_hex(24),'-e','GF_PLUGINS_PREINSTALL_DISABLED=true','-v',str(ROOT/'configs/grafana/provisioning')+':/etc/grafana/provisioning:ro','-v',str(ROOT/'configs/grafana/dashboards')+':/var/lib/grafana/dashboards:ro']
 try:
  subprocess.run(args+[settings['image']],check=True,capture_output=True,timeout=30); created=True
  url='http://127.0.0.1:'+('9090/-/ready' if role=='prometheus' else '3000/api/health')
  healthy=False
  for _ in range(20):
   time.sleep(1)
   probe=subprocess.run(['docker','exec',name,'wget','-qO-',url],capture_output=True,text=True,timeout=4)
   if probe.returncode==0: healthy=True; break
  if not healthy: raise RuntimeError('service non prêt')
  if role=='prometheus':
   api=subprocess.check_output(['docker','exec',name,'wget','-qO-','http://127.0.0.1:9090/api/v1/rules'],text=True)
   assert any(g['name']=='sae501' and len(g['rules'])==12 for g in json.loads(api)['data']['groups']),'règles non chargées'
  else: assert json.loads(probe.stdout).get('database')=='ok','base Grafana non saine'
  results.append({'role':role,'passed':True})
  print('PASS',role,flush=True)
 except Exception as error:
  results.append({'role':role,'passed':False,'error':str(error)}); print('FAIL',role,str(error),flush=True)
 finally:
  if created:
   log=subprocess.run(['docker','logs',name],capture_output=True,text=True)
   (ROOT/'local'/('test-'+role+'.log')).write_text(log.stdout+log.stderr)
   subprocess.run(['docker','rm','-f','-v',name],check=True,stdout=subprocess.DEVNULL)
report={'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'results':results}
(ROOT/'local/monitoring-container-tests.json').write_text(json.dumps(report,indent=2)+'\n')
raise SystemExit(any(not r['passed'] for r in results))

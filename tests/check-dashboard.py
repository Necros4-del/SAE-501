#!/usr/bin/env python3
"""Vérifier les neuf requêtes du tableau et les alertes, sans authentification Grafana ni arrêt."""
import argparse
import datetime
import json
import math
from pathlib import Path
import subprocess
import time
import urllib.parse

ROOT=Path(__file__).resolve().parents[1]
EXPECTED={'sae-admin','sae-cadvisor','sae-client1','sae-client2','sae-dns','sae-grafana','sae-prometheus','sae-ssh','sae-web'}
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
if args.output.exists(): raise SystemExit('Rapport existant : aucun écrasement')
def api(path,params=None):
    url='http://10.10.30.20:9090/api/v1/'+path
    if params:url+='?'+urllib.parse.urlencode(params)
    raw=subprocess.check_output(['docker','exec','sae-admin','curl','--fail','--silent','--show-error','--max-time','15',url],text=True,timeout=20)
    data=json.loads(raw)
    if data['status']!='success':raise RuntimeError('Réponse Prometheus en erreur')
    return data['data']
dashboard=json.loads((ROOT/'configs/grafana/dashboards/sae501.json').read_text())
now=time.time();panels=[]
for panel in dashboard['panels']:
    expression=panel['targets'][0]['expr']
    vector=api('query',{'query':expression})['result']
    values=[float(v['value'][1]) for v in vector]
    names={v['metric'].get('name') for v in vector}
    finite=bool(values) and all(math.isfinite(v) for v in values)
    passed=finite
    if panel['id'] in (1,2):passed=passed and names==EXPECTED and all(v>=0 for v in values)
    elif panel['id']==7:passed=passed and names==EXPECTED and all(v==1 for v in values)
    else:passed=passed and (values==[{'3':9,'4':1,'5':1,'6':0,'9':0}.get(str(panel['id']),values[0])])
    result={'id':panel['id'],'title':panel['title'],'passed':passed,'series':len(vector),'values':values}
    if names and names!={None}:result['names']=sorted(n for n in names if n)
    if panel['type']=='timeseries':
        series=api('query_range',{'query':expression,'start':now-900,'end':now,'step':15})['result']
        result['range_series']=len(series)
        result['minimum_samples']=min((len(s['values']) for s in series),default=0)
        result['passed']=result['passed'] and len(series)==len(vector) and result['minimum_samples']>1
    panels.append(result)
    print(('PASS ' if result['passed'] else 'FAIL ')+str(panel['id'])+' '+panel['title'])
groups=api('rules')['groups'];group=next(g for g in groups if g['name']=='sae501')
alert_rules=[{'name':r['name'],'state':r.get('state'),'health':r['health']} for r in group['rules'] if r['type']=='alerting']
alerts=api('alerts')['alerts']
alerts_ok=len(group['rules'])==12 and len(alert_rules)==2 and all(r['health']=='ok' and r['state']=='inactive' for r in alert_rules)
report={'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':'Prometheus via sae-admin ; expressions du tableau versionné','dashboard_uid':dashboard['uid'],'panels':panels,'rules_loaded':len(group['rules']),'alert_rules':alert_rules,'active_alerts':len(alerts),'alerts_ok':alerts_ok,'visual_dashboard_verified':False,'stopped_container_retested':False,'passed':len(panels)==9 and all(p['passed'] for p in panels) and alerts_ok and not alerts}
args.output.parent.mkdir(parents=True,exist_ok=True)
with args.output.open('x') as out:json.dump(report,out,indent=2,ensure_ascii=False);out.write('\n')
print('Alertes :',alert_rules,'; actives :',len(alerts))
raise SystemExit(not report['passed'])

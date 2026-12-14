#!/usr/bin/env python3
"""Vérifications fonctionnelles ciblées ; aucun arrêt et aucune modification de règles."""
import datetime
import json
from pathlib import Path
import re
import subprocess
import time
import urllib.parse
ROOT=Path(__file__).resolve().parents[1]
NAMES=['sae-client1','sae-client2','sae-dns','sae-web','sae-ssh','sae-admin','sae-prometheus','sae-grafana','sae-cadvisor']
results=[]
def record(name,passed,detail=''):
    result={'test':name,'passed':bool(passed),'detail':detail}
    results.append(result); print(('PASS ' if passed else 'FAIL ')+name+(f' : {detail}' if detail else ''))
def run(args,stdin=None,timeout=12):
    return subprocess.run(args,input=stdin,capture_output=True,text=True,timeout=timeout)
def execute(container,*args,stdin=None): return run(['docker','exec']+(['-i'] if stdin is not None else [])+[container,*args],stdin)
def get(url):
    return execute('sae-admin','curl','--fail','--silent','--show-error','--connect-timeout','3','--max-time','8',url)
def query(expr):
    response=get('http://10.10.30.20:9090/api/v1/query?'+urllib.parse.urlencode({'query':expr}))
    if response.returncode: raise RuntimeError('requête Prometheus échouée')
    data=json.loads(response.stdout)
    if data['status']!='success': raise RuntimeError('API Prometheus en erreur')
    return data['data']['result']
try:
    objects=json.loads(subprocess.check_output(['docker','inspect',*NAMES],text=True))
    record('neuf conteneurs actifs',all(o['State']['Running'] for o in objects))
    record('OPNsense actif',run(['virsh','-c','qemu:///system','domstate','opnsense']).stdout.strip()=='running')
    r=execute('sae-client1','ip','route','show','default'); record('passerelle USERS',r.returncode==0 and 'via 10.10.10.1' in r.stdout)
    r=execute('sae-client1','dig','+time=2','+tries=1','+short','web.sae.test'); record('résolution DNS locale',r.returncode==0 and r.stdout.strip()=='10.10.20.20')
    for address in ['10.10.20.20','web.sae.test']:
        r=execute('sae-client1','curl','--silent','--show-error','--max-time','5','-o','/dev/null','-w','%{http_code}',f'http://{address}/')
        record('HTTP '+address,r.returncode==0 and r.stdout=='200')
    pub=execute('sae-ssh','sh','-c','cat /etc/ssh/hostkeys/ssh_host_ed25519_key.pub 2>/dev/null || cat /etc/ssh/ssh_host_ed25519_key.pub')
    if pub.returncode: raise RuntimeError('clé publique hôte indisponible')
    key=pub.stdout.split(); known='10.10.20.30 '+key[0]+' '+key[1]+'\n'
    ssh=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','ConnectTimeout=3','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes','-o','GlobalKnownHostsFile=/dev/null','-i','/root/.ssh/id_ed25519']
    def ssh_test(*args):
        wrapper='known=$(mktemp); trap \'rm -f "$known"\' EXIT; cat >"$known"; ssh -o UserKnownHostsFile="$known" "$@"'
        return execute('sae-admin','sh','-c',wrapper,'sae-ssh-test',*ssh[1:],*args,stdin=known)
    r=ssh_test('adminuser@10.10.20.30','true')
    record('SSH ADMIN par clé et identité vérifiée',r.returncode==0,'code '+str(r.returncode))
    r=ssh_test('adminuser@10.10.20.30','test ! -r /etc/ssh/hostkeys/ssh_host_ed25519_key && test ! -w /etc/ssh/hostkeys')
    record('clé hôte SSH protégée contre adminuser',r.returncode==0)
    r=ssh_test('-o','PreferredAuthentications=password','-o','PubkeyAuthentication=no','adminuser@10.10.20.30','true')
    record('SSH mot de passe refusé',r.returncode==255 and 'Permission denied (publickey)' in r.stderr,'code '+str(r.returncode))
    r=ssh_test('root@10.10.20.30','true')
    record('SSH root refusé',r.returncode==255 and 'Permission denied (publickey)' in r.stderr,'code '+str(r.returncode))
    for title,ip,port in [('SSH USERS interdit','10.10.20.30','22'),('Grafana USERS interdit','10.10.30.21','3000')]:
        start=time.monotonic(); r=execute('sae-client1','nc','-z','-w','3',ip,port); duration=time.monotonic()-start
        record(title,r.returncode!=0 and duration>=2.5,f'code {r.returncode}, durée {duration:.1f}s ; preuve de filtrage réseau, sans attribution à une règle')
    r=get('http://10.10.30.21:3000/api/health'); record('Grafana base saine',r.returncode==0 and json.loads(r.stdout).get('database')=='ok')
    r=get('http://10.10.30.20:9090/-/ready'); record('Prometheus prêt',r.returncode==0 and 'Ready' in r.stdout)
    values=query('up{job="cadvisor"}'); record('cAdvisor collecté',len(values)==1 and values[0]['value'][1]=='1')
    values=query('container_last_seen{name=~"sae-.+"}'); seen={v['metric'].get('name') for v in values}; record('neuf conteneurs dans Prometheus',seen==set(NAMES))
    for metric in ['container_cpu_usage_seconds_total','container_memory_usage_bytes']:
        values=query(metric+'{name=~"sae-.+"}'); record(metric,{v['metric'].get('name') for v in values}==set(NAMES))
    values=query('container_last_seen{name!="",name!~"sae-(admin|cadvisor|client1|client2|dns|grafana|prometheus|ssh|web)"}')
    record('aucune série active hors SAE après filtrage',not values,'nombre '+str(len(values)))
    r=get('http://10.10.30.20:9090/api/v1/rules'); groups=json.loads(r.stdout).get('data',{}).get('groups',[]) if r.returncode==0 else []
    record('règles SAE chargées', any(g.get('name')=='sae501' and len(g.get('rules',[]))==12 for g in groups))
except (Exception,KeyboardInterrupt) as error:
    record('exécution du protocole',False,type(error).__name__)
finally:
    output=ROOT/'tests/results'; output.mkdir(parents=True,exist_ok=True)
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    file=output/('functional-'+stamp+'.json')
    file.write_text(json.dumps({'observed_at':stamp,'results':results},indent=2,ensure_ascii=False)+'\n')
    print('Rapport :',file.relative_to(ROOT))
raise SystemExit(any(not r['passed'] for r in results))

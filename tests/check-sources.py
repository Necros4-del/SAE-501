#!/usr/bin/env python3
"""Contrôles des invariants du projet, sans lancement ni arrêt de service."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import yaml
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--offline',action='store_true',help='contrôler le clone sans inspecter les volumes actifs')
parser.add_argument('--without-compose',action='store_true',help='contrôle YAML statique pour CI sans Docker (inclut --offline)')
args=parser.parse_args()
args.offline = args.offline or args.without_compose
errors=[]
def check(name,condition):
    print(('PASS ' if condition else 'FAIL ')+name)
    if not condition: errors.append(name)
command=['docker','compose','--project-directory',str(ROOT),'-f',str(ROOT/'compose.yaml'),'-p','sae501']
if args.without_compose:
    config=yaml.safe_load((ROOT/'compose.yaml').read_text())
    for service in config['services'].values():
        service['mem_limit']=int(service['mem_limit'].rstrip('m'))*1024*1024
        service['volumes']=[{'type':'bind' if v.split(':')[0].startswith(('.','/')) else 'volume','source':v.split(':')[0],'target':v.split(':')[1]} for v in service.get('volumes',[])]
else:
    result=subprocess.run(command+['config','--format','json'],capture_output=True,text=True)
    if result.returncode: raise SystemExit('Compose invalide (contenu non affiché pour protéger les variables locales)')
    config=json.loads(result.stdout)
expected={'client1':('users','10.10.10.10'),'client2':('users','10.10.10.11'),'dns':('servers','10.10.20.10'),'web':('servers','10.10.20.20'),'ssh-server':('servers','10.10.20.30'),'admin':('admin','10.10.30.10'),'prometheus':('admin','10.10.30.20'),'grafana':('admin','10.10.30.21'),'cadvisor':('admin','10.10.30.22')}
check('neuf services attendus',set(config['services'])==set(expected))
for name,(network,address) in expected.items():
    service=config['services'][name]
    check(name+' IP et segment conservés',service['networks'][network]['ipv4_address']==address and set(service['networks'])=={network})
    check(name+' ressources limitées',int(service.get('mem_limit',0))>0 and float(service.get('cpus',0))>0 and service.get('pids_limit',0)>0)
    check(name+' protections explicites','ALL' in service.get('cap_drop',[]) and any(x in ['no-new-privileges:true','no-new-privileges'] for x in service.get('security_opt',[])) and not service.get('privileged',False))
    check(name+' absence publication hôte',not service.get('ports'))
    check(name+' rotation des logs',service.get('logging',{}).get('options',{}).get('max-file')=='3')
for name,parent in [('users','br-users'),('servers','br-servers'),('admin','br-admin')]:
    network=config['networks'][name]
    check(name+' macvlan conservé',network['driver']=='macvlan' and network['driver_opts']['parent']==parent)
for service,dest,logical in [('prometheus','/prometheus','prometheus-data'),('grafana','/var/lib/grafana','grafana-data')]:
    check(service+' volume déclaré',any(v['type']=='volume' and v['target']==dest and v['source']==logical for v in config['services'][service]['volumes']))
    current=None if args.offline else subprocess.run(['docker','inspect','--format','{{json .Mounts}}','sae-'+service],capture_output=True,text=True)
    if current is not None and current.returncode==0:
        live=next(v['Name'] for v in json.loads(current.stdout) if v['Destination']==dest)
        check(service+' volume actuel préservé',config['volumes'][logical]['name']==live)
mounts={v['source'] for v in config['services']['cadvisor']['volumes']}
check('cAdvisor sans racine hôte ni stockage Docker',not mounts.intersection({'/','/var/lib/docker','/dev/disk','/var/run'}))
for p in (ROOT/'images').glob('*/Dockerfile'):
    check(str(p.relative_to(ROOT))+' base fixée',bool(re.search(r'^FROM .+@sha256:[0-9a-f]{64}$',p.read_text(),re.M)))
check('au moins deux Dockerfiles',len(list((ROOT/'images').glob('*/Dockerfile')))>=2)
for p in [ROOT/'deploy.sh',*list((ROOT/'scripts').glob('*.sh'))]:
    check(str(p.relative_to(ROOT))+' syntaxe shell',subprocess.run(['bash','-n',str(p)],capture_output=True).returncode==0)
for p in (ROOT/'configs').rglob('*.yml'): yaml.safe_load(p.read_text())
for p in (ROOT/'configs').rglob('*.yaml'): yaml.safe_load(p.read_text())
for p in (ROOT/'configs').rglob('*.json'): json.loads(p.read_text())
git=['git','-C',str(ROOT),'-c','safe.directory='+str(ROOT)]
sensitive=['.env','configs/ssh/admin_key','configs/opnsense/config.xml','configs/opnsense/config-backup-private.xml','local/ssh-hostkeys/ssh_host_ed25519_key','runtime/opnsense-config.img']
for path in sensitive:
    check(path+' ignoré',subprocess.run(git+['check-ignore','-q',path],capture_output=True).returncode==0)
check('audit des secrets et historique Git',subprocess.run([sys.executable,str(ROOT/'scripts/audit-secrets.py')]).returncode==0)
check('.env mode 600',((ROOT/'.env').stat().st_mode & 0o777)==0o600)
print(f'Résultat : {len(errors)} échec(s).')
sys.exit(bool(errors))

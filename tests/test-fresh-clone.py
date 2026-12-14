#!/usr/bin/env python3
"""Deux clones indépendants, nouveaux secrets et supports FAT ; aucune VM ni volume créé."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
GIT=['git','-c','safe.directory='+str(ROOT),'-c','safe.directory='+str(ROOT/'.git')]
os.umask(0o077)
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
base=ROOT/'local'/('fresh-clone-'+stamp); base.mkdir(parents=True)
env=os.environ.copy()
tools=ROOT/'local/tools/mtools/usr/bin'
if tools.is_dir(): env['PATH']=str(tools)+os.pathsep+env['PATH']
def run(args,cwd,log):
    with log.open('ab') as out:
        subprocess.run(args,cwd=cwd,env=env,stdout=out,stderr=out,check=True,timeout=120)
identities=[]
for index in (1,2):
    clone=base/f'clone {index}'; log=base/f'clone-{index}.log'
    run(GIT+['clone','--no-hardlinks',str(ROOT),str(clone)],ROOT,log)
    if (clone/'.env').exists() or (clone/'local').exists(): raise SystemExit('Des paramètres locaux ont été publiés dans Git')
    run(['./deploy.sh','--prepare-fresh'],clone,log)
    run(['python3','scripts/build-opnsense-config.py'],clone,log)
    files=['.env','configs/ssh/admin_key','configs/ssh/admin_key.pub','local/ssh-hostkeys/ssh_host_ed25519_key','local/ssh-hostkeys/ssh_host_ed25519_key.pub','configs/ssh/known_hosts','local/opnsense/config.xml','local/opnsense/root-password.txt']
    signatures={f:hashlib.sha256((clone/f).read_bytes()).hexdigest() for f in files}
    run(['./deploy.sh','--prepare-fresh'],clone,log)
    run(['python3','scripts/build-opnsense-config.py'],clone,log)
    assert signatures=={f:hashlib.sha256((clone/f).read_bytes()).hexdigest() for f in files},'Préparation non idempotente'
    settings=dict(line.split('=',1) for line in (clone/'.env').read_text().splitlines())
    assert settings['PROMETHEUS_DATA_VOLUME']=='sae501_prometheus-data'
    assert settings['GRAFANA_DATA_VOLUME']=='sae501_grafana-data'
    assert settings['GRAFANA_ROOT_URL']=='http://localhost:3000/'
    run(['./scripts/create-opnsense-config-disk.sh','--config',str(clone/'local/opnsense/config.xml')],clone,log)
    disk=clone/'local/opnsense-config.img'; before=hashlib.sha256(disk.read_bytes()).digest()
    run(['./scripts/create-opnsense-config-disk.sh','--config',str(clone/'local/opnsense/config.xml')],clone,log)
    assert hashlib.sha256(disk.read_bytes()).digest()==before
    # Le déplacement après préparation révèle les chemins absolus persistés par erreur.
    moved=base/f'clone déplacé {index}'; clone.rename(moved); clone=moved
    run(['python3','tests/check-sources.py','--offline'],clone,log)
    run(['python3','tests/check-sources.py','--without-compose'],clone,log)
    run(['python3','-m','unittest','discover','-s','tests','-p','test_offline_*.py'],clone,log)
    guard_env=env|{'OPNSENSE_ISO':str(clone/'README.md'),'OPNSENSE_ISO_SHA256':'0'*64}
    guard=subprocess.run(['./scripts/reconstruct.sh','--create-new-host'],cwd=clone,env=guard_env,capture_output=True,text=True,timeout=10)
    assert guard.returncode!=0 and 'hôte avec des conteneurs' in guard.stderr,'Garde-fou hôte actif absent'
    identities.append(signatures)
for key in ('.env','configs/ssh/admin_key','local/ssh-hostkeys/ssh_host_ed25519_key','local/opnsense/config.xml','local/opnsense/root-password.txt'):
    assert identities[0][key]!=identities[1][key],'Secret partagé entre deux installations neuves'
report={'observed_at':stamp,'git_commit':subprocess.check_output(GIT+['rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'passed':True,'clones':2,'independent_secrets':True,'idempotent':True,'paths_with_spaces_and_move':True,'fat_xml_roundtrip':True,'existing_host_guard':True,'vm_installation_tested':False,'services_started':False,'new_volumes_created':False}
out=ROOT/'tests/results'; out.mkdir(parents=True,exist_ok=True)
(out/f'fresh-clone-{stamp}.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))

#!/usr/bin/env python3
"""Construire et tester les rôles un par un, sans recréer un service actif."""
import argparse
import datetime
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import uuid
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build',action='store_true',help='construit des images candidates, sans changer les tags utilisés en production')
parser.add_argument('--services',nargs='+',choices=['dns','web','ssh-server','client1','admin'],default=['dns','web','ssh-server','client1','admin'])
options=parser.parse_args()
if not options.build: parser.error('--build requis pour ce test isolé')
config=json.loads(subprocess.check_output(['docker','compose','--project-directory',str(ROOT),'-f',str(ROOT/'compose.yaml'),'-p','sae501','config','--format','json'],text=True))
output=ROOT/'local/image-tests'; output.mkdir(parents=True,exist_ok=True)
report=[]
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
with tempfile.TemporaryDirectory(prefix='sae501-keys-',dir=output) as temp:
    temp=Path(temp); key=temp/'admin_key'
    subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(key)],check=True)
    for service in options.services:
        settings=config['services'][service]; tag=f'sae501-audit-{service}:{stamp.lower()}'
        name='sae501-audit-image-'+uuid.uuid4().hex[:8]; created=False
        try:
            print('BUILD',service,flush=True)
            with (output/(service+'-build.log')).open('w') as log:
                build=subprocess.run(['docker','build','-t',tag,settings['build']['context']],stdout=log,stderr=subprocess.STDOUT,timeout=600)
            if build.returncode: raise RuntimeError('construction échouée ; voir le journal local')
            args=['docker','run','-d','--name',name,'--label','sae501.audit=temporary','--network','none','--memory',str(settings['mem_limit']),'--cpus',str(settings['cpus']),'--pids-limit',str(settings['pids_limit']),'--cap-drop','ALL','--security-opt','no-new-privileges:true']
            for cap in settings.get('cap_add',[]): args+=['--cap-add',cap]
            if settings.get('read_only'): args+=['--read-only']
            for value in settings.get('tmpfs',[]): args+=['--tmpfs',value]
            if service=='dns': args+=['-v',f'{ROOT}/configs/dns/dnsmasq.conf:/etc/dnsmasq.conf:ro']
            if service=='ssh-server':
                hostkeys=temp/'hostkeys'; hostkeys.mkdir()
                args+=['-v',f'{key}.pub:/tmp/admin_key.pub:ro','-v',f'{key}:/tmp/audit-key:ro','-v',f'{hostkeys}:/etc/ssh/hostkeys']
            if service=='admin': args+=['-v',f'{key}:/root/.ssh/id_ed25519:ro']
            subprocess.run(args+[tag],check=True,capture_output=True,timeout=30); created=True
            time.sleep(2)
            def execute(*args,stdin=None):
                return subprocess.run(['docker','exec']+(['-i'] if stdin is not None else [])+[name,*args],input=stdin,capture_output=True,text=True,timeout=15)
            if service=='dns':
                result=execute('dig','+time=2','+tries=1','+short','@127.0.0.1','web.sae.test')
                assert result.returncode==0 and result.stdout.strip()=='10.10.20.20','résolution DNS candidate'
            elif service=='web':
                result=execute('wget','-qO-','http://127.0.0.1/')
                assert result.returncode==0 and 'SAE5.01' in result.stdout,'page HTTP candidate'
            elif service=='ssh-server':
                public=execute('cat','/etc/ssh/hostkeys/ssh_host_ed25519_key.pub').stdout.split()
                known='127.0.0.1 '+public[0]+' '+public[1]+'\n'
                ssh=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=3','-o','StrictHostKeyChecking=yes','-o','GlobalKnownHostsFile=/dev/null','-i','/tmp/audit-key']
                def ssh_test(*args):
                    wrapper='known=$(mktemp); trap \'rm -f "$known"\' EXIT; cat >"$known"; ssh -o UserKnownHostsFile="$known" "$@"'
                    return execute('sh','-c',wrapper,'sae-ssh-test',*ssh[1:],*args,stdin=known)
                result=ssh_test('adminuser@127.0.0.1','true')
                assert result.returncode==0,'SSH par clé candidat'
                result=ssh_test('root@127.0.0.1','true')
                assert result.returncode==255 and 'Permission denied (publickey)' in result.stderr,'root doit être refusé'
                result=ssh_test('-o','PreferredAuthentications=password','-o','PubkeyAuthentication=no','adminuser@127.0.0.1','true')
                assert result.returncode==255 and 'Permission denied (publickey)' in result.stderr,'mot de passe doit être refusé'
                result=execute('/usr/sbin/sshd','-T'); values=dict(line.split(' ',1) for line in result.stdout.splitlines())
                assert all(values.get(k)==v for k,v in {'permitrootlogin':'no','pubkeyauthentication':'yes','passwordauthentication':'no','kbdinteractiveauthentication':'no'}.items()),'configuration effective SSH'
            else:
                result=execute('ping','-c','1','-W','2','127.0.0.1'); assert result.returncode==0,'ICMP local avec NET_RAW'
                if service=='admin':
                    result=execute('ssh-keygen','-y','-f','/root/.ssh/id_ed25519')
                    assert result.returncode==0 and result.stdout.split()[:2]==Path(str(key)+'.pub').read_text().split()[:2],'clé montée accessible sans affichage'
            report.append({'service':service,'passed':True,'image':tag}); print('PASS',service,flush=True)
        except Exception as error:
            report.append({'service':service,'passed':False,'error':str(error)}); print('FAIL',service,str(error),flush=True)
        finally:
            if created:
                if service=='ssh-server':
                    # Ce répertoire appartient uniquement à la fixture temporaire.
                    subprocess.run(['docker','exec',name,'chown','-R',f'{os.getuid()}:{os.getgid()}','/etc/ssh/hostkeys'],check=True)
                log=subprocess.run(['docker','logs',name],capture_output=True,text=True)
                (output/(service+'-runtime.log')).write_text(log.stdout+log.stderr)
                subprocess.run(['docker','rm','-f',name],check=True,stdout=subprocess.DEVNULL)
file=output/('results-'+stamp+'.json'); file.write_text(json.dumps({'observed_at':stamp,'results':report},indent=2)+'\n')
print('REPORT',file.relative_to(ROOT))
raise SystemExit(any(not r['passed'] for r in report))

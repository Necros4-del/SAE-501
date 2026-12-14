#!/usr/bin/env python3
"""Vérifier Docker et les limites/protections réellement appliquées par le noyau."""
import datetime
import json
from pathlib import Path
import stat
import subprocess
ROOT=Path(__file__).resolve().parents[1]
config=json.loads(subprocess.check_output(['docker','compose','--project-directory',str(ROOT),'-f',str(ROOT/'compose.yaml'),'-p','sae501','config','--format','json'],text=True))
names=[s['container_name'] for s in config['services'].values()]
objects=json.loads(subprocess.check_output(['docker','inspect',*names],text=True))
CAP_BITS={'CHOWN':0,'DAC_OVERRIDE':1,'FOWNER':3,'SETGID':6,'SETUID':7,'NET_BIND_SERVICE':10,'NET_RAW':13,'SYS_CHROOT':18,'AUDIT_WRITE':29}
results=[]
for c in objects:
 service=c['Config']['Labels']['com.docker.compose.service']; expected=config['services'][service]; host=c['HostConfig']; checks={}
 checks['running']=c['State']['Running']
 checks['memory_config']=host['Memory']==int(expected['mem_limit'])
 checks['cpu_config']=host['NanoCpus']==round(float(expected['cpus'])*1e9)
 checks['pid_config']=host['PidsLimit']==expected['pids_limit']
 checks['not_privileged']=not host['Privileged']
 checks['no_new_privileges_config']='no-new-privileges' in ' '.join(host.get('SecurityOpt') or [])
 checks['cap_drop_all']='ALL' in (host.get('CapDrop') or [])
 checks['readonly_config']=host['ReadonlyRootfs']==expected.get('read_only',False)
 checks['log_rotation']=host['LogConfig']['Config'].get('max-size')=='10m' and host['LogConfig']['Config'].get('max-file')=='3'
 checks['no_published_ports']=not host.get('PortBindings')
 pid=c['State']['Pid']
 status={line.split(':',1)[0]:line.split(':',1)[1].strip() for line in (Path('/proc')/str(pid)/'status').read_text().splitlines() if ':' in line}
 checks['no_new_privileges_kernel']=status.get('NoNewPrivs')=='1'
 allowed=sum(1<<CAP_BITS[name.removeprefix('CAP_')] for name in expected.get('cap_add',[]))
 checks['cap_bounding_kernel']=int(status['CapBnd'],16) & ~allowed==0
 checks['cap_effective_kernel']=int(status['CapEff'],16) & ~allowed==0
 cgline=next(line for line in (Path('/proc')/str(pid)/'cgroup').read_text().splitlines() if line.startswith('0::'))
 cg=Path('/sys/fs/cgroup')/cgline.split('::',1)[1].lstrip('/')
 memory=int((cg/'memory.max').read_text()); pids=int((cg/'pids.max').read_text()); quota,period=(cg/'cpu.max').read_text().split()
 checks['memory_kernel']=memory==int(expected['mem_limit'])
 checks['pid_kernel']=pids==expected['pids_limit']
 checks['cpu_kernel']=quota!='max' and abs(int(quota)/int(period)-float(expected['cpus']))<1e-6
 events=dict(line.split() for line in (cg/'memory.events').read_text().splitlines())
 checks['no_oom_kill']=int(events.get('oom_kill','0'))==0
 mounts=subprocess.check_output(['docker','exec',c['Name'],'cat','/proc/mounts'],text=True)
 root_options=next(line.split()[3].split(',') for line in mounts.splitlines() if line.split()[1]=='/')
 checks['readonly_kernel']=('ro' in root_options)==expected.get('read_only',False)
 peak=int((cg/'memory.peak').read_text()) if (cg/'memory.peak').exists() else None
 current_pids=int((cg/'pids.current').read_text())
 results.append({'service':service,'passed':all(checks.values()),'checks':checks,'memory_max':memory,'memory_peak':peak,'cpus':int(quota)/int(period) if quota!='max' else None,'pids_max':pids,'pids_current':current_pids})
 print(('PASS ' if all(checks.values()) else 'FAIL ')+service+(' '+','.join(k for k,v in checks.items() if not v) if not all(checks.values()) else ''))
cadvisor=next(c for c in objects if c['Name']=='/sae-cadvisor')
mounts=cadvisor['Mounts']
minimal_mounts={m['Source'] for m in mounts}=={'/sys','/var/run/docker.sock','/run/containerd/containerd.sock'} and all(not m['RW'] for m in mounts)
sockets=all(stat.S_ISSOCK(Path(p).stat().st_mode) for p in ['/var/run/docker.sock','/run/containerd/containerd.sock'])
report={'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'results':results,'cadvisor_minimal_readonly_mounts':minimal_mounts,'cadvisor_unix_sockets_confirmed':sockets,'socket_readonly_is_api_authorization':False,'daemon_write_calls_tested':False,'passed':all(r['passed'] for r in results) and minimal_mounts and sockets}
folder=ROOT/'tests/results'; folder.mkdir(exist_ok=True)
file=folder/('runtime-security-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json'); file.write_text(json.dumps(report,indent=2)+'\n')
print('REPORT',file.relative_to(ROOT),'PASSED',report['passed'])
raise SystemExit(not report['passed'])

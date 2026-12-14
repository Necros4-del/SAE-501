#!/usr/bin/env python3
"""Un seul collecteur temporaire, sans réseau exposé ni accès aux fichiers du projet."""
import argparse
import datetime
import json
from pathlib import Path
import re
import subprocess
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
IMAGE = 'gcr.io/cadvisor/cadvisor@sha256:3de2bd5203120b866d74a9b283b2ffb8ec382fbf9dc321814700c6ea6f44ec57'
EXPECTED = {'sae-client1','sae-client2','sae-dns','sae-web','sae-ssh','sae-admin','sae-prometheus','sae-grafana','sae-cadvisor'}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--with-proc', action='store_true')
options = parser.parse_args()
name = 'sae501-audit-cadvisor-' + uuid.uuid4().hex[:8]
args = ['docker','run','-d','--name',name,'--label','sae501.audit=temporary','--network','none','--memory','512m','--cpus','0.5','--pids-limit','128','--cap-drop','ALL','--security-opt','no-new-privileges:true','--read-only','--tmpfs','/tmp:rw,noexec,nosuid,size=32m','-v','/sys:/sys:ro','-v','/var/run/docker.sock:/var/run/docker.sock:ro','-v','/run/containerd/containerd.sock:/run/containerd/containerd.sock:ro']
if options.with_proc:
    args += ['-v','/proc:/rootfs/proc:ro']
args += [IMAGE,'--logtostderr','--docker_only=true','--disable_root_cgroup_stats=true','--store_container_labels=false','--whitelisted_container_labels=com.docker.compose.project,com.docker.compose.service','--enable_metrics=cpu,memory','--housekeeping_interval=15s']
created = False
try:
    subprocess.run(args,check=True,stdout=subprocess.DEVNULL,timeout=30)
    created = True
    time.sleep(20)
    state = json.loads(subprocess.check_output(['docker','inspect',name],text=True))[0]['State']
    logs = subprocess.run(['docker','logs','--tail','100',name],capture_output=True,text=True)
    output = ROOT/'local'; output.mkdir(exist_ok=True)
    suffix = 'proc' if options.with_proc else 'no-proc'
    (output/f'cadvisor-{suffix}.log').write_text(logs.stdout+logs.stderr)
    metrics = subprocess.run(['docker','exec',name,'wget','-qO-','http://127.0.0.1:8080/metrics'],capture_output=True,text=True,timeout=20)
    results = {}
    for metric in ['container_last_seen','container_cpu_usage_seconds_total','container_memory_usage_bytes','container_network_receive_bytes_total']:
        found = set()
        for line in metrics.stdout.splitlines():
            if line.startswith(metric+'{'):
                match = re.search(r'(?:[{,])name="(sae-[^"]+)"',line)
                if match: found.add(match.group(1))
        results[metric] = sorted(found & EXPECTED)
    passed = state['Running'] and metrics.returncode == 0 and all(set(results[k]) == EXPECTED for k in ['container_last_seen','container_cpu_usage_seconds_total','container_memory_usage_bytes'])
    report = {'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'with_proc':options.with_proc,'passed':passed,'metrics':results}
    (output/f'cadvisor-{suffix}.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if passed else 1)
finally:
    if created: subprocess.run(['docker','rm','-f',name],check=True,stdout=subprocess.DEVNULL)

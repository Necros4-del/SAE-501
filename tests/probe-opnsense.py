#!/usr/bin/env python3
"""Deux connexions de démonstration ciblées ; un timeout seul n'attribue pas le refus à PF."""
import datetime
import json
from pathlib import Path
import subprocess
import time
ROOT=Path(__file__).resolve().parents[1]
results=[]
for ip,port in [('10.10.20.30','22'),('10.10.30.21','3000')]:
    stamp=datetime.datetime.now(datetime.timezone.utc).isoformat(); start=time.monotonic()
    p=subprocess.run(['docker','exec','sae-client1','nc','-z','-w','3',ip,port],capture_output=True,timeout=8)
    elapsed=time.monotonic()-start
    result={'utc':stamp,'source':'10.10.10.10','destination':ip,'port':int(port),'returncode':p.returncode,'seconds':round(elapsed,2),'timeout_observed':p.returncode!=0 and elapsed>=2.5}
    results.append(result); print(json.dumps(result))
out=ROOT/'tests/results'; out.mkdir(parents=True,exist_ok=True)
file=out/('opnsense-probes-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
file.write_text(json.dumps({'probes':results,'pf_attribution_verified':False},indent=2)+'\n')
raise SystemExit(any(not x['timeout_observed'] for x in results))

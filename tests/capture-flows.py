#!/usr/bin/env python3
"""Trois captures ciblées sur des conteneurs SAE, sans capture globale de l'hôte."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import time
import uuid
ROOT=Path(__file__).resolve().parents[1]
os.umask(0o077)
output=ROOT/'pcaps'; output.mkdir(exist_ok=True)
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
results=[]
def execute(container,*args,stdin=None):
 return subprocess.run(['docker','exec']+(['-i'] if stdin is not None else [])+[container,*args],input=stdin,capture_output=True,text=True,timeout=12)
def capture(title,container,filter_text,action):
 path=output/(stamp+'-'+title+'.pcap')
 with path.open('xb') as stream:
  process=subprocess.Popen(['docker','exec',container,'timeout','8','tcpdump','-Z','root','-p','-i','eth0','-U','-w','-',filter_text],stdout=stream,stderr=subprocess.PIPE)
  time.sleep(1)
  result=action()
  _,stderr=process.communicate(timeout=12)
 decoded=subprocess.run(['tcpdump','-nn','-r',str(path)],capture_output=True,text=True,timeout=10)
 lines=decoded.stdout.splitlines()
 checks={'dns-http':any(' A? web.sae.test.' in line for line in lines) and any('.80:' in line or '.80 >' in line for line in lines),'ssh-interdit':any('Flags [S]' in line for line in lines) and not any('Flags [S.]' in line for line in lines),'ssh-admin':any('Flags [S.]' in line for line in lines)}
 passed=decoded.returncode==0 and bool(lines) and checks[title] and (result.returncode==0 if title!='ssh-interdit' else result.returncode!=0)
 results.append({'capture':str(path.relative_to(ROOT)),'passed':passed,'packets':len(lines),'action_exit':result.returncode,'tcpdump_exit':process.returncode})
 print(('PASS ' if passed else 'FAIL ')+title+' : '+str(len(lines))+' paquets')
 return passed
capture('dns-http','sae-client1','(host 10.10.20.10 and port 53) or (host 10.10.20.20 and tcp port 80)',lambda:execute('sae-client1','sh','-c','dig +time=2 +tries=1 web.sae.test >/dev/null && curl -fsS --max-time 4 http://web.sae.test/ >/dev/null'))
capture('ssh-interdit','sae-client1','host 10.10.20.30 and tcp port 22',lambda:execute('sae-client1','nc','-z','-w','3','10.10.20.30','22'))
pub=execute('sae-ssh','sh','-c','cat /etc/ssh/hostkeys/ssh_host_ed25519_key.pub 2>/dev/null || cat /etc/ssh/ssh_host_ed25519_key.pub').stdout.split()
known='10.10.20.30 '+pub[0]+' '+pub[1]+'\n'
wrapper='known=$(mktemp); trap \'rm -f "$known"\' EXIT; cat >"$known"; ssh -F /dev/null -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=yes -o GlobalKnownHostsFile=/dev/null -o UserKnownHostsFile="$known" -o IdentitiesOnly=yes -i /root/.ssh/id_ed25519 adminuser@10.10.20.30 true'
capture('ssh-admin','sae-admin','host 10.10.20.30 and tcp port 22',lambda:execute('sae-admin','sh','-c',wrapper,stdin=known))
# Erreur HTTP volontaire et bénigne pour démontrer la consultation des journaux.
needle='sae-test-404-'+uuid.uuid4().hex[:12]
r=execute('sae-client1','curl','-sS','--max-time','4','-o','/dev/null','-w','%{http_code}','http://10.10.20.20/'+needle)
logs=subprocess.run(['docker','logs','--since','1m','sae-web'],capture_output=True,text=True)
matching=[line for line in (logs.stdout+logs.stderr).splitlines() if needle in line]
results.append({'test':'erreur HTTP visible dans logs','passed':r.returncode==0 and r.stdout=='404' and bool(matching),'observed_lines':matching})
folder=ROOT/'tests/results'; folder.mkdir(parents=True,exist_ok=True)
(folder/('captures-'+stamp+'.json')).write_text(json.dumps({'observed_at':stamp,'results':results},indent=2,ensure_ascii=False)+'\n')
print('LOG_404',results[-1]['passed'])
raise SystemExit(any(not item['passed'] for item in results))

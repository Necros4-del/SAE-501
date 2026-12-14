#!/usr/bin/env python3
"""Installer seulement le service de l'utilisateur courant, sans sudo."""
import datetime
import os
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
user=__import__('pwd').getpwuid(os.getuid()).pw_name
runtime=subprocess.check_output(['loginctl','show-user',user,'-p','RuntimePath','--value'],text=True).strip()
env=os.environ.copy(); env['XDG_RUNTIME_DIR']=runtime; env['DBUS_SESSION_BUS_ADDRESS']='unix:path='+runtime+'/bus'
subprocess.run(['systemctl','--user','show-environment'],env=env,check=True,stdout=subprocess.DEVNULL)
name='sae501-grafana-relay.service'
text=(root/'configs/systemd'/(name+'.in')).read_text().replace('@PROJECT_DIR@',str(root))
directory=Path.home()/'.config/systemd/user'; directory.mkdir(parents=True,exist_ok=True)
target=directory/name
if target.exists() and target.read_text()!=text:
 backup=directory/(name+'.before-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%f'))
 backup.write_bytes(target.read_bytes())
target.write_text(text)
subprocess.run(['systemctl','--user','daemon-reload'],env=env,check=True)
subprocess.run(['systemctl','--user','enable','--now',name],env=env,check=True)
subprocess.run(['systemctl','--user','is-enabled',name],env=env,check=True)
subprocess.run(['systemctl','--user','is-active',name],env=env,check=True)
print('Service utilisateur installé ; aucun service système redémarré.')

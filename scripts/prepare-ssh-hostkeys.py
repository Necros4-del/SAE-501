#!/usr/bin/env python3
"""Conserver l'identité ED25519 du SSH actif, sans afficher de clé privée."""
import argparse
import os
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--fresh',action='store_true',help='générer une nouvelle identité sans consulter le serveur actif')
args=parser.parse_args()
os.umask(0o077)
target=root/'local/ssh-hostkeys'; target.mkdir(parents=True,exist_ok=True)
private=target/'ssh_host_ed25519_key'; public=target/'ssh_host_ed25519_key.pub'
exists=None if args.fresh else subprocess.run(['docker','inspect','--format','{{.State.Running}}','sae-ssh'],capture_output=True,text=True)
if exists is not None and exists.returncode==0 and exists.stdout.strip()=='true':
    running_path=subprocess.check_output(['docker','exec','sae-ssh','sh','-c','if [ -f /etc/ssh/hostkeys/ssh_host_ed25519_key.pub ]; then printf /etc/ssh/hostkeys/ssh_host_ed25519_key; else printf /etc/ssh/ssh_host_ed25519_key; fi'],text=True).strip()
    running_public=subprocess.check_output(['docker','exec','sae-ssh','cat',running_path+'.pub'],text=True)
    if public.exists() and public.read_text().split()[:2]!=running_public.split()[:2]:
        raise SystemExit('Identité locale différente du serveur actif : aucune clé remplacée')
    if private.exists()!=public.exists(): raise SystemExit('Sauvegarde de clé hôte incomplète : intervention du propriétaire nécessaire')
    if not private.exists():
        for name in ['ssh_host_ed25519_key','ssh_host_ed25519_key.pub']:
            subprocess.run(['docker','cp','sae-ssh:'+running_path+('.pub' if name.endswith('.pub') else ''),str(target/name)],check=True,stdout=subprocess.DEVNULL)
        private.chmod(0o600); public.chmod(0o644)
        print('Identité ED25519 existante sauvegardée localement, sans affichage.')
    else: print('Identité hôte sauvegardée déjà présente, conservée.')
else:
    if private.exists()!=public.exists(): raise SystemExit('Paire de clés hôte incomplète : aucun écrasement')
    if not private.exists():
        subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(private)],check=True)
        print('Nouvelle identité hôte créée pour une installation neuve.')
key=public.read_text().split()
known=root/'configs/ssh/known_hosts'
known.parent.mkdir(parents=True,exist_ok=True)
expected='10.10.20.30 '+key[0]+' '+key[1]+'\n'
if known.exists() and known.read_text()!=expected: raise SystemExit('known_hosts existant différent : aucun écrasement')
if not known.exists(): known.write_text(expected); known.chmod(0o644)
print('known_hosts établi depuis la clé hôte de confiance.')

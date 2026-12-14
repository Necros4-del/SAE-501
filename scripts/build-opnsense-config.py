#!/usr/bin/env python3
"""Générer une configuration privée neuve depuis le modèle public, jamais depuis les secrets du serveur."""
import argparse
import os
from pathlib import Path
import secrets
import subprocess
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--template',type=Path,default=ROOT/'configs/opnsense/config.template.xml')
    p.add_argument('--output',type=Path,default=ROOT/'local/opnsense/config.xml')
    p.add_argument('--password-output',type=Path,default=ROOT/'local/opnsense/root-password.txt')
    a=p.parse_args(); os.umask(0o077)
    root=ET.parse(a.template).getroot(); node=root.find('system/user/password')
    if root.tag!='opnsense' or node is None or node.text!='__LOCAL_ROOT_PASSWORD_HASH__': raise SystemExit('Modèle public inattendu')
    if a.output.exists() and a.password_output.exists():
        print('Configuration privée et secret existants conservés, sans affichage.'); return
    if a.output.exists() or a.password_output.exists(): raise SystemExit('Préparation incomplète : aucun écrasement ; choisir deux nouvelles destinations')
    password=secrets.token_urlsafe(32)
    # L'entrée standard évite de placer le secret dans la ligne de commande.
    hashed=subprocess.run(['openssl','passwd','-6','-stdin'],input=password+'\n',text=True,capture_output=True,check=True).stdout.strip()
    if not hashed.startswith('$6$'): raise SystemExit('Format crypt SHA-512 inattendu')
    node.text=hashed
    for dest in (a.output,a.password_output): dest.parent.mkdir(parents=True,exist_ok=True)
    ET.indent(root)
    with a.password_output.open('x') as out: out.write(password+'\n')
    with a.output.open('xb') as out: ET.ElementTree(root).write(out,encoding='utf-8',xml_declaration=True)
    print('XML et mot de passe locaux créés en mode 600 ; aucun secret affiché. Import et amorçage à valider sur un hôte neuf.')
if __name__=='__main__': main()

#!/usr/bin/env python3
"""Télécharger Gitleaks dans local/, avec une empreinte d'archive fixée et sans installation système."""
import hashlib
import io
import os
from pathlib import Path
import platform
import tarfile
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
VERSION='8.30.1'
SHA256='551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb'
if platform.system()!='Linux' or platform.machine() not in ('x86_64','amd64'):
    raise SystemExit('Téléchargement préparé pour Linux amd64 ; installer Gitleaks manuellement sur cette plateforme')
url=f'https://github.com/gitleaks/gitleaks/releases/download/v{VERSION}/gitleaks_{VERSION}_linux_x64.tar.gz'
os.umask(0o077)
data=urllib.request.urlopen(url,timeout=60).read()
if hashlib.sha256(data).hexdigest()!=SHA256: raise SystemExit('Somme Gitleaks incorrecte : aucune extraction')
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
    binary=archive.extractfile('gitleaks').read()
folder=ROOT/'local/tools/gitleaks';folder.mkdir(parents=True,exist_ok=True)
target=folder/'gitleaks'
if target.exists():
    if hashlib.sha256(target.read_bytes()).digest()!=hashlib.sha256(binary).digest():
        raise SystemExit('Binaire local différent : aucun écrasement')
    print('Gitleaks existant identique, conservé.')
else:
    with target.open('xb') as stream: stream.write(binary)
    target.chmod(0o755)
    print(f'Gitleaks {VERSION} installé localement ; SHA-256 vérifié.')

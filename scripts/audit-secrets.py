#!/usr/bin/env python3
"""Contrôler les sources publiables et tous les blobs Git référencés, sans afficher de secret."""
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
GIT = ['git', '-C', str(ROOT), '-c', 'safe.directory='+str(ROOT)]
PATTERNS = {
    'clé privée': rb'-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----',
    'jeton GitLab': rb'glpat-[A-Za-z0-9_-]{20,}',
    'jeton GitHub': rb'gh[pousr]_[A-Za-z0-9]{30,}',
    'jeton AWS': rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    'identifiants dans URL': rb'https?://[^\s/@:]+:[^\s/@]{6,}@',
    'hash de mot de passe': rb'\$(?:2[aby]\$\d{2}\$[./A-Za-z0-9]{53}|6\$[./A-Za-z0-9]{8,16}\$[./A-Za-z0-9]{86})',
    'secret XML': rb'<(?:password|privatekey|otp_seed|secret|apikey)>(?!__LOCAL_ROOT_PASSWORD_HASH__<)[^<\s]{8,}</(?:password|privatekey|otp_seed|secret|apikey)>',
}
FORBIDDEN = re.compile(r'(^|/)(?:\.env(?:\..*)?|id_(?:rsa|ed25519)|admin_key|ssh_host_.*_key|config-backup-private\.xml|config\.xml|.*\.private\.xml)$')
findings = []
checked = set()

def inspect(data, location):
    for kind, pattern in PATTERNS.items():
        match = re.search(pattern, data)
        if match:
            findings.append({'location': location, 'line': data[:match.start()].count(b'\n')+1, 'kind': kind})

def path_check(path, location):
    if path != '.env.example' and FORBIDDEN.search(path):
        findings.append({'location': location, 'kind': 'chemin sensible publiable'})

objects = subprocess.check_output(GIT+['rev-list', '--objects', '--all', '--reflog'], text=True).splitlines()
with subprocess.Popen(GIT+['cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
    for entry in objects:
        oid, _, path = entry.partition(' ')
        if path: path_check(path, 'historique:'+path)
        if oid in checked: continue
        checked.add(oid)
        proc.stdin.write((oid+'\n').encode()); proc.stdin.flush()
        header=proc.stdout.readline().decode().split()
        size=int(header[2]); data=proc.stdout.read(size); proc.stdout.read(1)
        if header[1] == 'blob': inspect(data, 'blob:'+oid[:12]+':'+path)
    proc.stdin.close()

files=subprocess.check_output(GIT+['ls-files','--cached','--others','--exclude-standard','-z']).split(b'\0')
for raw in files:
    if not raw: continue
    name=raw.decode(); path=ROOT/name
    path_check(name, 'fichier:'+name)
    if path.is_file() and not path.is_symlink(): inspect(path.read_bytes(), 'fichier:'+name)
for finding in findings:
    print('FAIL', json.dumps(finding, ensure_ascii=False))
print(f'Audit local : {len(checked)} objets Git, {sum(bool(x) for x in files)} chemins de sources ; {len(findings)} anomalie(s).')
print('Contrôle par motifs connus ; compléter avec Gitleaks avant publication. Aucun contenu sensible affiché.')
sys.exit(bool(findings))

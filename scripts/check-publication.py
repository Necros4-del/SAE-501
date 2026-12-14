#!/usr/bin/env python3
"""Audit Gitleaks des sources publiables et de l'historique, rapports entièrement masqués."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[1]
os.umask(0o077)
git=['git','-C',str(ROOT),'-c','safe.directory='+str(ROOT)]
subprocess.run(['python3',str(ROOT/'scripts/audit-secrets.py')],check=True)
tool=shutil.which('gitleaks') or str(ROOT/'local/tools/gitleaks/gitleaks')
if not Path(tool).is_file(): raise SystemExit('Installer Gitleaks 8.30.1 dans PATH ou local/tools/gitleaks ; publication non validée.')
out=ROOT/'local/publication-audit'; out.mkdir(parents=True,exist_ok=True)
failures=[]
def scan(mode,path,extra):
    report=out/(mode+'.json')
    with (out/(mode+'.log')).open('w') as log:
        p=subprocess.run([tool,mode,str(path),'--redact=100','--no-banner','--log-level','error','--report-format','json','--report-path',str(report),*extra],stdout=log,stderr=log)
    data=json.loads(report.read_text()) if report.exists() else []
    print(f'Gitleaks {mode} : {len(data)} détection(s), code {p.returncode}.')
    for hit in data: print(json.dumps({k:hit.get(k) for k in ('RuleID','File','StartLine','Commit')}))
    if p.returncode: failures.append(mode)
scan('git',ROOT,['--log-opts=--all --full-history'])
files=subprocess.check_output(git+['ls-files','--cached','--others','--exclude-standard','-z']).split(b'\0')
with tempfile.TemporaryDirectory(prefix='sae501-publication-') as name:
    dest=Path(name)
    for raw in files:
        if not raw: continue
        rel=Path(raw.decode()); source=ROOT/rel
        if source.is_symlink(): raise SystemExit('Lien symbolique à examiner avant publication : '+str(rel))
        if source.is_file():
            target=dest/rel; target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(source,target)
    scan('dir',dest,[])
summary={'gitleaks_version':subprocess.check_output([tool,'version'],text=True).strip(),'history_and_sources_passed':not failures,'scope':'refs et historique Git + fichiers suivis/non ignorés ; fichiers privés ignorés exclus'}
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
raise SystemExit(bool(failures))

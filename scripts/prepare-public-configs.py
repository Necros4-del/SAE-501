#!/usr/bin/env python3
"""Permissions des seuls fichiers de supervision publics montés dans les images non root."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for relative in ['configs/prometheus','configs/grafana/provisioning','configs/grafana/dashboards']:
 base=ROOT/relative
 for path in [base,*base.rglob('*')]:
  if path.is_symlink(): raise SystemExit('Lien symbolique inattendu dans les configurations publiques')
  mode=path.stat().st_mode
  if path.stat().st_uid==os.getuid():
   path.chmod((mode & 0o2000)|0o775 if path.is_dir() else 0o664)
  elif not mode & (0o001 if path.is_dir() else 0o004):
   raise SystemExit('Lecture du conteneur non root à faire autoriser par le propriétaire : '+str(path.relative_to(ROOT)))
print('Configurations publiques lisibles ; clés, .env et XML privés non modifiés.')

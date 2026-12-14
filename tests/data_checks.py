"""Contrôles SQLite communs, sans affichage des données d’authentification."""
import hashlib
import json
import sqlite3

def grafana_summary(path):
 db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
 assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'intégrité SQLite'
 columns={r[1] for r in db.execute('PRAGMA table_info(user)')}
 selected=[k for k in ['id','uid','login','email','password','salt','rands','is_admin','is_disabled'] if k in columns]
 users=db.execute('SELECT '+','.join('"'+c+'"' for c in selected)+' FROM "user" ORDER BY id').fetchall()
 dashboards={uid:hashlib.sha256(json.dumps(json.loads(data),sort_keys=True,separators=(',',':')).encode()).hexdigest() for uid,data in db.execute('SELECT uid,data FROM dashboard WHERE uid IS NOT NULL ORDER BY uid')}
 tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
 # Grafana 13 conserve les tableaux dans le stockage unifié.
 if 'resource' in tables:
  for uid,value in db.execute('SELECT name,value FROM resource WHERE "group"=? AND resource=?',('dashboard.grafana.app','dashboards')):
   document=json.loads(value); spec=document.get('spec',document)
   dashboards[uid]=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 sources=db.execute('SELECT uid FROM data_source WHERE uid IS NOT NULL ORDER BY uid').fetchall()
 summary={'sqlite_integrity_ok':True,'user_count':len(users),'credentials_fingerprint':hashlib.sha256(json.dumps(users,default=str).encode()).hexdigest(),'dashboard_uids':sorted(dashboards),'dashboard_content_fingerprints':dashboards,'datasource_uids':[r[0] for r in sources]}
 db.close(); return summary

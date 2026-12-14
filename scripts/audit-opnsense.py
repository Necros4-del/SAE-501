#!/usr/bin/env python3
"""Lire la configuration autorisée sans afficher identifiants, certificats ou secrets."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--config',type=Path,default=ROOT/'configs/opnsense/config.xml')
p.add_argument('--output',type=Path,default=ROOT/'local/opnsense-audit.json')
a=p.parse_args()
try: root=ET.parse(a.config).getroot()
except PermissionError: raise SystemExit('XML privé illisible : demander au propriétaire une ACL de lecture sur ce seul fichier')
if root.tag!='opnsense': raise SystemExit('Configuration OPNsense attendue')
interfaces=[]
for interface in root.findall('interfaces/*'):
 interfaces.append({'logical':interface.tag,'device':interface.findtext('if'),'ipv4':interface.findtext('ipaddr'),'prefix':interface.findtext('subnet')})
rules=[]
for rule in root.findall('filter/rule'):
 record={key:rule.findtext(key) for key in ['type','interface','ipprotocol','protocol']}
 record['disabled']=rule.find('disabled') is not None
 record['logged']=rule.find('log') is not None
 for side in ['source','destination']:
  node=rule.find(side)
  record[side]={key:node.findtext(key) for key in ['address','network','port'] if node is not None and node.find(key) is not None}
  if node is not None and node.find('any') is not None: record[side]['any']=True
 rules.append(record)
result={'interfaces':interfaces,'legacy_filter_rules':rules,'outbound_nat_mode':root.findtext('nat/outbound/mode'),'runtime_pf_rules_verified':False,'warning':'Les règles automatiques, flottantes et les modèles MVC doivent aussi être examinés ; ce relevé ne prouve pas le refus par défaut.'}
a.output.parent.mkdir(parents=True,exist_ok=True)
with a.output.open('x') as out: json.dump(result,out,indent=2); out.write('\n')
print('Relevé sans secrets créé ; aucune configuration appliquée.')

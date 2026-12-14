#!/usr/bin/env python3
"""Lire la configuration autorisée sans afficher identifiants, certificats ou secrets."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]

def flag(value):
    return value is not None and (value.text or '').lower() not in ('0','no','false','off')

def audit(path):
    data=path.read_bytes(); root=ET.fromstring(data)
    if root.tag!='opnsense': raise ValueError('Configuration OPNsense attendue')
    interfaces=[{'logical':n.tag,**{k:n.findtext(k) for k in ('if','ipaddr','subnet')}} for n in root.findall('interfaces/*')]
    rules=[]
    for node in root.findall('OPNsense/Firewall/Filter/rules/rule'):
        fields=('sequence','action','interface','direction','ipprotocol','protocol','source_net','source_port','destination_net','destination_port','gateway')
        rule={k:node.findtext(k) or '' for k in fields}
        rule.update(schema='mvc',enabled=flag(node.find('enabled')),logged=flag(node.find('log')),quick=flag(node.find('quick')),
                    source_not=flag(node.find('source_not')),destination_not=flag(node.find('destination_not')))
        rules.append(rule)
    for node in root.findall('filter/rule'):
        rule={k:node.findtext(k) or '' for k in ('interface','ipprotocol','protocol')}
        rule.update(schema='legacy',action=node.findtext('type'),enabled=not flag(node.find('disabled')),logged=flag(node.find('log')))
        for side in ('source','destination'):
            n=node.find(side)
            rule[side+'_net']='any' if n is not None and n.find('any') is not None else (node.findtext(side+'/address') or node.findtext(side+'/network') or '')
            rule[side+'_port']=node.findtext(side+'/port') or ''
        rules.append(rule)
    active=[r for r in rules if r['enabled']]
    broad=[r for r in active if r['action']=='pass' and r['destination_net']=='any' and not r['destination_port']]
    return {'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'xml_sha256':hashlib.sha256(data).hexdigest(),
            'file_mtime_utc':datetime.datetime.fromtimestamp(path.stat().st_mtime,datetime.timezone.utc).isoformat(),
            'interfaces':interfaces,'filter_rules':rules,'active_rules':len(active),'broad_pass_rules':broad,
            'outbound_nat_mode':root.findtext('nat/outbound/mode'),
            'default_block_logging_configured':not flag(root.find('syslog/nologdefaultblock')),
            'runtime_pf_rules_verified':False,
            'warning':'XML local uniquement. Règles compilées, automatiques, flottantes et journaux actifs restent à contrôler. Cet audit ne constitue pas un test réel du refus par défaut.'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,default=ROOT/'configs/opnsense/config.xml')
    p.add_argument('--output',type=Path,default=ROOT/'local/opnsense-audit.json')
    a=p.parse_args(); os.umask(0o077)
    try: result=audit(a.config)
    except PermissionError: raise SystemExit('XML privé illisible : demander une ACL de lecture sur ce seul fichier')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x') as out: json.dump(result,out,indent=2); out.write('\n')
    print(f"Audit sans secrets : {len(result['filter_rules'])} règles, {result['active_rules']} actives, {len(result['broad_pass_rules'])} autorisation(s) générale(s). Aucune configuration appliquée.")
if __name__=='__main__': main()

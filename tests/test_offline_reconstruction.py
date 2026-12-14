"""Régressions : MVC booléens 0/1 et génération privée sans copier de secrets existants."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('audit_opnsense',ROOT/'scripts/audit-opnsense.py')
audit=importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)

class ReconstructionTests(unittest.TestCase):
    def test_mvc_disabled_allow_all_is_not_active(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'fixture.xml'
            path.write_text('<opnsense><OPNsense><Firewall><Filter><rules><rule><enabled>0</enabled><action>pass</action><destination_net>any</destination_net><log>0</log></rule><rule><enabled>1</enabled><action>pass</action><destination_net>10.10.20.20</destination_net><destination_port>http</destination_port><log>1</log></rule></rules></Filter></Firewall></OPNsense></opnsense>')
            result=audit.audit(path)
            self.assertEqual(result['active_rules'],1)
            self.assertEqual(result['broad_pass_rules'],[])
            self.assertFalse(result['filter_rules'][0]['logged'])
            self.assertTrue(result['filter_rules'][1]['logged'])
            self.assertFalse(result['runtime_pf_rules_verified'])

    def test_new_credentials_idempotence_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            xml=Path(directory)/'config.xml'; password=Path(directory)/'password.txt'
            command=[sys.executable,str(ROOT/'scripts/build-opnsense-config.py'),'--output',str(xml),'--password-output',str(password)]
            subprocess.run(command,check=True,stdout=subprocess.DEVNULL)
            initial=(xml.read_bytes(),password.read_bytes())
            self.assertEqual(xml.stat().st_mode&0o777,0o600)
            self.assertEqual(password.stat().st_mode&0o777,0o600)
            self.assertNotIn(initial[1].strip(),initial[0])
            hashed=ET.parse(xml).findtext('system/user/password')
            salt=hashed.split('$')[2]
            generated=subprocess.run(['openssl','passwd','-6','-salt',salt,'-stdin'],input=password.read_text(),text=True,capture_output=True,check=True)
            self.assertEqual(generated.stdout.strip(),hashed)
            subprocess.run(command,check=True,stdout=subprocess.DEVNULL)
            self.assertEqual((xml.read_bytes(),password.read_bytes()),initial)
            # Un fichier manquant ne doit pas provoquer la rotation silencieuse de l'autre.
            xml.rename(Path(directory)/'config-preserved.xml')
            failure=subprocess.run(command,capture_output=True)
            self.assertNotEqual(failure.returncode,0)
            self.assertEqual(password.read_bytes(),initial[1])

    def test_template_has_no_imported_accounts_or_keys(self):
        root=ET.parse(ROOT/'configs/opnsense/config.template.xml').getroot()
        self.assertEqual([n.findtext('name') for n in root.findall('system/user')],['root'])
        self.assertEqual(root.findtext('system/user/password'),'__LOCAL_ROOT_PASSWORD_HASH__')
        for node in root.iter():
            self.assertNotIn(node.tag,('cert','prv','authorizedkeys','otp_seed','apikeys','preSharedKeys'))
        self.assertEqual(len(root.findall('OPNsense/Firewall/Filter/rules/rule')),9)
if __name__=='__main__': unittest.main()

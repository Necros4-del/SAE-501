#!/usr/bin/env python3
"""Support FAT16 partitionné, lisible par opnsense-importer (da0s1)."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--config', type=Path, default=ROOT/'configs/opnsense/config.xml')
parser.add_argument('--output', type=Path, default=ROOT/'local/opnsense-config.img')
args = parser.parse_args()
for command in ['mkfs.vfat','mmd','mcopy','mtype']:
    if not shutil.which(command): raise SystemExit(f'Commande absente : {command} (dosfstools et mtools)')
try:
    source = args.config.read_bytes()
except PermissionError:
    raise SystemExit('Configuration privée illisible ; exécuter avec son propriétaire, sans élargir les permissions globales')
if ET.fromstring(source).tag != 'opnsense': raise SystemExit('Racine XML opnsense attendue')
# MBR : une partition FAT16 commence au secteur 2048 (1 Mio), taille 63 Mio.
sector_size, start, count = 512, 2048, 129024
if args.output.exists():
    result = subprocess.run(['mtype','-i',f'{args.output}@@{start*sector_size}','::/conf/config.xml'],capture_output=True)
    if result.returncode == 0 and result.stdout == source:
        print('Support existant identique, conservé.'); raise SystemExit(0)
    raise SystemExit('Support existant différent : choisir un autre --output ; aucun écrasement')
os.umask(0o077)
args.output.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='sae501-fat-') as name:
    part = Path(name)/'partition.img'
    subprocess.run(['mkfs.vfat','-F','16','-n','SAE_CONFIG','-C',str(part),str(count//2)],check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['mmd','-i',str(part),'::/conf'],check=True)
    subprocess.run(['mcopy','-i',str(part),str(args.config),'::/conf/config.xml'],check=True)
    mbr = bytearray(sector_size)
    mbr[446:462] = struct.pack('<B3sB3sII',0,b'\xfe\xff\xff',0x06,b'\xfe\xff\xff',start,count)
    mbr[510:512] = b'\x55\xaa'
    with args.output.open('xb') as disk:
        disk.truncate((start+count)*sector_size)
        disk.write(mbr); disk.seek(start*sector_size)
        with part.open('rb') as data: shutil.copyfileobj(data,disk)
    restored = subprocess.check_output(['mtype','-i',f'{args.output}@@{start*sector_size}','::/conf/config.xml'])
    if restored != source: raise SystemExit('Échec de vérification du support ; conserver pour diagnostic')
print('Support partitionné créé et relu ; XML identique ; mode 600 ; aucun montage hôte.')
